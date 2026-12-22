import argparse
import getpass
import json
import os
from pathlib import Path
from pipeline import run


class Qwen:
    def __init__(self,interface=None):
        from openai import OpenAI
        http = None
        if interface:
            from direct_net import direct_client
            http = direct_client(interface)
        self.client = OpenAI(api_key=os.getenv("DASHSCOPE_API_KEY") or getpass.getpass("API key: "),
                             base_url="https://cn-beijing.maas.qianwenaiapi.com/compatible-mode/v1",
                             http_client=http,timeout=120,max_retries=0)
        self.usage = {}
        self.thinking = True
        self.checkpoint = None

    def __call__(self,stage,system,data):
        from openai import APIError
        print(stage,flush=True)
        try:
            response = self.client.responses.create(
                model="qwen3.8-flash",instructions=system,
                **({"max_output_tokens":6000} if stage.startswith("04_marks") else {}),
                input=json.dumps(data, ensure_ascii=False),
                extra_body={"enable_thinking":self.thinking})
        except APIError as error:
            raise SystemExit(f"{type(error).__name__} HTTP {getattr(error,'status_code',None)} {error.code}") from None
        self.usage[stage] = response.usage.total_tokens if response.usage else None
        text = response.output_text.strip()
        if text.startswith("```"):
            text = "\n".join(text.splitlines()[1:-1])
        result = json.loads(text)
        if self.checkpoint:
            self.checkpoint.with_suffix("."+stage+".json").write_text(
                json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input",type=Path)
    parser.add_argument("--interface")
    parser.add_argument("--no-thinking",action="store_true")
    parser.add_argument("--direct",action="store_true")
    parser.add_argument("--ocr-only",action="store_true")
    parser.add_argument("--meta",type=Path)
    parser.add_argument("-o",type=Path,default=Path("runs/grade.json"))
    args = parser.parse_args()
    path = args.input
    args.o.parent.mkdir(exist_ok=True,parents=True)
    if path.suffix.lower()==".json":
        doc = json.loads(path.read_text(encoding="utf8"))
    elif path.suffix.lower()==".txt":
        doc = {"text":path.read_text(encoding="utf8")}
    else:
        from ocr import recognize
        doc = recognize(path)
    if args.meta:
        meta = json.loads(args.meta.read_text(encoding="utf8"))
        doc.update({k:meta[k] for k in ("grade","title","requirements") if k in meta})
    if args.ocr_only:
        report = doc
    else:
        model = Qwen(args.interface)
        model.checkpoint = args.o
        model.thinking = not args.no_thinking
        report = run(doc,model,direct=args.direct)
        report.update(thinking=model.thinking,tokens=model.usage,model="qwen3.8-flash")
        report["model_score"] = report["draft"]["overall"]
        if "lines" in doc:
            report["ocr"] = doc["lines"]
            report["ocr_flags"] = [i for i,l in enumerate(doc["lines"]) if l.get("review")]
        print(report["status"],"model_score",report["model_score"],"overall",report["overall"])
    args.o.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    print(args.o)


if __name__ == "__main__":
    main()
