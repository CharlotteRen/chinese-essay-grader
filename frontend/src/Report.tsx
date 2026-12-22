import { lazy, Suspense, useState } from "react";
import { download, stages, type Review } from "./data";
const MarkdownReport = lazy(() => import("./MarkdownReport"));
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
  const [score, setScore] = useState(r.score);
  const [note, setNote] = useState(r.note || "");
  const [expanded, setExpanded] = useState(false);
  const marks = report?.results["04_marks"];
  return (
    <>
      <div className="result-content">
        {r.error && <p>{r.error}</p>}
        {report && marks && (
          <>
            <strong className="ai-score">
              AI 初评 <span>{report.total}</span>/ 60
            </strong>
            <p>{marks.overall}</p>
            {Object.entries(rubric).map(([name, items]) => (
              <details key={name}>
                <summary>
                  {name}　{report.scores[name]} /{" "}
                  {Object.keys(items).length * 4}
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
            <details
              onToggle={(event) => setExpanded(event.currentTarget.open)}
            >
              <summary>完整报告与复核意见</summary>
              {expanded && (
                <Suspense fallback={<small>正在加载报告…</small>}>
                  <MarkdownReport text={r.markdown ?? ""} />
                </Suspense>
              )}
            </details>
            <form
              id="teacher-review"
              onSubmit={(e) => {
                e.preventDefault();
                update({ ...r, score, note });
              }}
            >
              <strong>教师复评</strong>
              <input
                type="number"
                aria-label="分数"
                placeholder="分数"
                required
                min="0"
                max="60"
                value={score ?? ""}
                onChange={(e) =>
                  setScore(e.target.value === "" ? undefined : +e.target.value)
                }
              />
              <textarea
                rows={2}
                aria-label="教师评语"
                placeholder="填写教师评语"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </form>
          </>
        )}
      </div>
      <ReportActions review={r} score={score} />
    </>
  );
}

// 操作行始终占位，未完成评阅时也与正文栏底部对齐。
export function ReportActions({
  review: r,
  score,
}: {
  review?: Review;
  score?: number;
}) {
  const canSave =
    !!r?.report &&
    score !== undefined &&
    Number.isInteger(score) &&
    score >= 0 &&
    score <= 60;
  return (
    <div className="report-actions">
      {r?.report && (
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
          导出报告
        </button>
      )}
      <button
        disabled={!canSave}
        className="primary"
        type="submit"
        form="teacher-review"
      >
        保存
      </button>
    </div>
  );
}

export function StageDetails({ review: r }: { review: Review }) {
  return (
    <details>
      <summary>阶段输出</summary>
      {Object.entries(r.steps).map(([name, value]) => (
        <details key={name}>
          <summary>{stages[name]}</summary>
          <pre>{JSON.stringify(value, null, 2)}</pre>
        </details>
      ))}
    </details>
  );
}
