import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import { useLiveQuery } from "dexie-react-hooks";
import {
  ClipboardCheck,
  Feather,
  History,
  LoaderCircle,
  NotebookPen,
  Settings,
  Plus,
  Trash2,
} from "lucide-react";
import {
  backup,
  restore,
  essays,
  stages,
  fresh,
  type Essay,
  type Review,
} from "./data";
import { request, review } from "./api";
import { ReviewProgress } from "./ReviewProgress";
import { Editor } from "./Editor";
import { clearQuote, highlightQuote } from "./quote";
import { StageDetails, Report, ReportActions, type Rubric } from "./Report";
import "./style.css";

const defaults = { model: "qwen3.8-flash", prompts: {} };
function App() {
  const rows = useLiveQuery(
    () => essays.orderBy("updated").reverse().toArray(),
    [],
    [],
  );
  const [doc, setDoc] = useState(fresh);
  const [screen, go] = useState("工作台");
  const [dirty, edit] = useState(false);
  const [busy, setBusy] = useState("");
  const [message, say] = useState("");
  const [query, search] = useState("");
  const [index, select] = useState(0);
  const [ready, key] = useState(false);
  const [base, builtin] = useState<Record<string, string>>({});
  const [rubric, scale] = useState<Rubric>({});
  async function run(label: string, fn: () => Promise<void>) {
    setBusy(label);
    say("");
    try {
      await fn();
    } catch (error) {
      say(String(error));
    } finally {
      setBusy("");
    }
  }
  useEffect(() => {
    run("正在连接", async () => {
      const [health, prompts, groups] = await Promise.all(
        ["health", "prompts", "rubric"].map(async (p) =>
          (await request(p)).json(),
        ),
      );
      key(health.ready);
      builtin(prompts);
      scale(groups);
    });
  }, []);
  useEffect(() => {
    function warn(e: BeforeUnloadEvent) {
      e.preventDefault();
      e.returnValue = true;
    }
    if (dirty || busy) window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty, busy]);
  function open(d: Essay) {
    if (dirty && !confirm("放弃尚未保存的修改？")) return;
    setDoc(d);
    edit(false);
    select(0);
    go("工作台");
    say("");
  }
  async function persist(d: Essay) {
    const saved = { ...d, updated: Date.now() };
    await essays.put(saved);
    setDoc(saved);
    edit(false);
  }
  function save() {
    run("保存中", async () => {
      await persist(doc);
      say("已保存到当前浏览器");
    });
  }
  function grade() {
    run("01_paragraphs", async () => {
      await persist(doc);
      if (!ready)
        throw Error("请在项目 .env 中设置 DASHSCOPE_API_KEY 并重启工作台");

      const { text, title, topic } = doc;
      let record: Review = {
        text,
        title,
        topic,
        ...defaults,
        prompts: base,
        time: Date.now(),
        steps: {},
      };
      select(0);
      // 每个阶段都替换本轮快照，旧版本保留原文与评分。
      async function checkpoint(patch: Partial<Review>) {
        record = { ...record, ...patch };
        await persist({ ...doc, reviews: [record, ...doc.reviews] });
      }
      try {
        await review(doc, async (event) => {
          if (event.stage) setBusy(event.stage);
          if (event.stage && event.result)
            await checkpoint({
              steps: { ...record.steps, [event.stage]: event.result },
            });
          if (event.report) {
            await checkpoint({
              ...event,
              steps: { ...record.steps, "05_audit": event.report.audit },
            });
            say("批改完成");
          }
        });
      } catch (error) {
        await checkpoint({ error: String(error) });
        throw error;
      }
    });
  }
  const history = screen === "批改记录";
  // 批改期间隐藏旧报告和本轮尚未完成的快照。
  const grading = Object.hasOwn(stages, busy);
  const current = grading ? undefined : doc.reviews[index];
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => clearQuote, [doc.id, doc.text, current?.time, screen]);
  function locate(paragraph: number, quote: string) {
    if (body.current && !highlightQuote(body.current, paragraph, quote)) {
      say("当前正文中无法定位这条引文，请核对评阅版本。");
    } else say("");
  }
  return (
    <>
      <header>
        <nav>
          <strong>
            <Feather />
            阅笺
          </strong>
          {["工作台", "批改记录", "设置"].map((item, i) => (
            <button
              key={item}
              className={screen === item ? "active" : ""}
              disabled={!!busy}
              onClick={() => {
                go(item);
                say("");
              }}
            >
              {[<NotebookPen />, <History />, <Settings />][i]}
              {item}
            </button>
          ))}
          <small>{ready ? "● 模型密钥已配置" : "○ 未配置模型密钥"}</small>
        </nav>
      </header>
      <main>
        {!grading && (busy || message) && (
          <div role="status">
            {busy && (
              <LoaderCircle
                className="status-loader"
                size={17}
                aria-hidden="true"
              />
            )}
            {busy || message}
          </div>
        )}
        {screen === "工作台" && (
          <>
            <Editor
              key={doc.id}
              onNew={() => open(fresh())}
              {...{ doc, save, grade, run }}
              busy={!!busy}
              change={(d) => {
                setDoc(d);
                edit(true);
              }}
              body={body}
            >
              <div className="results">
                <div className="row">
                  <strong>
                    <ClipboardCheck aria-hidden="true" />
                    评阅结果
                  </strong>
                  {current && (
                    <select
                      aria-label="评阅版本"
                      value={index}
                      onChange={(e) => select(+e.target.value)}
                    >
                      {doc.reviews.map((r, i) => (
                        <option key={i} value={i}>
                          {new Date(r.time).toLocaleString()} ·{" "}
                          {r.report ? r.report.total + " 分" : "未完成"}
                        </option>
                      ))}
                    </select>
                  )}
                </div>
                {grading ? (
                  <div className="result-content">
                    <ReviewProgress stage={busy} />
                  </div>
                ) : current ? (
                  <Report
                    locate={locate}
                    key={current.time}
                    review={current}
                    rubric={rubric}
                    update={(r) =>
                      run("保存中", async () => {
                        await persist({
                          ...doc,
                          reviews: doc.reviews.map((x) =>
                            x === current ? r : x,
                          ),
                        });
                        say("已保存复评");
                      })
                    }
                  />
                ) : (
                  <div className="result-content">
                    <small className="empty-result">
                      开始批改后，这里将显示评分和评阅意见。
                    </small>
                  </div>
                )}
                {!current && <ReportActions />}
              </div>
            </Editor>
            {current && <StageDetails review={current} />}
          </>
        )}
        {history && (
          <fieldset disabled={!!busy}>
            <div className="row">
              <h1>批改记录</h1>
              <button onClick={() => open(fresh())}>
                <Plus />
                新作文
              </button>
            </div>
            <input
              placeholder="搜索标题、命题或正文"
              value={query}
              onChange={(e) => search(e.target.value)}
            />
            <section className="list">
              {rows
                .filter((d) => (d.title + d.topic + d.text).includes(query))
                .map((d) => (
                  <div className="row" key={d.id}>
                    <button className="entry" onClick={() => open(d)}>
                      {d.title || d.text.slice(0, 24) || "未命名作文"}
                      <small>{new Date(d.updated).toLocaleString()}</small>
                    </button>
                    <span>
                      {d.reviews[0]?.report
                        ? (d.reviews[0].score ?? d.reviews[0].report.total) +
                          " / 60"
                        : d.reviews.length
                          ? "未完成"
                          : "草稿"}
                    </span>
                    <button
                      aria-label="删除作文"
                      onClick={() => {
                        if (confirm("删除该作文及全部评阅记录？"))
                          run("删除中", async () => {
                            await essays.delete(d.id);
                            if (doc.id === d.id) {
                              setDoc(fresh());
                              edit(false);
                            }
                          });
                      }}
                    >
                      <Trash2 />
                    </button>
                  </div>
                ))}
            </section>
          </fieldset>
        )}
        {screen === "设置" && (
          <fieldset disabled={!!busy}>
            <h1>设置</h1>
            <section>
              <h2>评阅模型</h2>
              <p>
                密钥从项目 .env 的 DASHSCOPE_API_KEY
                读取。更改密钥后请重启服务。
              </p>
              <p>qwen3.8-flash · 沿用原版评阅流程</p>
              <h2>阶段提示词</h2>
              {Object.entries(base).map(([k, v]) => (
                <details key={k}>
                  <summary>{stages[k]}</summary>
                  <pre>{v}</pre>
                </details>
              ))}
              <details>
                <summary>评分量表 · 60 分</summary>
                <pre>{JSON.stringify(rubric, null, 2)}</pre>
              </details>
            </section>
            <section>
              <h2>本地数据</h2>
              <p>
                清除站点数据会删除记录。备份包含原图、作文、报告，请妥善保管。
              </p>
              <div className="tools">
                <button onClick={() => run("导出中", backup)}>导出备份</button>
                <label className="button">
                  导入备份
                  <input
                    className="hidden"
                    type="file"
                    accept=".json"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f && confirm("以副本导入作文？"))
                        run("恢复中", async () => {
                          await restore(f);

                          say("已导入");
                        });
                      e.target.value = "";
                    }}
                  />
                </label>
              </div>
            </section>
          </fieldset>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
