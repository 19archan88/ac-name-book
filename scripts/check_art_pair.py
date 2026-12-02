"""Verify two projects differ only in interior narrative art, including layout."""
import argparse,json
from pathlib import Path
from art_mode import without_narrative_art
from rebuild_original import assemble

SNAPSHOT=r'''selector=>[...document.querySelectorAll(selector+' .leaf-frame')].map(frame=>{
 const leaf=frame.querySelector('.leaf'),base=leaf.getBoundingClientRect(),out=[];
 const walk=document.createTreeWalker(leaf,NodeFilter.SHOW_TEXT);
 while(walk.nextNode()){
  const node=walk.currentNode,e=node.parentElement;
  if(!node.textContent.trim()||e.closest('.art-veil,[data-art-role="narrative"],script,style'))continue;
  const range=document.createRange();range.selectNodeContents(node);
  const rects=[...range.getClientRects()].map(r=>[r.x-base.x,r.y-base.y,r.width,r.height].map(v=>Math.round(v*1000)/1000));
  out.push([node.textContent,rects]);
 }
 return out;
})'''

def load(root):
    return ((root/'reader-shell.html').read_text('utf-8'),json.loads((root/'reader-pages.json').read_text('utf-8')),json.loads((root/'reader-config.json').read_text('utf-8')))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('illustrated',type=Path);ap.add_argument('cover_only',type=Path);ap.add_argument('--browser',required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    left,right=load(a.illustrated),load(a.cover_only);ls,ld,lc=left;rs,rd,rc=right
    assert ld['art_mode']=='illustrated' and rd['art_mode']=='cover_only'
    assert ls==rs,'Reader shells differ';assert ld['book_data']==rd['book_data'],'Narration/metadata differ'
    assert ld['export_profile']==rd['export_profile'],'Print profiles differ'
    assert {k:v for k,v in lc.items() if k not in ('files','png_prefix','art_mode')}=={k:v for k,v in rc.items() if k not in ('files','png_prefix','art_mode')}
    assert len(ld['pages'])==len(rd['pages']);n=len(ld['pages'])
    for i,(x,y) in enumerate(zip(ld['pages'],rd['pages'])):
        assert x['before']==y['before']
        # The actual front cover remains byte-identical, all others lose only art.
        expected=x['html'] if i+1==lc.get('cover_page',1) else without_narrative_art(x['html'])
        assert expected==y['html'],f'Non-art page markup differs on {i+1}'
    a.out.mkdir(parents=True,exist_ok=True)
    from playwright.sync_api import sync_playwright
    snapshots={};errors={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.browser,headless=True)
        for name,(shell,data,config) in [('illustrated',left),('cover_only',right)]:
            preview=a.out/(name+'-preview.html')
            preview.write_text(assemble(shell,data,config,dict.fromkeys(['markdown','a5pdf','a4pdf','pngzip'],b'')),'utf-8',newline='')
            p=browser.new_page(viewport={'width':1440,'height':1000});err=[];p.on('pageerror',lambda e:err.append(str(e)));p.goto(preview.resolve().as_uri());p.evaluate('document.fonts.ready');p.emulate_media(media='print')
            values={'print':p.evaluate(SNAPSHOT,'#printMount')};assert len(values['print'])==n
            p.pdf(path=str(a.out/(name+'-print.pdf')),prefer_css_page_size=True,print_background=True)
            p.emulate_media(media='screen');p.locator('[data-view="single"]').first.evaluate('(e)=>e.click()');p.locator('#tocToggle').click();values['desktop']=[]
            for i in range(1,n+1):
                p.locator('.toc-leaf[data-n="'+str(i)+'"]').evaluate('(e)=>e.click()');values['desktop']+=p.evaluate(SNAPSHOT,'#spreadShell')
            p.locator('[data-view="double"]').first.evaluate('(e)=>e.click()');values['desktop_double']=[]
            for i in [1,*range(2,n+1,2)]:
                p.locator('.toc-leaf[data-n="'+str(i)+'"]').evaluate('(e)=>e.click()');values['desktop_double']+=p.evaluate(SNAPSHOT,'#spreadShell')
            for _ in range(5):p.locator('[data-zoom="plus"]').first.evaluate('(e)=>e.click()')
            values['zoom_150']=p.evaluate(SNAPSHOT,'#spreadShell')
            for width in (320,390):
                p.set_viewport_size({'width':width,'height':844});p.reload();p.evaluate('document.fonts.ready');p.wait_for_timeout(100)
                assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
                values[str(width)]=p.evaluate(SNAPSHOT,'#spreadShell');assert len(values[str(width)])==n
            assert not err,err;snapshots[name]=values;errors[name]=err;p.close()
        browser.close()
    scopes=('print','desktop','desktop_double','zoom_150','320','390')
    for scope in scopes:
        assert snapshots['illustrated'][scope]==snapshots['cover_only'][scope],f'Non-art text geometry/wrapping differs in {scope}'
    report={'pages':n,'same_cover_and_nonart_markup':True,'same_narration':True,'same_reader_shell':True,'same_nonart_text_geometry':list(scopes),'javascript_errors':errors,'scope':'Project-page layout comparison; run check_original.py separately on each full publication'}
    (a.out/'art-pair-checks.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf-8');print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
