import Dexie, { type Table } from "dexie";
export const stages: Record<string, string> = {
  "01_paragraphs": "审题与段落",
  "02_logic": "论证逻辑",
  "03_language": "语言表达",
  "04_marks": "量表评分",
  "05_audit": "独立复核",
};
export type Config = { model: string; prompts: Record<string, string> };
export type Draft = { title: string; topic: string; text: string };
export type Result = {
  markdown: string;
  tokens: Record<string, number>;
  report: {
    audit: unknown;
    scores: Record<string, number>;
    total: number;
    status: string;
    results: {
      "04_marks": {
        overall: string;
        marks: Record<
          string,
          { p: number; quote: string; reason: string; level: number }
        >;
      };
    };
    review_marks: string[];
  };
};
export type Review = Draft &
  Config &
  Partial<Result> & {
    time: number;
    steps: Record<string, unknown>;
    error?: string;
    score?: number;
    note?: string;
  };
export type Essay = Draft & {
  id: string;
  updated: number;
  pages: Blob[];
  ocr?: {
    text: string;
    title: string;
    uncertain?: { p: number; fragment: string }[];
  };
  reviews: Review[];
};
export const fresh = (): Essay => ({
  id: crypto.randomUUID(),
  updated: Date.now(),
  pages: [],
  title: "",
  topic: "",
  text: "",
  reviews: [],
});
const db = new Dexie("yuejian");
db.version(1).stores({ essays: "id,updated" });
export const essays: Table<Essay, string> = db.table("essays");

export function download(content: string, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([content], { type: "text/plain;charset=utf-8" }),
  );
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
// 图片仅在导出时编码，日常读写保留 Blob。
export async function backup() {
  const rows = await essays.toArray();
  const data = await Promise.all(
    rows.map(async (row) => ({
      ...row,
      pages: await Promise.all(
        row.pages.map(
          async (page) =>
            new Promise<string>((resolve, reject) => {
              const reader = new FileReader();
              reader.onload = () =>
                resolve(String(reader.result).split(",")[1]);
              reader.onerror = () => reject(reader.error);
              reader.readAsDataURL(page);
            }),
        ),
      ),
    })),
  );
  download(JSON.stringify({ version: 1, data }), "阅笺备份.json");
}
export async function restore(file: File) {
  const { version, data } = JSON.parse(await file.text());
  if (version !== 1 || !Array.isArray(data)) throw Error("备份格式错误");
  const rows = data.map((row) => {
    if (typeof row.text !== "string" || !Array.isArray(row.reviews))
      throw Error("作文数据无效");
    // 作为副本导入，避免覆盖当前作文。
    return {
      ...row,
      id: crypto.randomUUID(),
      pages: row.pages.map(
        (s: string) =>
          new Blob([Uint8Array.from(atob(s), (c) => c.charCodeAt(0))]),
      ),
    };
  });
  await db.transaction("rw", essays, () => essays.bulkAdd(rows));
}
