import { useEffect, useRef, useState } from "react";
import {
  ImagePlus,
  Plus,
  X,
  ChevronLeft,
  ChevronRight,
  Maximize2,
} from "lucide-react";
import "./gallery.css";

type Props = {
  pages: Blob[];
  upload: (files: File[]) => void;
  change: (pages: Blob[]) => void;
  busy: boolean;
};

export function Gallery({ pages, upload, change, busy }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [selected, select] = useState<Blob>();
  const [urls, setUrls] = useState<string[]>([]);
  const [target, hover] = useState(-1);
  // 以文件本身跟踪当前页，调整顺序后仍显示同一张图。
  const index = Math.max(0, selected ? pages.indexOf(selected) : 0);
  const count = pages.length;
  useEffect(() => {
    const next = pages.map((page) => URL.createObjectURL(page));
    setUrls(next);
    return () => next.forEach((url) => URL.revokeObjectURL(url));
  }, [pages]);

  function move(from: number, to: number) {
    if (busy || from === to || !pages[from] || !pages[to]) return;
    const next = [...pages];
    next.splice(to, 0, ...next.splice(from, 1));
    select(pages[from]);
    change(next);
  }
  function remove(i: number) {
    if (i === index) select(pages[i + 1] ?? pages[i - 1]);
    change(pages.filter((_, j) => i !== j));
  }
  const picker = (
    <label className={count ? "append" : "drop"}>
      {count ? (
        <Plus />
      ) : (
        <>
          <ImagePlus size={38} />
          <b>点击上传或拖入作文文件</b>
          <small>JPG、PNG、WEBP、BMP 或单篇 TXT</small>
        </>
      )}
      <input
        className="hidden"
        aria-label={count ? "继续上传图片" : "上传作文文件"}
        type="file"
        multiple
        accept={
          count
            ? ".jpg,.jpeg,.png,.webp,.bmp"
            : ".jpg,.jpeg,.png,.webp,.bmp,.txt"
        }
        onChange={(e) => {
          upload(Array.from(e.target.files || []));
          e.target.value = "";
        }}
      />
    </label>
  );
  return (
    <div
      className="gallery"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => {
        e.preventDefault();
        if (!busy && e.dataTransfer.files.length)
          upload(Array.from(e.dataTransfer.files));
      }}
    >
      <div className="row">
        <strong>
          <ImagePlus />
          作文图片
        </strong>
        <small>
          {count ? `第 ${index + 1} / ${count} 页` : "支持多页上传"}
        </small>
      </div>
      {!count ? (
        picker
      ) : (
        <>
          <button
            className="original"
            aria-label="放大作文图片"
            onClick={() => dialog.current?.showModal()}
          >
            <img src={urls[index]} alt={`作文第 ${index + 1} 页`} />
            <Maximize2 />
          </button>
          <div className="page-tray">
            <div className="strip" role="group" aria-label="作文缩略图">
              {pages.map((_, i) => (
                <div
                  key={i}
                  className={"thumbnail" + (target === i ? " destination" : "")}
                  onDragOver={(e) => {
                    if (
                      e.dataTransfer.types.includes("application/x-essay-page")
                    ) {
                      e.preventDefault();
                      hover(i);
                    }
                  }}
                  onDragLeave={() => hover(-1)}
                  onDrop={(e) => {
                    const from = e.dataTransfer.getData(
                      "application/x-essay-page",
                    );
                    if (from === "") return;
                    e.preventDefault();
                    e.stopPropagation();
                    hover(-1);
                    move(Number(from), i);
                  }}
                >
                  <button
                    className="tile"
                    aria-label={`查看第 ${i + 1} 页`}
                    aria-pressed={index === i}
                    onClick={() => select(pages[i])}
                    draggable={!busy && count > 1}
                    onDragStart={(e) => {
                      e.dataTransfer.setData(
                        "application/x-essay-page",
                        String(i),
                      );
                      e.dataTransfer.effectAllowed = "move";
                    }}
                    onDragEnd={() => hover(-1)}
                    onKeyDown={(e) => {
                      if (
                        e.altKey &&
                        ["ArrowLeft", "ArrowRight"].includes(e.key)
                      ) {
                        e.preventDefault();
                        move(i, i + (e.key === "ArrowLeft" ? -1 : 1));
                      }
                    }}
                  >
                    <img draggable={false} src={urls[i]} alt="" />
                    <span>{i + 1}</span>
                  </button>
                  <button
                    className="remove"
                    aria-label={`删除第 ${i + 1} 页`}
                    onClick={() => remove(i)}
                  >
                    <X />
                  </button>
                </div>
              ))}
            </div>
            {picker}
          </div>
          <dialog
            className="lightbox"
            ref={dialog}
            aria-label="作文原图"
            onClick={(e) => {
              if (e.target === dialog.current) dialog.current.close();
            }}
            onKeyDown={(e) => {
              if (e.key === "ArrowLeft" && index > 0) select(pages[index - 1]);
              if (e.key === "ArrowRight" && index < count - 1)
                select(pages[index + 1]);
            }}
          >
            <button
              className="close"
              aria-label="关闭预览"
              onClick={() => dialog.current?.close()}
            >
              <X />
            </button>
            <img src={urls[index]} alt={`作文第 ${index + 1} 页原图`} />
            {count > 1 && (
              <>
                <button
                  className="previous"
                  aria-label="上一张"
                  disabled={!index}
                  onClick={() => select(pages[index - 1])}
                >
                  <ChevronLeft />
                </button>
                <button
                  className="next"
                  aria-label="下一张"
                  disabled={index === count - 1}
                  onClick={() => select(pages[index + 1])}
                >
                  <ChevronRight />
                </button>
                <span>
                  {index + 1} / {count}
                </span>
              </>
            )}
          </dialog>
        </>
      )}
    </div>
  );
}
