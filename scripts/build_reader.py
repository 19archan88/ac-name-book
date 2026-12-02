"""Build parameterized approved reader; block content edits until attachments rebuild."""
import argparse,base64,hashlib,json,re
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();r=a.project
    data=json.loads((r/'reader-pages.json').read_text(encoding='utf-8'));config=json.loads((r/'reader-config.json').read_text(encoding='utf-8'));guard=json.loads((r/'reader-guard.json').read_text());manifest=json.loads((r/'reference.json').read_text(encoding='utf-8'))
    digest=lambda x:hashlib.sha256(json.dumps(x,ensure_ascii=False).encode()).hexdigest()
    if digest(data['pages'])!=guard['pages_sha256'] or digest(data['book_data'])!=guard['narration_sha256']:raise ValueError('Content changed: rebuild attachments before publishing')
    if len(data['pages'])!=len(data['book_data']):raise ValueError('Page count mismatch')
    values={'SOURCE_PAGES':''.join(p['before']+p['html'] for p in data['pages'])+data['after'],'BOOK_DATA':json.dumps(data['book_data'],ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'),'READER_CONFIG':json.dumps(config,ensure_ascii=False).replace('<','\\u003c')}
    for res in manifest['resources']:
        b=(r/res['file']).read_bytes()
        if hashlib.sha256(b).hexdigest()!=res['sha256']:raise ValueError('Attachment changed without verification')
        values['RESOURCE_'+res['key']]=base64.b64encode(b).decode()
    s=(r/'reader-shell.html').read_text(encoding='utf-8');s=re.sub(r'@@(SOURCE_PAGES|BOOK_DATA|READER_CONFIG|RESOURCE_[a-z0-9]+)@@',lambda m:values[m[1]],s)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(s,encoding='utf-8',newline='');print('Parameterized reader built')

if __name__=='__main__':main()
