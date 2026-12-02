"""Apply explicit text edits to a copied original-layout project and manuscript.
Never edits the source directory. Matching counts prevent accidental broad replacement.
"""
import argparse,json,shutil,html
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--manuscript',type=Path,required=True);ap.add_argument('--edits',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise ValueError('Output project must not exist')
    data=json.loads((a.project/'reader-pages.json').read_text(encoding='utf-8'));md=a.manuscript.read_text(encoding='utf-8-sig');edits=json.loads(a.edits.read_text(encoding='utf-8-sig'))
    for e in edits:
        n=e['page'];old=e['old'];new=e['new'];count=e.get('count',1)
        if not isinstance(n,int) or not 1<=n<=len(data['pages']) or not old or not isinstance(new,str):raise ValueError('Invalid edit')
        p=data['pages'][n-1];raw_old=html.escape(old,quote=False);raw_new=html.escape(new,quote=False)
        if p['html'].count(raw_old)!=count:raise ValueError('Page text count mismatch; use exact existing contiguous text')
        if md.count(old)!=e.get('manuscript_count',count):raise ValueError('Manuscript count mismatch')
        narration=data['book_data'][n-1]['narration'];nc=e.get('narration_count',count)
        if narration.count(old)!=nc:raise ValueError('Narration count mismatch; specify 0 for excluded adult text')
        p['html']=p['html'].replace(raw_old,raw_new);md=md.replace(old,new)
        data['book_data'][n-1]['narration']=narration.replace(old,new)
    # Copies only template/data/config, never carries old attachments into an edited project.
    a.out.mkdir(parents=True)
    for name in ['reader-shell.html','reader-config.json']:shutil.copyfile(a.project/name,a.out/name)
    (a.out/'reader-pages.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    (a.out/'manuscript.md').write_text(md,encoding='utf-8',newline='')
    (a.out/'applied-edits.json').write_text(json.dumps(edits,ensure_ascii=False,indent=2),encoding='utf-8');print('Edited project prepared; rebuild attachments and inspect layout before delivery')

if __name__=='__main__':main()
