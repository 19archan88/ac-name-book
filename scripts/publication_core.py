"""Shared font embedding and original-layout booklet imposition."""

import base64,io

def clear_print_blanks(pdf_path, page_data):
    """Remove browser canvas paint only on explicitly empty literary blank pages."""
    from pathlib import Path
    from lxml import html
    import pymupdf as fitz
    indices=[]
    for i,(page,meta) in enumerate(zip(page_data['pages'],page_data['book_data'])):
        if not meta.get('blank'):continue
        node=html.fromstring(page['html']);body=node.xpath('.//div[@class="leaf-body"]')
        if not body or ''.join(body[0].itertext()).strip() or body[0].xpath('.//svg|.//img|.//canvas|.//table'):raise ValueError('Blank metadata conflicts with visible content')
        indices.append(i)
    if not indices:return []
    path=Path(pdf_path);doc=fitz.open(path)
    for i in indices:
        page=doc[i]
        if page.get_text().strip() or list(page.annots() or []):raise ValueError('Refuse to clear a nonempty print page')
        doc.xref_set_key(page.xref,'Contents','[]')
    temp=path.with_name(path.stem+'.blank-clean.pdf');doc.save(temp,garbage=4,deflate=True);doc.close();temp.replace(path)
    return [i+1 for i in indices]

def font_css(font_path, text, font_index, family='BookFont', fallback_fonts=()):
    from fontTools.ttLib import TTFont
    from fontTools import subset
    missing={ord(c) for c in text if not c.isspace()};rules=[]
    for path,index in [(font_path,font_index),*((p,0) for p in fallback_fonts)]:
        font=TTFont(path,fontNumber=index);font.recalcTimestamp=False
        available=missing.intersection(font.getBestCmap())
        if not available:font.close();continue
        options=subset.Options();options.name_IDs=['*'];options.name_legacy=True;options.name_languages=['*']
        sub=subset.Subsetter(options=options);sub.populate(unicodes=available);sub.subset(font)
        # Preserve copyright/license records and avoid reserved names in derivatives.
        internal='AcNameBook-'+family+'-'+str(len(rules)+1)
        for record in font['name'].names:
            if record.nameID in (1,3,4,6,16):
                record.string=internal.encode(record.getEncoding(),errors='replace')
        font.flavor=None;output=io.BytesIO();font.save(output);font.close()
        encoded=base64.b64encode(output.getvalue()).decode();ranges=','.join('U+'+format(n,'X') for n in sorted(available))
        rules.append('@font-face{font-family:'+family+';src:url(data:font/ttf;base64,'+encoded+') format("truetype");font-weight:100 900;font-display:block;unicode-range:'+ranges+'}')
        missing-=available
    if missing:raise ValueError('Font missing characters: '+''.join(chr(n) for n in sorted(missing)))
    return ''.join(rules)

def impose(source, output, back_cover=False):
    from pathlib import Path
    from pypdf import PdfReader,PdfWriter,Transformation
    if isinstance(source,(str,Path)):reader=PdfReader(source)
    elif getattr(source,'name',None):reader=PdfReader(source.name)
    else:reader=PdfReader(io.BytesIO(source.tobytes()))
    count=len(reader.pages);total=((count+3)//4)*4;source_map=list(range(1,count+1));padding=[None]*(total-count)
    source_map=(source_map[:-1]+padding+source_map[-1:]) if back_cover else source_map+padding
    width=297*72/25.4;height=210*72/25.4;half=width/2;writer=PdfWriter();order=[]
    for sheet in range(total//4):
        for pair in ((total-2*sheet,1+2*sheet),(2+2*sheet,total-1-2*sheet)):
            page=writer.add_blank_page(width=width,height=height);order.append(list(pair))
            for side,slot in enumerate(pair):
                src=source_map[slot-1]
                if src is None:continue
                original=reader.pages[src-1];tx=side*half+(half-float(original.mediabox.width))/2;ty=(height-float(original.mediabox.height))/2
                page.merge_transformed_page(original,Transformation().translate(tx,ty))
    with open(output,'wb') as stream:writer.write(stream)
    return {'slots':total,'padding':[i+1 for i,x in enumerate(source_map) if x is None],'source_map':source_map,'sides':order,'placement':'unscaled A5 centered in each A4 half'}
