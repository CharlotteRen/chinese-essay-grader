"""Evaluate held-out essays with no fitting and no remote requests."""
import json
import math
from collections import Counter
from statistics import mean
from pipeline import rows, require, run, ROOT


def dataset(split):
    records = rows("full/"+split+".csv")
    require(len(records)=={"train":751,"dev":100,"test":100}[split],"数据不完整")
    for r in records:
        title = r["作文题目"]
        body = r["作文内容"].strip().splitlines()
        if body[0].strip() == title.strip("《》"):
            body = body[1:]
        text = "\n".join(body).strip()
        score = float(r["总分_1"])+float(r["总分_2"])
        require(text and score.is_integer() and 0<=score<=10,"样本异常")
        yield {"id":r["编号"],"title":title,"text":text,"overall":int(score)}


def metrics(y,p):
    require(len(y)==len(p)>0,"评分数目错误")
    n = len(y)
    observed = sum((a-b)**2 for a,b in zip(y,p))/n
    expected = sum((a-b)**2*i*j for a,i in Counter(y).items()
                   for b,j in Counter(p).items())/(n*n)
    return dict(n=n,qwk=round(1-observed/expected,4) if expected else None,
                mae=round(mean(abs(a-b) for a,b in zip(y,p)),4),
                exact=mean(a==b for a,b in zip(y,p)))


def features(doc):
    s = "".join(doc["text"].split())
    grams = set(zip(s,s[1:]))
    return grams,len(s)


class Index:
    def __init__(self,train):
        self.items = [(r,*features(r)) for r in train]

    def nearest(self,doc,k):
        grams,n = features(doc)
        def similarity(item):
            _,g,m = item
            cosine = len(g & grams)/math.sqrt(max(1,len(g)*len(grams)))
            return cosine + .15*min(n,m)/max(n,m)
        matches = (item for item in self.items if item[0]["id"] != doc.get("id")
                   and "".join(item[0]["text"].split()) != "".join(doc["text"].split()))
        return [{key:r[key] for key in ("title","text","overall")}
                for r,_,_ in sorted(matches,key=similarity,reverse=True)[:k]]


def evaluate_model(call,split="dev",direct=False,k=0):
    """Opt-in only. Only selected train examples carry labels."""
    index = Index(dataset("train")) if k else None
    y,p,held = [],[],[]
    for doc in dataset(split):
        result = run(doc,call,direct=direct,examples=index.nearest(doc,k) if k else [])
        if result["overall"] is None:
            held.append(doc["id"])
        else:
            y.append(doc["overall"])
            p.append(result["overall"])
    return {"held":held,"metrics":metrics(y,p) if y else None}


def benchmark():
    train = list(dataset("train"))
    index = Index(train)
    constant = round(mean(r["overall"] for r in train))
    output = {"train_n":len(train),"fixed_score":constant}
    seen = {r["id"] for r in train}
    for split in ("dev","test"):
        docs = list(dataset(split))
        require(seen.isdisjoint(r["id"] for r in docs),"编号交叉")
        seen.update(r["id"] for r in docs)
        y = [r["overall"] for r in docs]
        p = [round(mean(m["overall"] for m in index.nearest(d,5))) for d in docs]
        output[split] = {"fixed":metrics(y,[constant]*len(y)),"nearest5":metrics(y,p)}
    return output


if __name__ == "__main__":
    out = json.dumps(benchmark(),indent=2)
    print(out)
    (ROOT/"baseline.json").write_text(out+"\n")
