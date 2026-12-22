"""Ordered page images, automatic column grouping and paragraph continuity."""
import re
from statistics import median
from pathlib import Path

def bounds(line):
    xs,ys=zip(*line['box'])
    return min(xs),min(ys),max(xs),max(ys)

def page_layout(lines,width,height,page=1):
    body,excluded,titles=[],[],[]
    for index,item in enumerate(lines):
        line=dict(item,page=page,index=index)
        x,y,r,b=bounds(line)
        s=line['text'].strip()
        title=re.match(r'^题目[：:]\s*(.+)',s)
        if title and y<height*.32:
            titles.append(title[1])
        if (not s or title or re.match(r'^\d+[.、．]作文$',s)
            or ('请在各题' in s and ('答题' in s or '无效' in s))
            or (y>height*.74 and re.fullmatch(r'[-—]?\d{1,4}[-—]?',s))):
            excluded.append(line)
        else:
            body.append(line)
    if not body:
        raise ValueError(f'第{page}页未找到正文')
    # Long lines vote for column starts. Short indented lines join their nearest column.
    typical=median(bounds(l)[2]-bounds(l)[0] for l in body)
    groups=[]
    for x in sorted(bounds(l)[0] for l in body if bounds(l)[2]-bounds(l)[0]>=.70*typical):
        if not groups or x-median(groups[-1])>.58*typical:
            groups.append([])
        groups[-1].append(x)
    anchors=[median(g) for g in groups]
    columns=[[] for _ in anchors]
    for line in body:
        x=bounds(line)[0]
        col=min(range(len(anchors)),key=lambda k:abs(x-anchors[k]))
        columns[col].append(line)
    ordered,regions=[],[]
    for number,col in enumerate(columns,1):
        col.sort(key=lambda l:sum(bounds(l)[1::2]))
        boxes=list(map(bounds,col))
        pad=round(median(b-y for _,y,_,b in boxes)*.3)
        regions.append([max(0,min(x for x,_,_,_ in boxes)-pad),max(0,min(y for _,y,_,_ in boxes)-pad),
                        min(width,max(r for _,_,r,_ in boxes)+pad),min(height,max(b for _,_,_,b in boxes)+pad)])
        for i,line in enumerate(col):
            x,y,r,b=boxes[i]
            local=boxes[max(0,i-4):i+5]
            margin=sorted(t[0] for t in local)[max(0,len(local)//4-1)]
            unit=median((t[2]-t[0])/max(len(l['text']),1) for l,t in zip(col,boxes))
            line.update(column=number,indent=round((x-margin)/unit,2))
            line['new_paragraph']=line['indent']>=1.35
            ordered.append(line)
    return dict(lines=ordered,regions=regions,excluded=excluded,titles=titles)

def merge(pages,starts=None):
    lines=[l for page in pages for l in page['lines']]
    if not lines:
        raise ValueError('没有正文')
    if starts is not None and (not starts or starts[0]!=0 or sorted(set(starts))!=starts or starts[-1]>=len(lines)):
        raise ValueError('段首索引需从0开始递增')
    ps=[]; refs=[]
    for i,l in enumerate(lines):
        if (i in starts if starts is not None else i==0 or l['new_paragraph']):
            ps.append('')
            refs.append([])
        refs[-1].append(dict(page=l['page'],column=l['column'],line=l['index'],offset=len(ps[-1]),box=l['box']))
        ps[-1]+=l['text']
    return dict(text='\n'.join(ps),title=next((t for p in pages for t in p['titles']),''),
                lines=lines,locations=refs,regions=[p['regions'] for p in pages],
                excluded=[l for p in pages for l in p['excluded']])

def scan(paths,starts=None):
    from PIL import Image,ImageOps
    from ocr import recognize
    import numpy as np
    from rapidocr import RapidOCR
    engine=RapidOCR(params={'Global.text_score':0.0})
    pages=[]
    for i,path in enumerate(paths,1):
        with Image.open(path) as src:
            im=ImageOps.exif_transpose(src).convert('RGB')
        result=recognize(np.asarray(im)[:,:,::-1].copy(),engine=engine,second_view=True)
        pages.append(page_layout(result['lines'],*im.size,page=i))
    return merge(pages,starts)
