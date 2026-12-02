"""One layout, two illustration modes; never filter functional SVGs."""
from html.parser import HTMLParser
import re

MODES=('illustrated','cover_only')

def resolve_mode(plan, override=None):
    explicit=override is not None or 'art_mode' in plan
    mode=override if override is not None else plan.get('art_mode')
    if mode is None and plan.get('reference_case'):mode='illustrated'
    if mode not in MODES:
        raise ValueError('Choose art_mode illustrated (有图版) or cover_only (无图版) in the creative brief, or pass --art-mode. No implicit choice for a new book.')
    return mode,explicit

class ArtRanges(HTMLParser):
    def __init__(self,source):
        super().__init__(convert_charrefs=False)
        self.lines=[0]+[m.end() for m in re.finditer('\n',source)]
        self.stack=[];self.ranges=[]
    def source_offset(self):
        row,col=self.getpos();return self.lines[row-1]+col
    def handle_starttag(self,tag,attrs):
        if tag in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'):return
        attrs=dict(attrs)
        art='art-veil' in attrs.get('class','').split() or attrs.get('data-art-role')=='narrative'
        self.stack.append((tag,self.source_offset(),art))
    def handle_startendtag(self,tag,attrs):
        attrs=dict(attrs)
        if 'art-veil' in attrs.get('class','').split() or attrs.get('data-art-role')=='narrative':
            start=self.source_offset();self.ranges.append((start,start+len(self.get_starttag_text())))
    def handle_endtag(self,tag):
        for i in range(len(self.stack)-1,-1,-1):
            if self.stack[i][0]==tag:
                _,start,art=self.stack[i]
                if art:self.ranges.append((start,self.source_offset()+len(tag)+3))
                self.stack=self.stack[:i];break

def without_narrative_art(source):
    parser=ArtRanges(source);parser.feed(source);parser.close()
    if any(art for _,_,art in parser.stack):raise ValueError('Unclosed narrative art layer')
    # Remove only outermost ranges, leaving every other byte in place.
    ranges=[]
    for start,end in sorted(parser.ranges):
        if not ranges or start>=ranges[-1][1]:ranges.append((start,end))
    for start,end in reversed(ranges):source=source[:start]+source[end:]
    return source

def page_mode(source, mode, is_cover):
    return without_narrative_art(source) if mode=='cover_only' and not is_cover else source
