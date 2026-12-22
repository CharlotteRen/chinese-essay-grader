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
        candidates = np.argpartition(-row[1:],4)[:5]+1
        top = candidates[np.argsort(-row[candidates])]
        pos = row[row>0]
        chars.append(dict(char=alphabet[k],step=t,p=float(row[k]),
                          margin=float(row[k]-np.partition(row,-2)[-2]),
                          entropy=float(-np.dot(pos,np.log(pos))),
                          top5=[[alphabet[j],float(row[j])] for j in top]))
    return chars


def reread(rec,crop):
    """Improve local contrast on a second view, preserving original OCR."""
    import cv2
    gray=cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY)
    lo,hi=np.percentile(gray,[2,96])
    if hi-lo<10:
        return ''
    norm=np.clip((gray.astype(np.float32)-lo)*(255/(hi-lo)),0,255).astype(np.uint8)
    norm=cv2.copyMakeBorder(norm,2,2,3,3,cv2.BORDER_CONSTANT,value=255)
    rgb=cv2.cvtColor(norm,cv2.COLOR_GRAY2BGR)
    _,h,w=rec.rec_image_shape
    batch=rec.resize_norm_img(rgb,max(w/h,rgb.shape[1]/rgb.shape[0]))[None].astype(np.float32)
    pred=rec.session(batch)[0].argmax(axis=-1)
    return ''.join(rec.postprocess_op.character[k] for i,k in enumerate(pred)
                   if k and (not i or k!=pred[i-1]))


def recognize(path, engine=None, second_view=False):
    engine = engine or RapidOCR(params={"Global.text_score":0.0})
    result = engine(path if isinstance(path,np.ndarray) else str(path),use_cls=False)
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
        alt=reread(rec,crop) if second_view and risk else None
        lines.append(dict(alternate=alt,text=txt,box=box.tolist(),score=float(score),
                          crop_text=second,chars=chars,review=bool(risk)))
    return {"text":"\n".join(result.txts),"lines":lines}
