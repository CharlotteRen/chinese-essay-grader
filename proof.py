"""Align independent visual reading to the OCR text without changing paragraph boundaries."""
import argparse,json
from difflib import SequenceMatcher
from pathlib import Path

def reconcile(raw,vl,decisions):
    src=raw['text'].splitlines()
    a=''.join(src)
    b=''.join(t.strip().replace(' ','') for t in vl.splitlines() if t.strip().strip('□'))
    matcher=SequenceMatcher(None,a,b,autojunk=False)
    if matcher.ratio()<.7:
        raise ValueError('两份文字顺序或内容相差过大，先检查版面')
    edits=[]
    result=[]
    for op,i,j,k,l in matcher.get_opcodes():
        if op=='equal':
            continue
        key=str(i)
        choice=decisions.get(key)
        val=a[i:j] if choice is None or choice=='ocr' else b[k:l] if choice=='vl' else choice
        edits.append(dict(start=i,end=j,ocr=a[i:j],vl=b[k:l],context=a[max(0,i-5):j+5],choice=choice,value=val))
    for e in edits:
        if isinstance(e['value'],list):
            e['value']='\n'.join(e['value'])
    carry=result_next=None
    offset=0
    for p,t in enumerate(src):
        end=offset+len(t)
        for e in reversed(edits):
            if offset<=e['start']<end or (e['start']==end==len(a)):
                if e['end']>end:
                    if e['choice'] is not None:
                        left,right=e['value'].split('\n')
                        t=t[:e['start']-offset]+left
                        result_next=(e['end']-end,right)
                    e['p']=p+1
                    continue
                t=t[:e['start']-offset]+e['value']+t[e['end']-offset:]
                e['p']=p+1
        if carry:
            t=carry[1]+t[carry[0]:]
        carry=result_next
        result_next=None
        result.append(t)
        offset=end
    return dict(title=raw.get('title',''),topic=raw.get('topic',''),text='\n'.join(result),changes=edits,
                uncertain=[dict(p=e['p'],fragment=e['context']) for e in edits if e['choice'] is None])

def read(path):
    return json.loads(Path(path).read_text())

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('raw')
    parser.add_argument('vl')
    parser.add_argument('--decisions')
    parser.add_argument('-o',required=True)
    args=parser.parse_args()
    doc=reconcile(read(args.raw),Path(args.vl).read_text(),read(args.decisions) if args.decisions else {})
    Path(args.o).write_text(json.dumps(doc,ensure_ascii=False,indent=2))
    for e in doc['changes']:
        print(e['start'],e['context'],e['ocr'],'→',e['vl'])
