import {
  useLayoutEffect,
  type RefObject,
  type ReactNode,
  useState,
} from "react";
import { ScanText, Feather, Save, FileText, Plus } from "lucide-react";
import { type Essay } from "./data";
import { Gallery } from "./Gallery";
import { scan } from "./api";

export function Editor({
  doc,
  body,
  children,
  onNew,
  change,
  save,
  grade,
  busy,
  run,
}: {
  doc: Essay;
  body: RefObject<HTMLDivElement | null>;
  children: ReactNode;
  onNew: () => void;
  change: (doc: Essay) => void;
  save: () => void;
  grade: () => void;
  busy: boolean;
  run: (label: string, fn: () => Promise<void>) => void;
}) {
  // 只在载入外部文本时重写内容，避免打断输入法或重置光标。
  useLayoutEffect(() => {
    const node = body.current;
    if (node && node.innerText !== doc.text) node.textContent = doc.text;
  }, [doc.text, body]);
  const [visual, setVisual] = useState(false);
  // 图片变化时保留已编辑的正文，清除与旧页序绑定的识别标注。
  function changePages(pages: Blob[]) {
    change({ ...doc, pages, ocr: undefined });
  }
  function upload(files: File[]) {
    if (!files.length) return;
    run("正在读取", async () => {
      if (files.length === 1 && files[0].name.toLowerCase().endsWith(".txt")) {
        if (!doc.text || confirm("用文本文件替换当前正文？"))
          change({
            ...doc,
            title: "",
            text: await files[0].text(),
            pages: [],
            ocr: undefined,
          });
        return;
      }
      if (files.some((f) => !/[.](jpe?g|png|webp|bmp)$/i.test(f.name)))
        throw Error("请选择图片或单个 TXT 文件");
      changePages([...doc.pages, ...files]);
    });
  }
  function recognize() {
    if (doc.text && !confirm("识别结果将替换正文，继续吗？")) return;
    run("正在识别图片", async () => {
      const ocr = await scan(doc.pages, visual);
      if (!ocr.text) throw Error("未识别到正文，请检查图片");
      change({ ...doc, ocr, text: ocr.text, title: ocr.title || "" });
    });
  }
  return (
    <fieldset disabled={busy}>
      <div className="row editor-heading">
        <h1>作文批改</h1>
        {(doc.text || doc.title || doc.pages.length > 0) && (
          <button onClick={onNew}>
            <Plus />
            新作文
          </button>
        )}
        <button onClick={save}>
          <Save />
          保存草稿
        </button>
      </div>
      <section>
        <div className="fields">
          <label>
            命题与写作要求
            <textarea
              rows={2}
              placeholder="输入命题材料或写作要求（选填）"
              value={doc.topic}
              onChange={(e) => change({ ...doc, topic: e.target.value })}
            />
          </label>
        </div>
        <div className="split entry-grid">
          <Gallery
            pages={doc.pages}
            change={changePages}
            upload={upload}
            busy={busy}
          />
          {/* 窄屏下识别操作独占一行，未上传时保留其高度。 */}
          <div
            className="scan-actions"
            style={{ visibility: doc.pages.length ? "visible" : "hidden" }}
          >
            <label className="visual-check">
              <input
                type="checkbox"
                checked={visual}
                onChange={(e) => setVisual(e.target.checked)}
              />
              视觉校对
            </label>
            <button onClick={recognize}>
              <ScanText />
              识别正文
            </button>
          </div>
          <div className="transcript">
            <div className="row">
              <strong>
                <FileText />
                作文正文
              </strong>
              <small>{doc.text.replace(/\s/g, "").length} 字</small>
            </div>
            {/* 标题和正文共用纸面，分开编辑，避免标题被重复送入正文评分。 */}
            <div className="paper">
              {(doc.title || doc.ocr?.title) && (
                <input
                  aria-label="作文标题"
                  value={doc.title}
                  onChange={(e) => change({ ...doc, title: e.target.value })}
                />
              )}
              <div
                ref={body}
                role="textbox"
                aria-multiline="true"
                aria-label="作文正文"
                className="essay-body"
                contentEditable={busy ? false : "plaintext-only"}
                data-placeholder="在这里粘贴或输入作文，每个自然段单独一行……"
                onInput={(e) =>
                  change({ ...doc, text: e.currentTarget.innerText })
                }
              />
            </div>
          </div>
          <button
            className="primary"
            disabled={!doc.text.trim()}
            onClick={grade}
          >
            <Feather />
            开始批改
          </button>
          {children}
        </div>
        {doc.pages.length > 0 && doc.text && !doc.ocr && (
          <small>当前正文已保留，如需同步图片请重新识别。</small>
        )}
        {doc.ocr?.uncertain?.map((x, i) => (
          <p key={i}>
            请核对第 {x.p} 段「{x.fragment}」
          </p>
        ))}
      </section>
    </fieldset>
  );
}
