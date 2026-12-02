"""Assemble an extracted approved case and verify its exact round trip.
Supports editing page HTML and metadata without reading the original HTML.
It does not claim cross-name generation or republish stale attachments as current.
"""
import argparse,base64,hashlib,json,re
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--out',type=Path,required=True);args=ap.parse_args();root=args.project
    manifest=json.loads((root/'reference.json').read_text(encoding='utf-8'));data=json.loads((root/'pages.json').read_text(encoding='utf-8'))
    metadata=data['book_data'];raw=data['book_data_raw'];unchanged_metadata=json.loads(raw)==metadata
    values={'SOURCE_PAGES':''.join(p['before']+p['html'] for p in data['pages'])+data['after'],'BOOK_DATA':raw if unchanged_metadata else json.dumps(metadata,ensure_ascii=False,separators=(',',':'))}
    for r in manifest['resources']:
        b=(root/r['file']).read_bytes()
        if hashlib.sha256(b).hexdigest()!=r['sha256']:raise ValueError('Changed attachment needs separate validation: '+r['file'])
        values['RESOURCE_'+r['key']]=base64.b64encode(b).decode()
    shell=(root/'shell.html').read_bytes().decode('utf-8')
    result=re.sub(r'@@(SOURCE_PAGES|BOOK_DATA|RESOURCE_[a-z0-9]+)@@',lambda m:values[m[1]],shell).encode('utf-8')
    digest=hashlib.sha256(result).hexdigest();same=digest==manifest['source_sha256']
    # Until a changed-case attachment rebuild exists, refuse mixed-version publication.
    if not same:raise ValueError('Edited case detected: rebuild and validate publication attachments before publishing')
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_bytes(result)
    report={'source_sha256':manifest['source_sha256'],'rebuilt_sha256':digest,'byte_identical':same,'pages':len(data['pages']),'input_original_html_required':False,'scope':'approved case reproduction, not general generation'}
    args.out.with_suffix('.verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))

if __name__=='__main__':main()
