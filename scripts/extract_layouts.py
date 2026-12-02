"""One-time extraction of lossless original page designs and explicit field data."""
import argparse,hashlib,html,json,re
from html.parser import HTMLParser
from pathlib import Path

class Slots(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=True);self.source=source;self.lines=[0];self.stack=[];self.slots=[];self.fields={}
        self.lines += [m.end() for m in re.finditer('\n',source)]
    def source_offset(self):
        line,col=self.getpos();return self.lines[line-1]+col
    def add(self,start,end,value,kind,context):
        key='f'+str(len(self.fields)+1).zfill(3);self.fields[key]={'value':value,'raw':self.source[start:end],'kind':kind,'context':context};self.slots.append((start,end,key))
    def handle_starttag(self,tag,attrs):
        raw=self.get_starttag_text();start=self.source_offset();attr=dict(attrs);classes=attr.get('class','')
        for m in re.finditer(r'\b(aria-label|title|data-speak|data-char|data-stroke-names)="([^"]*)"',raw):
            self.add(start+m.start(2),start+m.end(2),html.unescape(m[2]),'attribute',m[1])
        if tag not in ('br','img','meta','link','input','hr','source','wbr','area','base','embed','param','track','col'):
            self.stack.append((tag,classes))
    def handle_startendtag(self,tag,attrs):pass
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:self.stack=self.stack[:i];break
    def handle_data(self,value):
        if not value.strip():return
        start=self.source_offset();end=self.source.find('<',start)
        if end<0:end=len(self.source)
        context='/'.join(t+('.'+c if c else '') for t,c in self.stack)
        self.add(start,end,value,'text',context)
    def template(self):
        result=self.source
        for start,end,key in sorted(self.slots,reverse=True):result=result[:start]+'@@'+key+'@@'+result[end:]
        return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('project',type=Path);ap.add_argument('--library',type=Path,required=True);ap.add_argument('--reference-plan',type=Path,required=True);a=ap.parse_args()
    if a.library.exists() and any(a.library.iterdir()):raise ValueError('Library output already exists')
    a.library.mkdir(parents=True,exist_ok=True)
    data=json.loads((a.project/'reader-pages.json').read_text(encoding='utf-8'));designs={};pages=[]
    for index,p in enumerate(data['pages'],1):
        parser=Slots(p['html']);parser.feed(p['html']);layout='layout-'+str(index).zfill(2);designs[layout]={'html':parser.template(),'fields':{k:{x:v[x] for x in ('kind','context','raw','value')} for k,v in parser.fields.items()},'source_page':index}
        reconstructed=re.sub(r'@@(f\d+)@@',lambda m:parser.fields[m[1]]['raw'],designs[layout]['html'])
        if reconstructed!=p['html']:raise ValueError('Lossless extraction failed')
        pages.append({'layout':layout,'id':p['id'],'fields':{k:v['value'] for k,v in parser.fields.items()},'metadata':data['book_data'][index-1]})
    shell=(a.project/'reader-shell.html').read_text(encoding='utf-8')
    # :is keeps original ID specificity while allowing a layout to appear repeatedly.
    shell=re.sub(r'#leaf-(\d+)(?!\d)',lambda m:':is(#namebook-layout-specificity,[data-layout="layout-'+m[1].zfill(2)+'"])',shell)
    (a.library/'shell.html').write_text(shell,encoding='utf-8',newline='')
    (a.library/'layouts.json').write_text(json.dumps(designs,ensure_ascii=False,indent=2),encoding='utf-8')
    config=json.loads((a.project/'reader-config.json').read_text(encoding='utf-8'))
    plan={'id':'sun-shuyue','title':'《姓名之书》· 孙书悦｜典藏数字与实体双栖全本 v2.1','lang':'zh-Hans','reference_case':True,'config':config,'pages':pages}
    a.reference_plan.write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Extracted '+str(len(designs))+' lossless layouts; explicit content fields '+str(sum(len(x['fields']) for x in pages)))

if __name__=='__main__':main()
