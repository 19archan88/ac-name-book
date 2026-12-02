"""Safe semantic content blocks within the approved page typography."""
import html,math,re

def esc(v):return html.escape(str(v),quote=True)
def paragraph(text):return '<p class="stanza">'+esc(text).replace('\n','<br>')+'</p>'

def content_markup(c,chapter):
    if c.get('notes'):
        raise ValueError('Unclassified notes are not publishable. Use culture_blocks for reading content, reading_tips for actions, and keep editorial notes outside the book.')
    title=c.get('title','');eyebrow=c.get('eyebrow',chapter);paras=c.get('paragraphs',[]);spoken=[];chunks=[]
    if c.get('format')=='chapter':
        return '<div class="chapter-copy"><span class="eyebrow">'+esc(eyebrow)+'</span><div class="chapter-big">'+esc(c.get('chapter',chapter))+'</div><div class="chapter-line"></div><div class="chapter-slogan">'+esc(c.get('slogan',''))+'</div></div>',c.get('chapter',chapter)+'。'+c.get('slogan','')
    culture=c.get('kind')=='culture' or c.get('audience')=='adult'
    if c.get('glyph'):
        g=c['glyph'];chunks.append('<div class="glyph-row"><strong>'+esc(g['char'])+'</strong><span class="glyph-divider"></span><strong lang="zh-Hant">'+esc(g.get('traditional',g['char']))+'</strong><span class="glyph-pinyin">'+esc(g['pinyin'])+'</span></div><button class="speaker" data-speak="'+esc(g['char'])+'" aria-label="点读'+esc(g['char'])+'">点读这个字</button>');spoken.append(g['char']+' '+g['pinyin'])
    chunks.append('<div class="'+('note-full' if culture else 'prose')+'" data-narrate="learning">'+''.join(paragraph(p) for p in paras)+'</div>');spoken.extend(paras)
    if c.get('memory'):
        chunks.append('<div class="study-memory"><b>一句话记住</b>'+paragraph(c['memory'])+'</div>');spoken.append(c['memory'])
    if c.get('rows'):
        if any(len(row)!=2 for row in c['rows']):raise ValueError('Study rows require 2 columns')
        chunks.append('<div class="study-dataset"><table><tbody>'+''.join('<tr>'+''.join('<td>'+esc(t).replace('\n','<br>')+'</td>' for t in row)+'</tr>' for row in c['rows'])+'</tbody></table></div>');spoken.extend('：'.join(row) for row in c['rows'])
    if c.get('activities'):
        chunks.append('<div class="activity-items">'+''.join(paragraph(t) for t in c['activities'])+'</div>');spoken.extend(c['activities'])
    if c.get('question'):
        chunks.append('<div class="answer-area"><span>我来回答</span><div>'+esc(c['question'])+'</div><div class="write-box"></div></div>');spoken.append(c['question'])
    if c.get('writing_prompts'):
        chunks.append('<div class="writing-prompts">'+''.join('<div class="write-prompt"><div>'+esc(t)+'</div><div class="write-lines"></div></div>' for t in c['writing_prompts'])+'</div>')
    for block in c.get('culture_blocks',[]):
        texts=block['paragraphs'];heading=block.get('title','')
        chunks.append('<section class="culture-block" data-narrate="learning">'+('<h3>'+esc(heading)+'</h3>' if heading else '')+''.join(paragraph(t) for t in texts)+'</section>');spoken.extend(([heading] if heading else [])+texts)
    cls='note-page culture-copy' if culture else 'study-copy' if c.get('glyph') else 'activity-copy' if c.get('activities') else 'story-copy'
    heading=('<h2 class="'+('note-title nonprimary-heading' if culture else 'title')+'">'+esc(title)+'</h2>') if title else ''
    body='<div class="'+cls+' semantic-copy"><span class="eyebrow">'+esc(eyebrow)+'</span>'+heading+(''.join(chunks))+'</div>'
    tips=c.get('reading_tips',[])
    if tips:
        body+='<aside class="parent-reading-tip" role="note" data-narrate="exclude"><svg aria-hidden="true" class="tip-dash-line" viewBox="0 0 450 1" preserveAspectRatio="none"><line x1="0" y1=".5" x2="450" y2=".5" stroke="#849689" stroke-width=".4" stroke-dasharray="1.4 3.9"/></svg><span class="parent-tip-title">给大人的阅读提示</span><div class="parent-tip-copy">'+''.join(paragraph(t) for t in tips)+'</div></aside>'
    return '<div class="semantic-page">'+body+'</div>','\n'.join(([title] if title else [])+spoken)

def illustration_markup(shapes):
    thread=None;object_offset=(0,0);thread_offset=(0,0);object_scale=1
    if isinstance(shapes,dict):
        thread=shapes.get('thread');object_offset=shapes.get('object_offset',(0,0));thread_offset=shapes.get('thread_offset',(0,0));object_scale=shapes.get('object_scale',1);shapes=shapes.get('objects',[])
    if not math.isfinite(float(object_scale)) or not 0<float(object_scale)<=4:raise ValueError('Invalid illustration scale')
    for offset in (object_offset,thread_offset):
        if len(offset)!=2 or not all(math.isfinite(float(v)) for v in offset):raise ValueError('Invalid illustration offset')
    parts=[];allowed={'path':{'d'},'circle':{'cx','cy','r'},'rect':{'x','y','width','height','rx'},'line':{'x1','x2','y1','y2'},'text':{'x','y'}}
    for shape in shapes:
        tag=shape['tag']
        if tag not in allowed:raise ValueError('Unsupported illustration shape')
        attrs={}
        for k,v in shape.items():
            if k in ('tag','text'):continue
            if k=='d':
                if not re.fullmatch(r'[MmLlCcQqSsTtHhVvZz0-9., eE+\-]+',v):raise ValueError('Invalid illustration path')
            elif k in ('stroke','fill'):
                if not re.fullmatch(r'none|#[0-9a-fA-F]{3,8}',v):raise ValueError('Invalid color')
            elif k in allowed[tag] or k in ('stroke-width','opacity'):
                if not math.isfinite(float(v)):raise ValueError('Nonfinite illustration coordinate')
            else:raise ValueError('Unsupported illustration attribute')
            attrs[k]=str(v)
        attributes=' '.join(k+'="'+esc(v)+'"' for k,v in attrs.items())
        parts.append('<text class="ghost-character" '+attributes+'>'+esc(shape.get('text',''))+'</text>' if tag=='text' else '<'+tag+' '+attributes+'/>')
    parts=['<g transform="translate('+esc(object_offset[0])+' '+esc(object_offset[1])+') scale('+esc(object_scale)+')">'+''.join(parts)+'</g>']
    if thread:
        d=thread['d']
        if not re.fullmatch(r'[MmLlCcQqSsTtHhVvZz0-9., eE+\-]+',d):raise ValueError('Invalid narrative thread path')
        parts.append('<g transform="translate('+esc(thread_offset[0])+' '+esc(thread_offset[1])+')"><defs><linearGradient id="semantic-thread" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#667a79"/><stop offset=".48" stop-color="#2e4e58"/><stop offset=".9" stop-color="#b64f3f"/></linearGradient></defs><path class="mother-thread ink-thread" d="'+esc(d)+'" stroke="url(#semantic-thread)" fill="none"/>')
        if 'pulse' in thread:
            x,y=thread['pulse']
            if not all(math.isfinite(float(v)) for v in (x,y)):raise ValueError('Invalid thread pulse')
            parts.append('<circle class="thread-pulse" cx="'+esc(x)+'" cy="'+esc(y)+'" r="3"/>')
        parts.append('</g>')
    return '<div class="art-veil semantic-art" aria-hidden="true"><svg class="motif-svg" viewBox="0 0 720 740">'+''.join(parts)+'</svg></div>'
