"""Extract and apply vector PDF export geometry, never source page artwork.
Strictly validates the recognised Chromium A5 painting structure before changes.
"""
import argparse,json,re
from pathlib import Path
import pymupdf as fitz

def groups(stream):
    depth=0;result=[];start=None;prefix=None
    for m in re.finditer(rb'(?m)^[qQ]\s*$',stream):
        if m[0].strip()==b'q':
            if depth==0:
                start=m.start()
                if prefix is None:prefix=stream[:start]
            depth+=1
        else:
            depth-=1
            if depth==0:result.append(stream[start:m.end()])
            if depth<0:raise ValueError('Unbalanced PDF graphics state')
    if depth or prefix is None:raise ValueError('Unsupported PDF graphics structure')
    return prefix,result

CLIP=rb'([-+\d.]+ [-+\d.]+ [-+\d.]+ [-+\d.]+) re\s*\nW\*? n'
def page_forms(page):return [x for x in page.get_xobjects() if x[2]==0 and x[3][2]-x[3][0]>1600 and x[3][3]-x[3][1]>2300]

def numeric_geometry(node,path=(),seen=None):
    from pypdf.generic import DictionaryObject,StreamObject,IndirectObject,ArrayObject,NumberObject,FloatObject
    seen=set() if seen is None else seen
    if isinstance(node,IndirectObject):
        key=(node.idnum,node.generation)
        if key in seen:return []
        seen.add(key);node=node.get_object()
    if not isinstance(node,DictionaryObject):return []
    props={}
    for k in ('/BBox','/XStep','/YStep','/Matrix','/Domain','/Coords'):
        if k not in node:continue
        value=node[k]
        if isinstance(value,(NumberObject,FloatObject)):props[k]=str(value)
        elif isinstance(value,ArrayObject) and all(isinstance(v,(NumberObject,FloatObject)) for v in value):props[k]=[str(v) for v in value]
    rect=None
    if isinstance(node,StreamObject):
        m=re.search(rb'(0 0 ([\d.]+) ([\d.]+)) re\s*\nf\*?',node.get_data())
        if m and float(m[2])>1600 and float(m[3])>2300:rect=m[1].decode()
    out=[{'path':list(path),'properties':props,'surface_rect':rect}] if props or rect else []
    for key,value in node.items():
        if key in ('/Font','/ProcSet','/XObject','/Parent'):continue
        out+=numeric_geometry(value,path+(str(key),),seen)
    return out

def apply_pattern_geometry(path,profiles,layout_ids):
    from pypdf import PdfReader,PdfWriter
    from pypdf.generic import NameObject,ArrayObject,FloatObject,NumberObject
    reader=PdfReader(path)
    def number(s):return FloatObject(s) if '.' in s else NumberObject(s)
    for page,layout in zip(reader.pages,layout_ids):
        if profiles[layout].get('media_box_exact'):
            box=ArrayObject([number(s) for s in profiles[layout]['media_box_exact']]);page[NameObject('/MediaBox')]=box
            if page.indirect_reference:page.indirect_reference.get_object()[NameObject('/MediaBox')]=box
        entries=profiles[layout].get('paint_geometry',[])
        if not entries:continue
        candidates=[]
        for obj in page['/Resources'].get('/XObject',{}).values():
            obj=obj.get_object();bbox=obj.get('/BBox')
            if bbox and float(bbox[2])-float(bbox[0])>1600 and float(bbox[3])-float(bbox[1])>2300:candidates.append(obj)
        if len(candidates)!=1:raise ValueError('Cannot identify full-page paint resources')
        root=candidates[0]
        # Chromium resource numbers depend on font allocation and are not stable IDs.
        # Match the ordered paint tree by structure, while retaining strict geometry checks.
        actual=[]
        for key,value in root.get('/Resources',{}).get('/Pattern',{}).items():
            actual+=numeric_geometry(value,('/Resources','/Pattern',str(key)))
        shape=lambda path:[re.sub(r'^/[PG]\d+$','/resource',k) for k in path]
        if len(actual)!=len(entries):raise ValueError('Paint geometry tree changed; recalibrate')
        for entry,current in zip(entries,actual):
            if (shape(entry['path'])!=shape(current['path']) or
                set(entry['properties'])!=set(current['properties']) or
                bool(entry['surface_rect'])!=bool(current['surface_rect'])):
                raise ValueError('Paint geometry structure changed; recalibrate')
            node=root
            for key in current['path']:
                node=node[key].get_object()
            for key,value in entry['properties'].items():node[NameObject(key)]=ArrayObject([number(s) for s in value]) if isinstance(value,list) else number(value)
            if entry['surface_rect']:
                raw=node.get_data();raw,count=re.subn(rb'0 0 [\d.]+ [\d.]+ re(?=\s*\nf\*?)',entry['surface_rect'].encode()+b' re',raw,count=1)
                if count!=1:raise ValueError('Expected surface fill rectangle missing')
                node.set_data(raw)
    writer=PdfWriter();writer.clone_document_from_reader(reader);temp=Path(path).with_suffix('.geometry.tmp')
    with temp.open('wb') as stream:writer.write(stream)
    temp.replace(path)

def extract(pdf_path,plan_path,output):
    from pypdf import PdfReader
    doc=fitz.open(pdf_path);plan=json.loads(Path(plan_path).read_text(encoding='utf-8'));profiles={}
    reader=PdfReader(pdf_path)
    if len(doc)!=len(plan['pages']):raise ValueError('Reference plan/PDF count mismatch')
    for page,spec in zip(doc,plan['pages']):
        prefix,gs=groups(page.read_contents());forms=page_forms(page)
        if len(forms)>1:raise ValueError('Multiple full-page forms not supported')
        background=re.sub(rb'/G\d+ gs',b'/@@GS@@ gs',gs[0]).decode('ascii')
        clips=[]
        for g in gs[1:]:
            m=re.search(CLIP,g);clips.append(m[1].decode() if m else None)
        profiles[spec['layout']]={'prefix':prefix.decode('ascii'),'background':background,'clips':clips,'media_box':list(page.mediabox),'full_form_bbox':list(forms[0][3]) if forms else None}
        paint=[]
        for key,value in reader.pages[page.number]['/Resources'].get('/XObject',{}).items():
            form=value.get_object();bbox=form.get('/BBox')
            if bbox and float(bbox[2])-float(bbox[0])>1600 and float(bbox[3])-float(bbox[1])>2300:
                for pattern,value in form.get('/Resources',{}).get('/Pattern',{}).items():paint+=numeric_geometry(value,('/Resources','/Pattern',str(pattern)))
        profiles[spec['layout']]['paint_geometry']=paint
        profiles[spec['layout']]['media_box_exact']=[str(v) for v in reader.pages[page.number].mediabox]
    result={'format':'chromium-a5-vector-geometry-v1','description':'Only page geometry, backdrop and clipping; no text, glyph outlines or page images.','layouts':profiles}
    Path(output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');doc.close()

def normalize(input_pdf,output_pdf,profile_path,layout_ids):
    profile=json.loads(Path(profile_path).read_text(encoding='utf-8'));doc=fitz.open(input_pdf);report=[]
    if len(doc)!=len(layout_ids):raise ValueError('Layout list/PDF count mismatch')
    for index,(page,layout) in enumerate(zip(doc,layout_ids),1):
        expected=profile['layouts'][layout];prefix,gs=groups(page.read_contents())
        if prefix.decode('ascii')!=expected['prefix']:raise ValueError('Chromium device transform changed; recalibrate export profile')
        if any(abs(x-y)>.001 for x,y in zip(page.mediabox,expected['media_box'])):raise ValueError('PDF media geometry changed')
        state=re.search(rb'/(G\d+) gs',gs[0])
        if not state:raise ValueError('No initial graphics state')
        target_count=1+len(expected['clips'])
        removed=False
        if len(gs)==target_count+1:
            g=gs[1]
            # This recognised extra layer is only the current HTML body's full-page white paint.
            if len(g)>220 or b'1 1 1 rg' not in g or not re.search(rb'0 [-\d.]+ 559 794 re\s*\nf',g) or b' Do' in g or b'BT' in g:raise ValueError('Unrecognised extra PDF layer; do not discard it')
            gs.pop(1);removed=True
        if len(gs)!=target_count:raise ValueError('Unsupported PDF layer count on page '+str(index))
        gs[0]=expected['background'].replace('@@GS@@',state[1].decode()).encode()
        for j,clip in enumerate(expected['clips'],1):
            if clip is not None:
                if not re.search(CLIP,gs[j]):raise ValueError('Expected outer clip missing')
                gs[j]=re.sub(CLIP,lambda m:clip.encode()+b' re\nW* n',gs[j],count=1)
        forms=page_forms(page)
        if expected['full_form_bbox'] is not None:
            if len(forms)!=1:raise ValueError('Full-page transparency group changed')
            bbox='['+' '.join(str(v) for v in expected['full_form_bbox'])+']';doc.xref_set_key(forms[0][0],'BBox',bbox)
        elif forms:raise ValueError('Unexpected full-page form')
        content=prefix+b'\n'.join(g.rstrip()+b'\n' for g in gs);xref=doc.get_new_xref();doc.update_object(xref,'<<>>');doc.update_stream(xref,content);doc.xref_set_key(page.xref,'Contents',str(xref)+' 0 R')
        report.append({'page':index,'layout':layout,'removed_body_layer':removed,'vector_content_preserved':True})
    doc.save(output_pdf,garbage=4,deflate=True);doc.close()
    apply_pattern_geometry(output_pdf,profile['layouts'],layout_ids)
    return report

def main():
    ap=argparse.ArgumentParser();sub=ap.add_subparsers(dest='command',required=True);e=sub.add_parser('extract');e.add_argument('pdf');e.add_argument('plan');e.add_argument('--out',required=True);n=sub.add_parser('normalize');n.add_argument('pdf');n.add_argument('profile');n.add_argument('plan');n.add_argument('--out',required=True);a=ap.parse_args()
    if a.command=='extract':extract(a.pdf,a.plan,a.out)
    else:
        plan=json.loads(Path(a.plan).read_text(encoding='utf-8'));normalize(a.pdf,a.out,a.profile,[p['layout'] for p in plan['pages']])

if __name__=='__main__':main()
