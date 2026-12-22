import { Circle, CircleCheck, LoaderCircle } from "lucide-react";
import { stages } from "./data";

const steps = Object.entries(stages);

// 后端串行执行，只有上一阶段校验通过才会开始下一阶段。
// 同一阶段重试时保持加载状态，独立复核返回最终报告后再切换视图。
export function ReviewProgress({ stage }: { stage: string }) {
  const active = steps.findIndex(([id]) => id === stage);
  return (
    <div className="review-progress" aria-live="polite">
      <ol>
        {steps.map(([id, label], index) => {
          const done = index < active;
          const current = index === active;
          const Icon = done ? CircleCheck : current ? LoaderCircle : Circle;
          return (
            <li
              key={id}
              aria-current={current ? "step" : undefined}
              className={done ? "completed" : undefined}
            >
              <Icon
                size={19}
                aria-hidden="true"
                className={current ? "status-loader" : undefined}
              />
              {label}
            </li>
          );
        })}
      </ol>
    </div>
  );
}
