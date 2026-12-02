"""Track editorial and visual acceptance separately from technical file checks.

This verifies review coverage and evidence files, not literary or visual quality.
Review judgments must come from actually reading and inspecting the named output.
"""
import argparse,hashlib,json
from pathlib import Path

DOMAINS=('literature','content_roles','typography','motif_illustration','page_composition','ending','cross_format')

def project_hash(folder):
    files={name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ('reader-pages.json','reader-shell.html','reader-config.json')}
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest()

def evaluate(project,review,base,fingerprint):
    issues=[];pages=project['pages'];ids=[p.get('id') for p in pages]
    if review.get('project_sha256')!=fingerprint:issues.append('Review does not match current project content, fonts, styles or reader configuration')
    def evidence(item,label):
        if item.get('status') not in ('pass','not_applicable'):issues.append(label+': no passing review')
        if not item.get('reason'):issues.append(label+': missing judgment/reason')
        if item.get('status')=='not_applicable':return
        paths=item.get('evidence',[])
        if not paths:issues.append(label+': missing evidence files')
        for name in paths:
            if not (base/name).is_file():issues.append(label+': evidence file not found: '+name)
    for key in DOMAINS:
        item=review.get('domains',{}).get(key,{})
        if item.get('status')=='not_applicable':issues.append(key+': whole-book domain cannot be skipped')
        evidence(item,key)
    rows=review.get('pages',[])
    if len(rows)!=len(ids) or [p.get('id') for p in rows]!=ids:issues.append('Every page, including unchanged/blank pages, needs an ordered review')
    for row in rows:
        evidence(row,'page '+str(row.get('id')))
        for key in ('reference','differences','composition'):
            if not row.get(key):issues.append('page '+str(row.get('id'))+': missing '+key)
    if review.get('unresolved'):issues.append('Unresolved editorial/visual findings remain')
    return {'editorial_evidence_coverage':'pass' if not issues else 'fail','formal_candidate_ready':not issues,'user_accepted':False,'issues':issues,'limits':'Evidence coverage only; human judgments are not independently certified by this script.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--review',type=Path);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--template',action='store_true');a=ap.parse_args()
    data=json.loads((a.project/'reader-pages.json').read_text(encoding='utf-8'));fingerprint=project_hash(a.project)
    if a.template:
        pending={'status':'pending','reason':'','evidence':[]}
        result={'project_sha256':fingerprint,'domains':{k:dict(pending) for k in DOMAINS},'pages':[dict(pending,id=p['id'],reference='',differences='',composition='') for p in data['pages']],'unresolved':[]}
        a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print('Created pending review; no page was marked passed');return
    if not a.review:ap.error('--review is required unless --template is used')
    result=evaluate(data,json.loads(a.review.read_text(encoding='utf-8')),a.review.parent,fingerprint)
    a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in result.items() if k!='issues'},ensure_ascii=False));print(str(len(result['issues']))+' findings; details saved in '+str(a.out))
    if not result['formal_candidate_ready']:raise SystemExit(2)

if __name__=='__main__':main()
