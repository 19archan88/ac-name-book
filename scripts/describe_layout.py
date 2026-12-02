"""Inspect one original-quality design without loading the entire library."""
import argparse,json
from pathlib import Path

def main():
    ap=argparse.ArgumentParser();ap.add_argument('layout',nargs='?');a=ap.parse_args();root=Path(__file__).parent.parent/'assets/original-layouts';designs=json.loads((root/'layouts.json').read_text(encoding='utf-8'))
    if not a.layout:
        for key,d in designs.items():
            titles=[f['value'] for f in d['fields'].values() if 'h2.title' in f['context'] or 'cover-title' in f['context']]
            print(key+' | '+str(len(d['fields']))+' fields | '+' '.join(titles))
    else:
        d=designs[a.layout];print(json.dumps({'layout':a.layout,'fields':{k:{'kind':v['kind'],'context':v['context'],'reference_value':v['value']} for k,v in d['fields'].items()}},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
