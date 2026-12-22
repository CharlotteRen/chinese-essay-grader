# 中文手写作文评阅

对照 PP-OCRv6 与 Qwen-VL 的转写，分析高中议论文的主张、论据和段落关系，再逐项引用原文评分。试用量表共 60 分，结果供教师复核，不代表考试分数。

## 快速开始

在 Python 3.9 环境中运行。离线单元测试无需 API 密钥。在线测试前请准备自己的 essay.txt。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
python argument.py essay.txt
```

最后一条命令会向千问北京接口发送作文，可能产生费用。使用环境变量 DASHSCOPE_API_KEY 或按提示隐藏输入密钥。请只处理获得授权且去除身份信息的材料。

## 高中议论文

输入为每段一行的 UTF-8 文本，或带 text 字段的 JSON。topic 填命题材料和任务，title 填文章标题。有 topic 时核对任务，只有 title 时判断题文呼应，均无时只评价内容。输出在 runs/ 下，包含论证图、原文引证、分项和建议。

```sh
python argument.py essay.txt --topic "讨论重复与创造的关系"
python essay.py page.jpg layout.json --out runs/demo
```

图片命令需要按自己的页面创建 layout.json。例如单栏两段可用 `{"regions":[[0,0,800,1000]],"paragraph_starts":[0,5]}`。regions 为每个正文栏的左、上、右、下像素坐标，按阅读顺序排列。paragraph_starts 为各段起始行号，从 0 开始。程序把正文裁片发给视觉模型，保留 OCR、视觉转写、校对记录和评分结果。只在 OCR 置信度低且视觉候选获得字符概率支持时自动替换，其余分歧保留待查。阈值尚未校准。

## 研究与复现

结构分析参考 [GRAFE](https://aclanthology.org/2026.emnlp-main.1055/)，分层反馈参考 [HiFTS](https://aclanthology.org/2026.findings-emnlp.863/)。本仓库为提示词实现，未训练模型。小学对照流程通过 grade.py 使用 10 分制，不能与高中结果直接换算。

运行小学流程前请先将 CFMS-34/trait_map.csv 保存到 data/trait_map.csv，来源为 [Yang 等人的 HiFTS / CFMS-34](https://github.com/Atiyahsama/HiFTS/tree/main/CFMS-34)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。若运行 evaluate.py 和 score.py，请按作者许可将 full 下的 train.csv、dev.csv、test.csv 放在 data/full/。仓库不含真实作文和试卷。

## 参与贡献

欢迎 Fork 后在新分支修改并提交 Pull Request。请说明改动、测试命令及结果。请勿提交密钥、真实学生作品或含身份信息的截图。
