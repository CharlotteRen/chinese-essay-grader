"""Image -> PP-OCR -> independent VL transcription -> proof -> argument grading."""
import argparse,json
from pathlib import Path
from argument import evaluate
from proof import reconcile,read
from grade import Qwen

def layout(lines,config):
    sequence=[]
    for x,y,r,b in config['regions']:
        def center(l,axis):
            return sum(pt[axis] for pt in l['box'])/4
        col=[l for l in lines if x<=center(l,0)<r and y<=center(l,1)<b]
        sequence.extend(sorted(col,key=lambda l:center(l,1)))
    if not sequence or len(set(map(id,sequence)))!=len(sequence):
        raise ValueError("正文区域为空或重复")
    starts=config.get('paragraph_starts',range(len(sequence)))
    if not starts or starts[0]!=0 or max(starts)>=len(sequence):
        raise ValueError('段落起点需从0开始并在行数以内')
    ps=[]
    for i,line in enumerate(sequence):
        if i in starts:
            ps.append('')
        ps[-1]+=line['text']
    return dict(text='\n'.join(ps),lines=sequence,title=config.get('title',''),topic=config.get('topic',''))

def tentative(raw,visual):
    # Only substitute when visual reading agrees with a competing OCR candidate.
    chars=[]
    alternate=[]
    for line in raw['lines']:
        cs=line['chars']
        other=line.get('alternate') or ''
        alternate.extend(other if len(other)==len(line['text']) else [None]*len(line['text']))
        chars.extend(cs if ''.join(c['char'] for c in cs)==line['text'] else [None]*len(line['text']))
    choices={}
    for e in reconcile(raw,visual,{})['changes']:
        if len(e['ocr'])==len(e['vl'])==1 and e['vl'].isalpha() and e['ocr'].isalpha():
            c=chars[e['start']]
            if alternate[e['start']]==e['vl'] or (c and c['p']<.85 and
                e['vl'] in [x[0] for x in c['top5'] if x[1]>=.1]):
                choices[str(e['start'])]='vl'
    return choices

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('image',type=Path)
    parser.add_argument('config',type=Path)
    parser.add_argument('--interface')
    parser.add_argument('--out',type=Path,required=True)

    a=parser.parse_args()
    from ocr import recognize
    from visual import transcribe
    a.out.mkdir(parents=True,exist_ok=True)
    cfg=read(a.config)
    raw=layout(recognize(a.image)['lines'],cfg)
    save(a.out/'ocr.json',raw)
    q=Qwen(a.interface)
    q.thinking=False
    vl=a.out/'visual.txt'
    transcribe(a.image,cfg['regions'],vl,q,'qwen3-vl-plus')
    text=vl.read_text()
    choices=tentative(raw,text)
    proof=reconcile(raw,text,choices)
    save(a.out/'proof.json',proof)
    q.checkpoint=a.out/'report.json'
    report=evaluate(proof,q)
    save(q.checkpoint,dict(**report,tokens=q.usage,model='qwen3.8-flash',thinking=False))
    print(report['total'], '/60',len(proof['uncertain']),'处存疑')
