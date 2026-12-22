import { useState } from "react";
import { download, stages, type Review } from "./data";
export type Rubric = Record<string, Record<string, string>>;
export function Report({
  review: r,
  rubric,
  update,
  locate,
}: {
  review: Review;
  rubric: Rubric;
  locate: (paragraph: number, quote: string) => void;
  update: (r: Review) => void;
}) {
  const report = r.report;
  const [score, setScore] = useState(r.score ?? report?.total);
  const [note, setNote] = useState(r.note || "");
  const marks = report?.results["04_marks"];
  return (
    <>
      <small>
        {r.model} · {new Date(r.time).toLocaleString()}
      </small>
      {r.error && <p>{r.error}</p>}
      {report && marks && (
        <>
          <h2>AI 初评　{report.total} / 60</h2>
          <p>{marks.overall}</p>
          {Object.entries(rubric).map(([name, items]) => (
            <details key={name}>
              <summary>
                {name}　{report.scores[name]} / {Object.keys(items).length * 4}
              </summary>
              {Object.entries(items).map(([id, desc]) => {
                const m = marks.marks[id];
                return (
                  <article key={id}>
                    <b>
                      {id} · {desc}　{m.level}/4{" "}
                      {report.review_marks.includes(id) && "待查"}
                    </b>
                    <button
                      className="quote"
                      onClick={() => locate(m.p, m.quote)}
                    >
                      第{m.p}段「{m.quote}」
                    </button>
                    {m.reason}
                  </article>
                );
              })}
            </details>
          ))}
          <details>
            <summary>完整报告与复核意见</summary>
            <pre>{r.markdown}</pre>
          </details>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              update({ ...r, score, note });
            }}
          >
            <label>
              教师评分
              <input
                type="number"
                required
                min="0"
                max="60"
                value={score ?? ""}
                onChange={(e) =>
                  setScore(e.target.value === "" ? undefined : +e.target.value)
                }
              />
            </label>
            <textarea
              placeholder="填写教师评语"
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <div className="tools">
              <button className="primary">保存复评</button>
              <button
                type="button"
                onClick={() =>
                  download(
                    r.markdown +
                      (r.score != null
                        ? "\n\n## 教师复评 " + r.score + "/60\n" + r.note
                        : ""),
                    "评阅报告.md",
                  )
                }
              >
                导出已保存报告
              </button>
            </div>
          </form>
        </>
      )}
    </>
  );
}

export function StageDetails({ review: r }: { review: Review }) {
  return (
    <details>
      <summary>阶段输出与模型配置</summary>
      {Object.entries(r.steps).map(([name, value]) => (
        <details key={name}>
          <summary>{stages[name]}</summary>
          <pre>{JSON.stringify(value, null, 2)}</pre>
        </details>
      ))}
      <pre>
        {JSON.stringify({ tokens: r.tokens, prompts: r.prompts }, null, 2)}
      </pre>
    </details>
  );
}
