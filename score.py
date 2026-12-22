"""Local reference score, separate from the LLM workflow."""
import argparse
import json
from statistics import mean
from pathlib import Path
from evaluate import Index, dataset

def estimate(doc):
    if len("".join(doc["text"].split())) < 2:
        raise ValueError("需要作文正文")
    refs = Index(dataset("train")).nearest(doc,5)
    scores = [r["overall"] for r in refs]
    return {"method":"nearest5","reference":round(mean(scores)),"neighbor_scores":scores}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    path = parser.parse_args().input
    text = path.read_text(encoding="utf8")
    result = estimate(json.loads(text) if path.suffix == ".json" else {"text":text})
    print("检索参考分 %d/10，邻近样本分数 %s。仅供实验，未分析内容质量。" %
          (result["reference"], result["neighbor_scores"]))
