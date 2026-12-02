"""Rebuild all attachments from original-layout page data and an explicit manuscript.
Requires playwright, PyMuPDF and lxml. No original attachment is reused.
"""
import argparse,base64,hashlib,json,re,zipfile,shutil,subprocess
from pathlib import Path
from lxml import html
from publication_core import impose,clear_print_blanks

def assemble(shell,data,config,payloads):
    values={'SOURCE_PAGES':''.join(p['before']+p['html'] for p in data['pages'])+data['after'],'BOOK_DATA':json.dumps(data['book_data'],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'),'READER_CONFIG':json.dumps(config,ensure_ascii=False).replace('<','\\u003c')}
    values.update({'RESOURCE_'+k:base64.b64encode(v).decode() for k,v in payloads.items()})
    return re.sub(r'@@(SOURCE_PAGES|BOOK_DATA|READER_CONFIG|RESOURCE_[a-z0-9]+)@@',lambda m:values[m[1]],shell)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--manuscript',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--browser',required=True);a=ap.parse_args();r=a.project
    if a.out.exists() and any(a.out.iterdir()):raise ValueError('Use an empty output directory')
    data=json.loads((r/'reader-pages.json').read_text(encoding='utf-8'));config=json.loads((r/'reader-config.json').read_text(encoding='utf-8'));shell=(r/'reader-shell.html').read_text(encoding='utf-8');md=a.manuscript.read_bytes();norm=lambda s:re.sub(r'\s+','',s)
    mode=data.get('art_mode',config.get('art_mode','illustrated'))
    if mode not in ('illustrated','cover_only') or config.get('art_mode',mode)!=mode:raise ValueError('Project/config illustration mode mismatch')
    calibrated=data.get('reference_case') and data.get('export_profile','reference_exact')=='reference_exact'
    if len(data['pages'])!=len(data['book_data']):raise ValueError('Page/metadata mismatch')
    manuscript=norm(md.decode('utf-8-sig'));missing=[]
    for n,p in enumerate(data['pages'],1):
        doc=html.fromstring(p['html'])
        if data['book_data'][n-1]['n']!=n:raise ValueError('Nonsequential page metadata')
        for e in doc.xpath('.//div[@class="leaf-body"]//p'):
            t=norm(''.join(e.itertext()))
            if t and t not in manuscript:missing.append({'page':n,'text':t})
    if missing:raise ValueError('Manuscript is missing page paragraphs: '+json.dumps(missing,ensure_ascii=False))
    a.out.mkdir(parents=True);config['a4_sides']=((len(data['pages'])+3)//4)*2
    payloads={'markdown':md,'a5pdf':b'','a4pdf':b'','pngzip':b''}
    preview=a.out/'print-source.html'
    print_html=assemble(shell,data,config,payloads)
    if config.get('export_print_css'):
        css=config['export_print_css']
        if '<' in css or '>' in css:raise ValueError('Print CSS must contain no markup')
        print_html=print_html.replace('</head>','<style>'+css+'</style></head>',1)
    preview.write_text(print_html,encoding='utf-8',newline='')
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(executable_path=a.browser,headless=True);p=b.new_page(viewport={'width':1440,'height':1000});errors=[];p.on('pageerror',lambda e:errors.append(str(e)));p.goto(preview.resolve().as_uri());p.evaluate('document.fonts.ready');p.emulate_media(media='print')
        if errors:raise ValueError(errors)
        overflow=p.evaluate('''()=>[...document.querySelectorAll('#printMount>.leaf-frame')].flatMap((f,i)=>{const leaf=f.querySelector('.leaf'),foot=f.querySelector('.leaf-foot');if(!foot)return[];const limit=foot.getBoundingClientRect().top;return [...f.querySelectorAll('.leaf-body p,.leaf-body h2,.leaf-body table,.leaf-body .writing-prompts,.leaf-body .v56-practice')].filter(e=>e.getBoundingClientRect().bottom>limit-1).map(e=>({page:i+1,tag:e.tagName,text:e.textContent.slice(0,60)}))})''')
        if overflow:raise ValueError('Page content overlaps footer; split the page: '+json.dumps(overflow,ensure_ascii=False))
        tip_collisions=p.evaluate('''()=>[...document.querySelectorAll('#printMount>.leaf-frame')].flatMap((f,i)=>{const tip=f.querySelector('.parent-reading-tip');if(!tip)return[];const t=tip.getBoundingClientRect();return [...f.querySelectorAll('.leaf-body p,.leaf-body h2,.leaf-body table,.leaf-body .writing-prompts,.leaf-body .v56-practice')].filter(e=>!e.closest('.parent-reading-tip')).filter(e=>{const r=e.getBoundingClientRect();return r.left<t.right&&r.right>t.left&&r.top<t.bottom&&r.bottom>t.top}).map(e=>({page:i+1,text:e.textContent.slice(0,60)}))})''')
        if tip_collisions:raise ValueError('Reading tip overlaps reading content; split or recompose the page: '+json.dumps(tip_collisions,ensure_ascii=False))
        browser_pdf=a.out/'a5.pdf'
        if calibrated:
            (a.out/'_render').mkdir();browser_pdf=a.out/'_render/browser-a5.pdf'
        p.pdf(path=str(browser_pdf),prefer_css_page_size=True,print_background=True);b.close()
    export_calibration=None
    if calibrated:
        from pdf_export_profile import normalize
        export_calibration=normalize(browser_pdf,a.out/'a5.pdf',r/'export-geometry.json',data['layout_ids'])
    # Exact-reference mode retains the approved PDF's own edge geometry.
    print_blanks=[] if data.get('reference_case') else clear_print_blanks(a.out/'a5.pdf',data)
    import pymupdf as fitz
    pdf=fitz.open(a.out/'a5.pdf')
    if len(pdf)!=len(data['pages']):raise ValueError('Printed page count mismatch')
    order=impose(a.out/'a5.pdf',a.out/'a4.pdf',data['book_data'][-1].get('label')=='封底');pngdir=a.out/'png';pngdir.mkdir()
    poppler=shutil.which('pdftoppm')
    if not poppler:raise ValueError('Poppler pdftoppm is required for reference-quality PNG export')
    staging=a.out/'_png-render';staging.mkdir()
    subprocess.run([poppler,'-r','300','-png',str(a.out/'a5.pdf'),str(staging/'page')],check=True)
    rendered={int(p.stem.rsplit('-',1)[1]):p for p in staging.glob('page-*.png')}
    if set(rendered)!=set(range(1,len(pdf)+1)):raise ValueError('PNG page count mismatch')
    with zipfile.ZipFile(a.out/'png.zip','w',zipfile.ZIP_STORED) as z:
        for i in range(1,len(pdf)+1):
            name=config['png_prefix']+str(i).zfill(2)+'.png';path=pngdir/name;shutil.move(str(rendered[i]),str(path));z.write(path,name)
    staging.rmdir()
    pdf.close();(a.out/'manuscript.md').write_bytes(md)
    for key,name in [('a5pdf','a5.pdf'),('a4pdf','a4.pdf'),('pngzip','png.zip')]:payloads[key]=(a.out/name).read_bytes()
    (a.out/'book.html').write_text(assemble(shell,data,config,payloads),encoding='utf-8',newline='')
    report={'art_mode':mode,'export_profile':data.get('export_profile','reference_exact' if calibrated else 'shared'),'pages':len(data['pages']),'dpi':300,'all_attachments_rebuilt':True,'source_files':{n:hashlib.sha256((r/n).read_bytes()).hexdigest() for n in ['reader-pages.json','reader-shell.html','reader-config.json']},'manuscript_sha256':hashlib.sha256(md).hexdigest(),'imposition':order,'paragraph_coverage':'pass','footer_overlap_check':'pass','export_calibration':export_calibration,'print_blank_pages':print_blanks,'visual_review':'pending','product_quality':'unreviewed; technical export does not establish approved-product quality','formal_candidate_ready':False,'files':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in a.out.iterdir() if p.is_file()}}
    (a.out/'publication.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print('Rebuilt all original-layout attachments: '+str(len(data['pages']))+' pages')

if __name__=='__main__':main()
