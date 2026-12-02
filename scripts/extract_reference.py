"""Extract the approved reference into lossless editable template and data.
This migration utility preserves the approved reader and layout verbatim.
"""
import argparse,base64,hashlib,json,re
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('source',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    source_text=args.source.read_text(encoding='utf-8')
    if not all('id="resource-'+k+'"' in source_text for k in ('markdown','a5pdf','a4pdf','pngzip')):
        raise ValueError('This requires a complete original with four embedded attachments. For the slim bundled reference, use assets/original-layouts/reference-plan.json and compose_original.py, then rebuild_original.py.')
    if args.out.exists() and any(args.out.iterdir()):raise ValueError('Use an empty extraction directory')
    args.out.mkdir(parents=True,exist_ok=True)
    original=args.source.read_bytes();shell=original.decode('utf-8');resources=[]
    def resource(m):
        key=m[2];payload=base64.b64decode(m[3]);name=key+{'markdown':'.md','a5pdf':'.pdf','a4pdf':'.pdf','pngzip':'.zip'}[key]
        (args.out/name).write_bytes(payload);resources.append({'key':key,'file':name,'sha256':hashlib.sha256(payload).hexdigest()})
        return m[1]+'@@RESOURCE_'+key+'@@'+m[4]
    shell=re.sub(r'(<script\b[^>]*id="resource-(markdown|a5pdf|a4pdf|pngzip)"[^>]*>)(.*?)(</script>)',resource,shell,flags=re.S)
    m=re.search(r'(<template\b[^>]*id="sourceLeaves"[^>]*>)(.*?)(</template>)',shell,re.S)
    if not m:raise ValueError('Source pages not found')
    body=m[2];pages=[];last=0
    for match in re.finditer(r'<article\b.*?</article>',body,re.S):
        raw=match[0];id_=re.search(r'\bid="([^"]+)"',raw)[1]
        pages.append({'id':id_,'before':body[last:match.start()],'html':raw});last=match.end()
    if not pages:raise ValueError('No pages extracted')
    data={'pages':pages,'after':body[last:]}
    shell=shell[:m.start(2)]+'@@SOURCE_PAGES@@'+shell[m.end(2):]
    m=re.search(r'const BOOK_DATA=(\[.*?\]);',shell,re.S)
    metadata=json.loads(m[1]);data['book_data']=metadata;data['book_data_raw']=m[1]
    if len(metadata)!=len(pages):raise ValueError('Metadata page mismatch')
    shell=shell[:m.start(1)]+'@@BOOK_DATA@@'+shell[m.end(1):]
    (args.out/'shell.html').write_bytes(shell.encode('utf-8'))
    (args.out/'pages.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest={'source_sha256':hashlib.sha256(original).hexdigest(),'pages':len(pages),'resources':resources,'status':'reference reproduction; reader still contains case-specific constants'}
    (args.out/'reference.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'pages':len(pages),'resources':len(resources)},ensure_ascii=False))

if __name__=='__main__':main()
