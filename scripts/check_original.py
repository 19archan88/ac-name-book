"""Validate files and browser behaviour of an original-layout publication."""
import argparse,base64,json,re,zipfile
from pathlib import Path
import pymupdf as fitz
from playwright.sync_api import sync_playwright

def main():
    ap=argparse.ArgumentParser();ap.add_argument('publication',type=Path);ap.add_argument('--browser',required=True);ap.add_argument('--expected-name',required=True);ap.add_argument('--expected-pages',type=int,required=True);ap.add_argument('--expected-art-mode',choices=('illustrated','cover_only'));a=ap.parse_args();r=a.publication;n=a.expected_pages
    source=(r/'book.html').read_text(encoding='utf-8');config=json.loads(re.search(r'id="reader-config">(.*?)</script>',source,re.S)[1]);metadata=json.loads(re.search(r'const BOOK_DATA=(\[.*?\]);',source,re.S)[1])
    assert len(metadata)==n
    mode=config.get('art_mode','illustrated')
    assert mode in ('illustrated','cover_only')
    if a.expected_art_mode:assert mode==a.expected_art_mode,'Illustration mode mismatch'
    if mode=='cover_only':
        from lxml import html
        template=re.search(r'<template\b[^>]*id="sourceLeaves"[^>]*>(.*?)</template>',source,re.S)[1]
        leaves=html.fragments_fromstring(template)
        articles=[e for e in leaves if not isinstance(e,str) and e.tag=='article']
        assert len(articles)==n
        for index,article in enumerate(articles):
            if index+1==config.get('cover_page',1):continue
            assert not article.xpath('.//*[contains(concat(" ",normalize-space(@class)," ")," art-veil ") or @data-art-role="narrative"]'),'Interior narrative art remains'
    for key,file in [('markdown','manuscript.md'),('a5pdf','a5.pdf'),('a4pdf','a4.pdf'),('pngzip','png.zip')]:assert base64.b64decode(re.search(r'id="resource-'+key+'"[^>]*>(.*?)</script>',source,re.S)[1])==(r/file).read_bytes()
    with zipfile.ZipFile(r/'png.zip') as z:
        assert len(z.namelist())==n
        for file in z.namelist():assert z.read(file)==(r/'png'/file).read_bytes()
    doc=fitz.open(r/'a5.pdf');booklet=fitz.open(r/'a4.pdf');assert len(doc)==n and len(booklet)==((n+3)//4)*2
    text=''.join(p.get_text() for p in doc);assert a.expected_name in text
    if a.expected_name!='孙书悦':assert '孙书悦' not in text
    for p in doc:assert abs(p.rect.width-148*72/25.4)<1 and abs(p.rect.height-210*72/25.4)<1
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.browser,headless=True);p=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.goto((r/'book.html').resolve().as_uri());p.evaluate('document.fonts.ready')
        assert p.locator('#pagePlace').inner_text()=='1 / '+str(n)
        p.locator('#tocToggle').click();assert p.locator('.toc-leaf').count()==n
        details=p.locator('details').filter(has=p.locator('.toc-leaf[data-n="'+str(n)+'"]'))
        if details.get_attribute('open') is None:details.locator('summary').click()
        p.locator('.toc-leaf[data-n="'+str(n)+'"]').click();assert p.locator('#pagePlace').inner_text()==str(n)+' / '+str(n)
        p.locator('#exportOpen').click();p.locator('[data-export="pdf"]').click();assert str(((n+3)//4)*2)+'面' in p.locator('#infoModal').inner_text()
        with p.expect_download() as dl:p.get_by_role('button',name='A5 阅读与印刷 PDF · '+str(n)+'页',exact=True).click()
        assert Path(dl.value.path()).read_bytes()==(r/'a5.pdf').read_bytes();assert dl.value.suggested_filename==config['files']['a5pdf']
        if p.locator('#modalClose').is_visible():p.locator('#modalClose').click()
        ids=p.evaluate("[...document.querySelector('#sourceLeaves').content.querySelectorAll('[id]')].map(e=>e.id)");assert len(ids)==len(set(ids))
        if a.expected_name!='孙书悦':assert '孙书悦' not in p.locator('#sourceLeaves').text_content()
        p.set_viewport_size({'width':390,'height':844});p.reload();p.wait_for_timeout(300);assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1');p.screenshot(path=str(r/'mobile.png'))
        # TTS behaviour uses a deterministic substitute, without claiming device voice validation.
        p.evaluate("""()=>{window.spoken=[];window.lastSpeech=null;window.speechSynthesis.speak=u=>{spoken.push(u.text);lastSpeech=u};window.speechSynthesis.cancel=()=>{};}""")
        p.locator('#audioMobile').click();p.locator('#readFromStart').click();assert p.evaluate('spoken.length')==1
        assert p.evaluate('spoken[0]')==metadata[0]['narration']
        p.locator('#audioMobile').click();p.locator('#stopAudio').click()
        assert not errors,errors;browser.close()
    report={'name':a.expected_name,'pages':n,'pdf_sizes_and_counts':'pass','embedded_resources':'pass','zip_matches_png':'pass','directory_and_last_page':'pass','download_bytes_and_name':'pass','unique_page_and_svg_ids':'pass','mobile_width':'pass','speech_request_and_stop':'pass','actual_device_voice':'not tested','javascript_errors':errors,'visual_review':'requires image inspection'}
    (r/'checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
