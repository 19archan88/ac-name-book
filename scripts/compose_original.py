"""Compose original-quality page designs from explicit content fields.
All fields are required: another child's facts never silently become defaults.
"""
import argparse,html,json,re
from pathlib import Path
from art_mode import resolve_mode,page_mode

def compose(library,plan,art_mode=None):
    mode,explicit_mode=resolve_mode(plan,art_mode)
    layouts=json.loads((library/'layouts.json').read_text(encoding='utf-8'));shell=(library/'shell.html').read_text(encoding='utf-8');pages=[];metadata=[];ids=set();total=len(plan['pages'])
    if plan.get('reference_case') and (plan.get('id')!='sun-shuyue' or total!=54):raise ValueError('Reference mode is reserved for the approved 54-page case')
    for n,spec in enumerate(plan['pages'],1):
        design=layouts[spec['layout']]
        role=spec.get('page_role','cover' if n==1 and design['source_page']==1 else 'interior')
        if role not in ('cover','interior','back_cover') or (role=='cover' and n!=1):raise ValueError('Only the first page may be the front cover')
        is_cover=role=='cover'
        if 'content' in spec:
            if plan.get('reference_case'):raise ValueError('Reference case must use exact extracted fields')
            if 'illustration' not in spec and (mode=='illustrated' or is_cover):raise ValueError('Illustrated pages and the front cover require an explicit illustration decision; use [] only for deliberate no-art pages')
            # Semantic content replaces the full copy area, so no reference family text is retained.
            fields={k:(v['value'] if 'leaf-head' in v['context'] or 'leaf-foot' in v['context'] else '') for k,v in design['fields'].items()}
            for k,v in design['fields'].items():
                if 'leaf-part' in v['context']:fields[k]=plan['config']['chapter_names'].get(spec['metadata']['chapter'],spec['metadata']['chapter'])
        else:fields=spec['fields']
        if set(fields)!=set(design['fields']):raise ValueError('Every layout field must be explicitly supplied for page '+str(n))
        if not spec['id'] or spec['id'] in ids:raise ValueError('Unique page id required')
        ids.add(spec['id'])
        def value(m):
            field=design['fields'][m[1]];v=fields[m[1]]
            if not isinstance(v,str):raise ValueError('Field values must be strings')
            return field['raw'] if v==field['value'] else html.escape(v,quote=field['kind']=='attribute')
        raw=re.sub(r'@@(f\d+)@@',value,design['html'])
        semantic_speech=None
        if 'content' in spec or 'illustration' in spec:
            from lxml import html as dom
            from content_blocks import content_markup,illustration_markup
            tree=dom.fromstring(raw);body=tree.xpath('.//div[@class="leaf-body"]')[0]
            if 'content' in spec:
                markup,semantic_speech=content_markup(spec['content'],plan['config']['chapter_names'].get(spec['metadata']['chapter'],''))
                for child in list(body):body.remove(child)
                body.text=None;body.append(dom.fromstring(markup))
            if 'illustration' in spec and (mode=='illustrated' or is_cover):
                for art in body.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," art-veil ")]'):art.getparent().remove(art)
                if spec['illustration']:body.insert(0,dom.fromstring(illustration_markup(spec['illustration'])))
            raw=dom.tostring(tree,encoding='unicode')
        if design['source_page']==48 and not plan.get('reference_case'):
            # Old stroke outlines must never survive a change of character labels.
            words=spec.get('tracing_words')
            if not words:raise ValueError('Writing layout requires independently sourced tracing_words')
            if not 1<=len(words)<=4:raise ValueError('Use 1..4 words per writing page; split longer names')
            from lxml import html as dom
            from lxml.etree import SubElement
            tree=dom.fromstring(raw);practice=tree.xpath('.//div[@class="v56-practice"]')[0]
            practice.clear();practice.set('class','v56-practice')
            for word in words:
                if not word.get('source') or not word.get('char') or not 1<=len(word.get('strokes',[]))<=32:raise ValueError('Each tracing character needs source and stroke paths')
                strokes=word['strokes']
                if any(not re.fullmatch(r'[MmLlCcQqSsTtHhVvZz0-9., eE+\-]+',s) for s in strokes):raise ValueError('Invalid stroke path')
                counts=[len(strokes),*range(1,len(strokes)+1),0];counts += [0]*((-len(counts))%12)
                section=SubElement(practice,'section',{'class':'v56-word','data-char':word['char'],'data-strokes':str(len(strokes))})
                label=SubElement(section,'div',{'class':'v55-row-label'})
                SubElement(label,'span',{'class':'v55-label-char'}).text=word['char']
                SubElement(label,'span',{'class':'v55-label-count'}).text='笔顺 · '+str(len(strokes))+' 画'
                for start in range(0,len(counts),12):
                    grid=SubElement(section,'div',{'class':'v56-grid'})
                    pinyin=SubElement(grid,'div',{'class':'v56-pinyin-grid'})
                    guides=SubElement(pinyin,'svg',{'class':'v56-pinyin-guides','viewBox':'0 0 12000 472','preserveAspectRatio':'none'})
                    for y in ('157','314'):SubElement(guides,'line',{'x1':'0','x2':'12000','y1':y,'y2':y})
                    for col in range(12):
                        cell=SubElement(pinyin,'div',{'class':'v56-pinyin-cell'})
                        if start==0 and col==0:SubElement(cell,'span',{'class':'v56-pinyin-text'}).text=word.get('pinyin','')
                    row=SubElement(grid,'div',{'class':'v56-hanzi-grid'})
                    for j,count in enumerate(counts[start:start+12]):
                        cls='model' if start+j==0 else 'progress' if count else 'blank'
                        cell=SubElement(row,'div',{'class':'v56-cell '+cls})
                        svg=SubElement(cell,'svg',{'class':'v56-guides','viewBox':'0 0 1000 1000'})
                        for axis in [{'x1':'0','x2':'1000','y1':'500','y2':'500'},{'x1':'500','x2':'500','y1':'0','y2':'1000'}]:SubElement(svg,'line',axis)
                        if start+j==0:
                            for axis in [{'x1':'0','x2':'1000','y1':'0','y2':'1000'},{'x1':'1000','x2':'0','y1':'0','y2':'1000'}]:SubElement(svg,'line',dict(axis,**{'class':'diag'}))
                        glyph=SubElement(cell,'svg',{'class':'v56-strokes '+('ink' if start+j==0 else 'brush'),'viewBox':'0 0 1024 1024'})
                        group=SubElement(glyph,'g',{'transform':'scale(1,-1) translate(0,-900)'})
                        for path in strokes[:count]:SubElement(group,'path',{'d':path})
            raw=dom.tostring(tree,encoding='unicode')
        raw=re.sub(r'(<article\b[^>]*?\bid=")[^"]*',lambda m:m[1]+'leaf-'+str(n),raw,count=1)
        raw=raw.replace('<article ','<article data-layout="'+spec['layout']+'" ',1)
        raw=re.sub(r'\bdata-index="[^"]*"','data-index="'+str(n)+'"',raw,count=1)
        raw=re.sub(r'\bdata-page-id="[^"]*"',lambda m:'data-page-id="'+html.escape(spec['id'],quote=True)+'"',raw,count=1)
        raw=re.sub(r'\bdata-side="[^"]*"','data-side="'+('recto' if n%2 else 'verso')+'"',raw,count=1)
        # Repeated layouts must not share SVG paint server IDs.
        local_ids=re.findall(r'\bid="([^"]+)"',raw)[1:]
        for old in local_ids:
            new='page-'+str(n)+'-'+old
            raw=raw.replace('id="'+old+'"','id="'+new+'"').replace('url(#'+old+')','url(#'+new+')').replace('href="#'+old+'"','href="#'+new+'"')
        if not plan.get('reference_case'):
            raw=re.sub(r'(<span class="leaf-num">).*?(</span>)',lambda m:m[1]+str(n).zfill(2)+' <i>/</i> '+str(total)+m[2],raw,flags=re.S)
            raw=re.sub(r'(<footer class="leaf-foot"><span>.*?</span><span>).*?(</span>)',lambda m:m[1]+str(n).zfill(2)+m[2],raw,flags=re.S)
        meta=dict(spec['metadata']);meta.update(n=n,stableId=spec['id'])
        if semantic_speech is not None:meta['narration']=semantic_speech
        if not plan.get('reference_case'):
            part={'始':'opening','来':'come','在':'be','去':'go','终':'end'}.get(meta['chapter'],meta['chapter'])
            raw=re.sub(r'\bdata-part="[^"]*"',lambda m:'data-part="'+html.escape(part,quote=True)+'"',raw,count=1)
        raw=re.sub(r'\bdata-toc="[^"]*"',lambda m:'data-toc="'+html.escape(meta['label'],quote=True)+'"',raw,count=1)
        raw=re.sub(r'\bdata-source="[^"]*"',lambda m:'data-source="'+html.escape(meta.get('source',''),quote=True)+'"',raw,count=1)
        if not plan.get('reference_case'):
            for key in ('label','chapter','source','narration','blank','adult','toc_group'):
                if key not in meta:raise ValueError('Missing page metadata: '+key)
        if spec.get('motif') is not None and (mode=='illustrated' or is_cover):
            path=spec['motif']
            if not re.fullmatch(r'[MmLlCcQqSsTtHhVvZz0-9., eE+\-]+',path):raise ValueError('Invalid motif path')
            raw=re.sub(r'(<path\b[^>]*class="[^"]*mother-thread[^"]*"[^>]*\bd=")[^"]*(")',lambda m:m[1]+path+m[2],raw)
        raw=page_mode(raw,mode,is_cover)
        pages.append({'id':'leaf-'+str(n),'before':'','html':raw});metadata.append(meta)
    config=plan['config'].copy();config['id']=plan['id'];config['a4_sides']=((total+3)//4)*2
    config['art_mode']=mode
    first=plan['pages'][0]
    config['cover_page']=1 if first.get('page_role','cover' if layouts[first['layout']]['source_page']==1 else 'interior')=='cover' else None
    if explicit_mode or not plan.get('reference_case'):
        suffix='有图版' if mode=='illustrated' else '无图版'
        config['files']={k:str(Path(v).with_name(Path(v).stem+'_'+suffix+Path(v).suffix)) for k,v in config['files'].items()}
        config['png_prefix']+=suffix+'_'
    if not plan.get('reference_case'):
        config.setdefault('about',[['作品定位','以姓名连接汉字、生活与亲子共读。'],['关于作者','阿昌，《姓名之书》。']])
        if not isinstance(config['about'],list) or any(not isinstance(row,list) or len(row)!=2 or any(not isinstance(v,str) for v in row) for row in config['about']):raise ValueError('About entries must be pairs of text strings')
        shell=shell.replace('const details=[','const details=config.about||[',1)
        if config.get('license_texts'):
            license_json=json.dumps(config['license_texts'],ensure_ascii=False).replace('<',chr(92)+'u003c')
            shell=shell.replace('</body>','<script type="application/json" id="book-resource-licenses">'+license_json+'</script></body>',1)
    shell=re.sub(r'<title>.*?</title>',lambda m:'<title>'+html.escape(plan['title'])+'</title>',shell,count=1,flags=re.S)
    shell=re.sub(r'(<html\b[^>]*\blang=")[^"]*',lambda m:m[1]+plan['lang'],shell,count=1)
    return shell,{'pages':pages,'after':'','book_data':metadata,'reference_case':bool(plan.get('reference_case')),'art_mode':mode,'export_profile':'reference_exact' if plan.get('reference_case') and not explicit_mode else 'shared','layout_ids':[p['layout'] for p in plan['pages']]},config

def main():
    ap=argparse.ArgumentParser();ap.add_argument('plan',type=Path);ap.add_argument('--library',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--font',type=Path);ap.add_argument('--font-index',type=int,default=0);ap.add_argument('--sans-font',type=Path);ap.add_argument('--sans-font-index',type=int,default=0)
    ap.add_argument('--fallback-font',type=Path,action='append',default=[])
    ap.add_argument('--art-mode',choices=('illustrated','cover_only'))
    a=ap.parse_args()
    if a.out.exists():raise ValueError('Output project already exists')
    plan=json.loads(a.plan.read_text(encoding='utf-8'));shell,data,config=compose(a.library,plan,a.art_mode)
    if not plan.get('reference_case'):
        if not a.font:raise ValueError('New books require an explicit font with verified character coverage')
        from publication_core import font_css
        all_text=''.join(v for p in plan['pages'] for v in p.get('fields',{}).values())+json.dumps(plan['config'],ensure_ascii=False)+plan['title']
        all_text+=''.join(json.dumps(p.get('content',{}),ensure_ascii=False) for p in plan['pages'])
        all_text+=''.join(w['char']+w.get('pinyin','')+'画' for p in plan['pages'] for w in p.get('tracing_words',[]))
        from lxml import html as dom
        all_text+=''.join(''.join(dom.fromstring(p['html']).itertext()) for p in data['pages'])
        # Render page text in one verified, embedded face rather than using missing-glyph system fallback.
        css=font_css(a.font,all_text,a.font_index,fallback_fonts=a.fallback_font)
        if a.sans_font:css+=font_css(a.sans_font,all_text,a.sans_font_index,'BookSans',a.fallback_font)
        css+=' .leaf,.leaf[data-formal]{--serif:"BookFont",serif!important;--sans:"'+('BookSans' if a.sans_font else 'BookFont')+'",sans-serif!important}'
        css+=' .semantic-page{display:contents}.leaf .semantic-copy .culture-block,.leaf .semantic-copy .study-dataset,.leaf .semantic-copy .write-box{background:var(--page,#f9f6ee)}'
        css+=' .leaf .art-veil.semantic-art{left:0!important;right:auto!important;bottom:0!important;top:auto!important;width:100%!important;height:116mm!important;transform:none!important;opacity:.60!important}'
        shell=shell.replace('</head>','<style>'+css+'</style></head>',1)
        import hashlib
        data['font_profile']={'serif':{'name':a.font.name,'sha256':hashlib.sha256(a.font.read_bytes()).hexdigest(),'index':a.font_index},'sans':{'name':a.sans_font.name,'sha256':hashlib.sha256(a.sans_font.read_bytes()).hexdigest(),'index':a.sans_font_index} if a.sans_font else None,'visual_match':'unreviewed'}
        data['font_profile']['fallback']=[{'name':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in a.fallback_font]
    data['quality_status']='unreviewed'
    a.out.mkdir(parents=True)
    for name,value in [('reader-pages.json',data),('reader-config.json',config)]: (a.out/name).write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    (a.out/'reader-shell.html').write_text(shell,encoding='utf-8',newline='');print('Composed '+str(len(data['pages']))+' original-layout pages')
    import shutil
    shutil.copyfile(a.library/'export-geometry.json',a.out/'export-geometry.json')

if __name__=='__main__':main()
