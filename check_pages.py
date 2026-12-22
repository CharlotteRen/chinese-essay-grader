"""Compare the same handwritten sheet scanned whole and as separate column images."""
import json
from pathlib import Path
from PIL import Image
from pages_ocr import scan
from difflib import SequenceMatcher

if __name__=='__main__':
    folder=Path('runs/v2')
    folder.mkdir(exist_ok=True,parents=True)
    src=Path('runs/test1.jpg')
    crops=[]
    with Image.open(src) as img:
        for i,box in enumerate(json.loads(Path('examples/test1-layout.json').read_text())['regions']):
            out=folder/f'page{i+1}.png'
            img.crop(box).save(out)
            crops.append(out)
    for name,files in [('single',[src]),('three',crops)]:
        d=scan(files)
        (folder/f'{name}.json').write_text(json.dumps(d,ensure_ascii=False))
        print(name,len(d['lines']),len(d['locations']),len(d['text']),d['regions'],flush=True)
