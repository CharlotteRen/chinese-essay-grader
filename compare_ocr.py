"""Diagnostic only. The previous proofread draft is not independent ground truth."""
from pathlib import Path
from essay import read,tentative,reconcile,save

def distance(a,b):
    prev=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        row=[i]
        for j,y in enumerate(b,1):
            row.append(min(prev[j]+1,row[-1]+1,prev[j-1]+(x!=y)))
        prev=row
    return prev[-1]

if __name__=='__main__':
    out=Path('runs/v2')
    reference=read('runs/test1-proof.json')['text'].replace('\n','')
    vl=Path('runs/test1-vl.txt').read_text()
    results={}
    for name in ['single','three']:
        raw=read(out/(name+'.json'))
        choices=tentative(raw,vl)
        proof=reconcile(raw,vl,choices)
        save(out/(name+'-auto.json'),proof)
        results[name]=dict(lines=len(raw['lines']),paragraphs=len(raw['locations']),
            edits=len(choices),pending=len(proof['uncertain']),reference_length=len(reference),
            raw_distance=distance(raw['text'].replace('\n',''),reference),
            proof_distance=distance(proof['text'].replace('\n',''),reference))
    print(results)
    save(out/'ocr-comparison.json',results)
