"""Parameterize the approved reader without altering original page layout."""
import argparse,hashlib,json,re
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);args=ap.parse_args();r=args.project
    data=json.loads((r/'pages.json').read_text(encoding='utf-8'));shell=(r/'shell.html').read_text(encoding='utf-8-sig')
    js=re.findall(r'<script>(.*?)</script>',shell,re.S)[-1]
    chapters=re.search(r'const chapters=(.*?);',js)[1]
    pnames=re.search(r'const pnames=(.*?);',js)[1]
    # Preserve literal defaults for exact case behaviour while exposing them as data.
    config={'id':'sunshuyue','name':'孙书悦','storage_key':'namebook.formal.sunshuyue.position','chapter_names':{'始':'卷首 · 始','来':'第一部 · 来','在':'第二部 · 在','去':'第三部 · 去','终':'卷终 · 终'},'files':{'markdown':'始来在去终_内容.md','a5pdf':'始来在去终_A5阅读版.pdf','a4pdf':'始来在去终_A4骑马钉版.pdf','pngzip':'始来在去终_逐页PNG.zip'},'png_prefix':'姓名之书_孙书悦_','a4_sides':28}
    # Existing literary-unit labels become editable configuration.
    config['unit_labels']=dict(re.findall(r"(P\d+):'([^']*)'",pnames))
    for p in data['book_data']:
        p['toc_group']='自留白' if p['blank'] else '尾声' if p['label']=='故事仍在继续' else '封底' if p['label']=='封底' else p['source']
    js=js.replace('const chapters='+chapters+';',"const config=JSON.parse(document.getElementById('reader-config').textContent);const TOTAL=BOOK_DATA.length;const chapters=[];for(const p of BOOK_DATA){let c=chapters.at(-1);if(!c||c.ch!==p.chapter){c={ch:p.chapter,name:config.chapter_names[p.chapter]||p.chapter,start:p.n,end:p.n};chapters.push(c)}else c.end=p.n}")
    js=js.replace('const pnames='+pnames+';','const pnames=config.unit_labels;')
    js=js.replace("const storageKey='namebook.formal.sunshuyue.position';","const storageKey=config.storage_key||('namebook.'+config.id+'.position');")
    js=js.replace('// The authoritative 56 physical A5 sheets are the original text-and-vector HTML, not page images.','// Physical pages and reader limits derive from BOOK_DATA.')
    for var,key in [('DEFAULT_MD','markdown'),('A5_FILE','a5pdf'),('A4_FILE','a4pdf'),('PNG_FILE','pngzip')]:
        js=re.sub(r"const "+var+r"='[^']*';",'const '+var+'=config.files.'+key+';',js)
    js=js.replace("'A5 阅读与印刷 PDF · 54页'","`A5 阅读与印刷 PDF · ${TOTAL}页`").replace("'A4 对折骑马钉 PDF · 28面'","`A4 对折骑马钉 PDF · ${config.a4_sides}面`").replace("'全册54页 PNG · ZIP'","`全册${TOTAL}页 PNG · ZIP`")
    js=js.replace("'姓名之书_孙书悦_'+",'config.png_prefix+')
    js=js.replace("if(p.n===50)k='自留白';if(p.n===51||p.n===52)k='自留白';if(p.n===53)k='尾声';if(p.n===56)k='封底';","k=p.toc_group||k;")
    # All remaining numeric 54 tokens in this reader represent page limits.
    js=re.sub(r'\b54\b','TOTAL',js).replace(' / TOTAL',' / ${TOTAL}')
    old=re.findall(r'<script>(.*?)</script>',shell,re.S)[-1];shell=shell.replace('<script>'+old+'</script>','<script type="application/json" id="reader-config">@@READER_CONFIG@@</script><script>'+js+'</script>')
    (r/'reader-shell.html').write_text(shell,encoding='utf-8',newline='')
    (r/'reader-config.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    (r/'reader-pages.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    guard={'pages_sha256':hashlib.sha256(json.dumps(data['pages'],ensure_ascii=False).encode()).hexdigest(),'narration_sha256':hashlib.sha256(json.dumps(data['book_data'],ensure_ascii=False).encode()).hexdigest()}
    (r/'reader-guard.json').write_text(json.dumps(guard,indent=2),encoding='utf-8');print('Reader parameters extracted')

if __name__=='__main__':main()
