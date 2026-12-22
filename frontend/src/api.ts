import type { Essay, Result } from "./data";
export async function request(path: string, body?: FormData | string) {
  const response = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          body,
          headers: {
            "X-Workbench": "1",
            ...(typeof body === "string"
              ? { "Content-Type": "application/json" }
              : {}),
          },
        }
      : {},
  );
  if (!response.ok)
    throw Error(
      (await response.json().catch(() => null))?.detail || "本地服务异常",
    );
  return response;
}
export async function scan(pages: Blob[], visual: boolean) {
  const form = new FormData();
  pages.forEach((file, i) => form.append("files", file, String(i)));
  return (await request("ocr?visual=" + visual, form)).json();
}
type Event = Partial<Result> & {
  stage?: string;
  result?: unknown;
  error?: string;
};
export async function review(
  { title, text, topic, ocr }: Essay,

  receive: (event: Event) => Promise<void>,
) {
  // 沿用原版视觉校对的疑点标注，避免重新推断评分依据。
  const uncertain = ocr?.uncertain;
  const response = await request(
    "review",
    JSON.stringify({ title, text, topic, uncertain }),
  );
  const reader = response
    .body!.pipeThrough(new TextDecoderStream())
    .getReader();
  let pending = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) throw Error("连接中断，已保存完成的阶段");
    const lines = (pending + value).split("\n");
    pending = lines.pop()!;
    for (const line of lines) {
      const event: Event = JSON.parse(line);
      if (event.error) throw Error(event.error);
      await receive(event);
      if (event.report) return;
    }
  }
}
