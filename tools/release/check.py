from pathlib import Path
import pymupdf as pdf
import re
from docx import Document
for p in Path('docs/academic').glob('*.pdf'):
    d=pdf.open(p)
    print(p.name,len(d),round(p.stat().st_size/1048576,1))
    bad=[]
    pictures=0
    for page in d:
        t=page.get_text()
        if re.search('Error!|No table of|No entries found|�|□',t,re.I) or len(t)<105:bad.append((page.number+1,t[:75]))
        for x,y,u,v,*rest in page.get_text('words'):
            if x<22 or u>page.rect.width-20 or v>page.rect.height-12:bad.append((page.number+1,rest[0][:25]))
        for im in page.get_image_info():
            pictures+=1
            x,y,u,v=im['bbox']
            if x<20 or u>page.rect.width-20 or v>page.rect.height-20 or im['width']<u:bad.append(('image',page.number+1))
        page.get_pixmap(matrix=pdf.Matrix(.35,.35))
        if page.number==2:print(t[:190])
    print('flags',len(bad),bad[:12],'images',pictures)
    print('raw commands',set(re.findall(r'\\[a-z]{2,}', ''.join(p.get_text() for p in d))) )
for p in Path('docs/academic').glob('Rail*.docx'):
    doc=Document(p)
    print(len(doc.paragraphs),len(doc.tables),len(doc.inline_shapes))
    assert not doc.settings.element.xpath('//w:documentProtection')
