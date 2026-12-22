"""One invocation = one essay, regardless of how many page images are supplied."""
import argparse,json
from pathlib import Path
from essay import tentative,save
from proof import read,reconcile
from pages_ocr import scan
from highschool import assess
from grade import Qwen

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--title')
    p.add_argument('--topic')
    p.add_argument('--interface')
    p.add_argument('--ocr-only',action='store_true')
    p.add_argument('--resume',action='store_true')
    p.add_argument('--visual',action='store_true')
    p.add_argument('--starts',type=json.loads,help='0-based paragraph starts after layout')
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    file=a.files[0]
    image=all(f.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.bmp') for f in a.files)
    if image:
        doc=scan(a.files,a.starts)
    elif len(a.files)==1 and file.suffix.lower() in ('.json','.txt'):
        doc=read(file) if file.suffix.lower()=='.json' else dict(text=file.read_text())
    else:
        p.error('按阅读顺序提供一篇的图片，或一个 JSON/TXT')
    for k in ('title','topic'):
        if getattr(a,k) is not None:
            doc[k]=getattr(a,k)
    save(a.out/'source.json',doc)
    if a.ocr_only:
        return
    q=Qwen(a.interface)
    q.thinking=False
    if a.visual:
        if not image:
            p.error('--visual 需要图片')
        from visual import transcribe
        texts=[]
        for i,(path,regions) in enumerate(zip(a.files,doc['regions']),1):
            dst=a.out/f'page-{i}.txt'
            transcribe(path,regions,dst,q,'qwen3-vl-plus')
            texts.append(dst.read_text())
        visual='\n'.join(texts)
        doc=reconcile(doc,visual,tentative(doc,visual))
        save(a.out/'proof.json',doc)
    report=assess(doc,q,a.out,a.resume)
    from audit import audit
    audit(doc,report,q,a.out)
    from assessment_report import render
    (a.out/'report.md').write_text(render(report,doc))
    save(a.out/'tokens.json',q.usage)
    print(report['scores'],report['total'],'/60')

if __name__=='__main__':
    main()
