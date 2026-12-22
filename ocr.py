"""PP-OCRv6 Small on upright Chinese pages. No remote requests."""
import numpy as np
from rapidocr import RapidOCR


def decode(probs, alphabet):
    chars = []
    previous = None
    for t,row in enumerate(probs):
        k = int(row.argmax())
        emit = k != previous and k != 0
        previous = k
        if not emit:
            continue
        top = np.argsort(-row[1:])[:5]+1
        pos = row[row>0]
        chars.append(dict(char=alphabet[k],step=t,p=float(row[k]),
                          margin=float(row[k]-np.partition(row,-2)[-2]),
                          entropy=float(-np.dot(pos,np.log(pos))),
                          top5=[[alphabet[j],float(row[j])] for j in top]))
    return chars


def recognize(path):
    engine = RapidOCR(params={"Global.text_score":0.0})
    result = engine(str(path),use_cls=False)
    if not result.txts:
        raise ValueError("没有检测到文字")
    rec = engine.text_rec
    crops = engine.crop_text_regions(result.img,result.boxes)
    lines = []
    for box,crop,txt,score in zip(result.boxes,crops,result.txts,result.scores):
        _,h,w = rec.rec_image_shape
        ratio = max(w/h,crop.shape[1]/crop.shape[0])
        batch = rec.resize_norm_img(crop,ratio)[None].astype(np.float32)
        probs = rec.session(batch)[0]
        chars = decode(probs,rec.postprocess_op.character)
        second = "".join(c["char"] for c in chars)
        risk = score < .90 or second != txt or any(
            c["p"] < .85 or c["margin"] < .20 or c["entropy"] > 1 for c in chars)
        lines.append(dict(text=txt,box=box.tolist(),score=float(score),
                          crop_text=second,chars=chars,review=bool(risk)))
    return {"text":"\n".join(result.txts),"lines":lines}
