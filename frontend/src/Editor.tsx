import { useEffect, useState } from "react";
import { ImagePlus, ScanText, Feather, Save, FileText } from "lucide-react";
import { type Essay } from "./data";
import { scan } from "./api";

export function Editor({
  doc,
  change,
  save,
  grade,
  busy,
  run,
}: {
  doc: Essay;
  change: (doc: Essay) => void;
  save: () => void;
  grade: () => void;
  busy: boolean;
  run: (label: string, fn: () => Promise<void>) => void;
}) {
  const [visual, setVisual] = useState(false);
  const [page, setPage] = useState(0);
  const [url, setUrl] = useState("");
  useEffect(() => {
    const src = doc.pages[page] ? URL.createObjectURL(doc.pages[page]) : "";
    setUrl(src);
    return () => URL.revokeObjectURL(src);
  }, [doc.pages, page]);
  function upload(files: File[]) {
    if (!files.length) return;
    run("正在读取", async () => {
      if (files.length === 1 && files[0].name.toLowerCase().endsWith(".txt")) {
        if (!doc.text || confirm("用文本文件替换当前正文？"))
          change({
            ...doc,
            text: await files[0].text(),
            pages: [],
            ocr: undefined,
          });
        return;
      }
      if (files.some((f) => !/[.](jpe?g|png|webp|bmp)$/i.test(f.name)))
        throw Error("请选择图片或单个 TXT 文件");
      setPage(0);
      change({ ...doc, pages: files, ocr: undefined });
    });
  }
  function recognize() {
    if (doc.text && !confirm("识别结果将替换正文，继续吗？")) return;
    run("正在识别图片", async () => {
      const ocr = await scan(doc.pages, visual);
      if (!ocr.text) throw Error("未识别到正文，请检查图片");
      change({ ...doc, ocr, text: ocr.text, title: doc.title || ocr.title });
    });
  }
  return (
    <fieldset disabled={busy}>
      <div className="row">
        <h1>作文批改</h1>
        <button onClick={save}>
          <Save />
          保存草稿
        </button>
      </div>
      <section>
        <div className="fields">
          <label>
            作文标题
            <input
              placeholder="输入标题（选填）"
              value={doc.title}
              onChange={(e) => change({ ...doc, title: e.target.value })}
            />
          </label>
          <label>
            命题与写作要求
            <input
              placeholder="输入命题材料或写作要求（选填）"
              value={doc.topic}
              onChange={(e) => change({ ...doc, topic: e.target.value })}
            />
          </label>
        </div>
        <label
          className="drop"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (!busy) upload(Array.from(e.dataTransfer.files));
          }}
        >
          <ImagePlus size={28} />
          <span>
            <b>{doc.pages.length ? "重新选择图片" : "点击上传"}</b>{" "}
            或拖入作文文件
            <small>
              JPG、PNG、WEBP、BMP 或单篇 TXT · 多页图片请按阅读顺序选择
            </small>
          </span>
          <input
            className="hidden"
            type="file"
            multiple
            accept=".jpg,.jpeg,.png,.webp,.bmp,.txt"
            onChange={(e) => {
              upload(Array.from(e.target.files || []));
              e.target.value = "";
            }}
          />
        </label>
        {doc.pages.length > 0 && (
          <div className="tools">
            <select
              aria-label="图片页码"
              value={page}
              onChange={(e) => setPage(+e.target.value)}
            >
              {doc.pages.map((p, i) => (
                <option key={i} value={i}>
                  第 {i + 1} 页 · {(p as File).name}
                </option>
              ))}
            </select>
            <label>
              <input
                type="checkbox"
                checked={visual}
                onChange={(e) => setVisual(e.target.checked)}
              />{" "}
              视觉校对（发送图片至千问）
            </label>
            <button onClick={recognize}>
              <ScanText />
              识别正文
            </button>
          </div>
        )}
        {doc.ocr?.uncertain?.map((x, i) => (
          <p key={i}>
            请核对第 {x.p} 段「{x.fragment}」
          </p>
        ))}
        <div className="row">
          <strong>
            <FileText />
            作文正文
          </strong>
          <small>{doc.text.replace(/\s/g, "").length} 字</small>
        </div>
        <div className={url ? "split" : ""}>
          {url && (
            <div className="preview">
              <img src={url} alt="作文原图" />
            </div>
          )}
          <textarea
            className="paper"
            placeholder="在这里粘贴或输入作文，每个自然段单独一行……"
            value={doc.text}
            onChange={(e) => change({ ...doc, text: e.target.value })}
          />
        </div>
        <div className="row foot">
          <small>批改时将正文与命题发送至千问，记录保存在当前浏览器。</small>
          <button
            className="primary"
            disabled={!doc.text.trim()}
            onClick={grade}
          >
            <Feather />
            开始批改
          </button>
        </div>
      </section>
    </fieldset>
  );
}
