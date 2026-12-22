"""本机同源服务。作文和报告由浏览器持久化。"""
import json
import os
import mimetypes
import shutil
from queue import Queue
from threading import Thread, Event
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from assessment_report import render
from audit import audit
from essay import tentative
from grade import Qwen
from highschool import DIR, RUBRIC, STAGES, assess
from pages_ocr import scan
from proof import reconcile

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
app = FastAPI()
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def local_only(request: Request, call_next):
    # 上传表单也必须来自工作台，避免其他网页触发付费请求。
    if request.method == "POST" and request.headers.get("x-workbench") != "1":
        return JSONResponse({"detail": "请从本地工作台发起请求"}, 403)
    return await call_next(request)


@app.get("/api/health")
def health():
    return {"ready": bool(os.getenv("DASHSCOPE_API_KEY"))}


@app.get("/api/prompts")
def prompts():
    return {k: (DIR / f"{k}.txt").read_text(encoding="utf8")
            for k in (*STAGES, "05_audit")}


@app.get("/api/rubric")
def rubric():
    return RUBRIC


def model():
    if not health()["ready"]:
        raise HTTPException(400, "请在 .env 中设置 DASHSCOPE_API_KEY 并重启服务")
    q = Qwen()
    q.thinking = False
    return q


@app.post("/api/ocr")
def recognize(files: list[UploadFile], visual: bool = False):
    # 临时文件使用服务端编号，保留上传页序，请求结束自动清理。
    with TemporaryDirectory() as folder:
        paths = []
        for i, file in enumerate(files):
            path = Path(folder) / f"{i}.img"
            with path.open("wb") as dst:
                shutil.copyfileobj(file.file, dst)
            paths.append(path)
        try:
            doc = scan(paths)
            if visual:
                from visual import transcribe
                q = model()
                texts = []
                for path, regions in zip(paths, doc["regions"]):
                    target = path.with_suffix(".txt")
                    transcribe(path, regions, target, q, "qwen3-vl-plus")
                    texts.append(target.read_text(encoding="utf8"))
                vl = "\n".join(texts)
                doc.update(reconcile(doc, vl, tentative(doc, vl)))
            return doc
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(422, f"识别失败（{type(exc).__name__}），请检查图片、模型或关闭视觉校对重试") from exc


class Review(BaseModel):
    text: str = Field(min_length=1)
    title: str = ""
    topic: str = ""
    uncertain: list[dict] = []
    model_config = {"extra": "forbid"}


def events(body, q):
    """在模型调用边界观察进度，评分、校验、重试和复核全部由原引擎执行。"""
    queue = Queue()
    stopped = Event()
    doc = body.model_dump()

    def work():
        previous = None

        def observe(label, system, data):
            nonlocal previous
            if stopped.is_set():
                raise RuntimeError("客户端已离开")
            stage = label.removesuffix("_retry")
            # 原引擎进入下一阶段才说明上一次响应通过校验。
            if previous and previous["stage"] != stage:
                queue.put(previous)
            queue.put(dict(stage=stage))
            result = q(label, system, data)
            previous = dict(stage=stage, result=result)
            return result

        try:
            with TemporaryDirectory() as folder:
                out = Path(folder)
                report = assess(doc, observe, out)
                audit(doc, report, observe, out)
                queue.put(dict(report=report, markdown=render(report, doc), tokens=q.usage))
        except (Exception, SystemExit) as exc:
            detail = str(exc) if isinstance(exc, SystemExit) else type(exc).__name__
            queue.put({"error": f"批改未完成（{detail}），请检查网络和模型服务"})
        finally:
            queue.put(None)
            q.client.close()

    Thread(target=work, daemon=True).start()
    try:
        while (event := queue.get()) is not None:
            yield event
    finally:
        stopped.set()


@app.post("/api/review")
def review(body: Review):
    q = model()
    return StreamingResponse(
        (json.dumps(event, ensure_ascii=False) + "\n" for event in events(body, q)),
        media_type="application/x-ndjson")


# Windows 注册表可能将 .js 关联到纯文本，浏览器会拒绝执行模块。
mimetypes.init()
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
app.mount("/", StaticFiles(directory=ROOT / "frontend/dist", html=True, check_dir=False))
