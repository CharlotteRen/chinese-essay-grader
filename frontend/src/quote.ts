const name = "essay-quote";
export function clearQuote() {
  CSS.highlights?.delete(name);
}

// 与评分端一致，段号从 1 开始，空行不计入段落。
export function highlightQuote(
  body: HTMLElement,
  paragraph: number,
  quote: string,
) {
  clearQuote();
  const lines = Array.from(body.innerText.matchAll(/[^\r\n]+/g)).filter((m) =>
    m[0].trim(),
  );
  const line = lines[paragraph - 1];
  if (!line || !quote) return false;
  const offset = line[0].indexOf(quote);
  if (offset < 0) return false;

  // 浏览器可能将换行表示为文本或 br。忽略换行后映射回文本节点，
  // 用 Range 高亮，不向编辑区插入标签或改写用户输入。
  const start = body.innerText
    .slice(0, line.index! + offset)
    .replace(/[\r\n]/g, "").length;
  const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
  const range = new Range();
  let pos = 0;
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.nodeValue!;
    for (let i = 0; i < text.length; i++) {
      if (text[i] === "\n" || text[i] === "\r") continue;
      if (pos === start) range.setStart(node, i);
      if (++pos !== start + quote.length) continue;
      range.setEnd(node, i + 1);
      if (range.toString() !== quote) return false;
      if (CSS.highlights) CSS.highlights.set(name, new Highlight(range));
      else {
        const selection = window.getSelection();
        selection?.removeAllRanges();
        selection?.addRange(range);
      }
      const rect = range.getBoundingClientRect();
      body.scrollTop +=
        rect.top -
        body.getBoundingClientRect().top +
        (rect.height - body.clientHeight) / 2;
      const target = range.getBoundingClientRect();
      if (target.top < 0 || target.bottom > window.innerHeight)
        body.scrollIntoView({ block: "center" });
      return true;
    }
  }
  return false;
}
