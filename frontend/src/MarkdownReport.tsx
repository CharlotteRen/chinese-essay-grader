import { memo } from "react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";
import "./markdown.css";

// 评语输入不改变报告内容，避免每次按键都重新解析全文。
export default memo(function MarkdownReport({
  text,
}: {
  text: string;
}) {
  return (
    <div className="markdown-report">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        components={{
          // 报告含用户和模型文本，不自动加载外部图片。
          img: ({ alt }) => <span>{alt}</span>,
          table: ({ children }) => (
            <div className="report-table">
              <table>{children}</table>
            </div>
          ),
        }}
      >
        {text}
      </Markdown>
    </div>
  );
});
