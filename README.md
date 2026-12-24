# 高中议论文评阅 · 第二版

一篇文章只调用一次入口程序。传一张单栏或多栏图片，或按阅读顺序传多张纵向、正向的图片。多篇作文请分开运行，每篇使用独立输出目录。支持 JPG、PNG、WEBP、BMP 和单篇 TXT、JSON，暂不支持直接输入 PDF。

## Windows 本地工作台

启动方式：双击运行 `start.bat` 或 `dev.bat`。

使用 Node.js 22.19 或更高的 22.x 版本。首次运行需要联网安装依赖。两个启动器都使用项目的 `.venv` 和 `backend/requirements.txt`。

| 使用场景 | 双击启动 | 修改代码后 |
|---|---|---|
| 日常批改、查看历史、验证正式构建 | `start.bat` | 启动时检查类型并构建前端，由 FastAPI 提供页面。修改源码后重新启动并刷新页面 |
| 开发界面、调试接口 | `dev.bat` | 保存 CSS 或 React 组件后，Vite 自动更新页面。保存 Python 文件后，后端自动重载，已显示的数据需要重新请求 |

**切换模式前先保存草稿，关闭原服务窗口，再启动另一个脚本。** 两种模式都打开 [本地工作台](http://127.0.0.1:8765/)，同一浏览器配置文件可直接访问原有记录。开发模式还需空闲的 8766 端口，Vite 会将 `/api` 请求转发到该端口。

开发时部分改动可能触发整页刷新，后端重载会中断正在进行的请求。修改项目根目录的 `.env` 后请重新启动。提交前可运行 `npm --prefix frontend run build` 检查类型和构建结果。

- 在项目根目录的 `.env` 中设置 `DASHSCOPE_API_KEY=你的密钥`，重启后生效。录入、草稿、普通 OCR 与历史记录无需密钥。视觉校对会发送图片裁片，批改会发送文本，请只使用获授权的材料。
- 一次录入一篇。多页图片按文件选择顺序处理，识别后对照原图校对。编辑分段后请核对原识别疑点的段号。点击保存草稿或开始批改才会保存。中断后可查已完成的阶段，重新批改会从头运行。
- 评分沿用原有 assess、audit 和 render，教师复评单独记录。提示词与量表只读。服务端仅在请求期间使用临时目录。
- 作文、图片和报告保存在固定地址对应的浏览器 IndexedDB。切换浏览器、配置文件或端口会看到不同记录。清除站点数据前请在设置中导出 JSON 备份，导入时会创建副本。
- 离线验证可运行 `.venv\Scripts\python -X utf8 -m unittest discover -s backend` 和 `npm --prefix frontend run build`。

## 安装与测试



在 Python 3.9 环境中运行。离线单元测试无需 API 密钥。在线测试前请准备自己的 essay.txt。

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest
```

## 运行

Python 3.9，安装 requirements.txt。下面的命令以已激活虚拟环境为例。在线请求只需在环境中设置 DASHSCOPE_API_KEY，也可以在提示时隐藏输入。不要在命令、配置文件或仓库中粘贴密钥。

```sh
# 本地排版识别，不调用云端
python review_essay.py page.jpg --ocr-only --out runs/local
# 同一篇三张照片，按传入顺序处理，开启视觉校对
python review_essay.py p1.jpg p2.jpg p3.jpg --visual --out runs/one-essay
# 一张三栏试卷
python review_essay.py page.jpg --visual --out runs/full
# 直接给校对后的文本打分，以换行划分自然段
python review_essay.py essay.txt --title "文章标题" --topic "命题原文和写作要求" --out runs/text
```

使用 --visual 时将每栏正文裁片发送给 qwen3-vl-plus；非 --ocr-only 模式会发送文本给 qwen3.8-flash。仅处理授权材料。macOS 需要指定网卡时可另加 --interface en0。输出含完整原文，请勿公开。--resume 仅复用输入及提示词匹配且通过检查的前四个文本阶段。它不会跳过视觉和独立复核请求。tokens.json 只统计当前进程成功调用的文本阶段，不能用于对账。

## 页、栏、段

1. 保留文件顺序，按 EXIF 方向读取，复用同一 OCR 模型。按行首横坐标聚类，先从左到右分栏，再在每栏从上到下排列。识别“题目”字段，单独记录被排除的题号、页眉和页脚等候选项。
2. 用局部左页边距与估算字宽检测缩进。换页或换栏不自动换段。source.json 的 locations 记载原始段落中每行的页号、栏号、框和段内起点。确认段落有误时可用 --starts '[0,6,14]' 指定整篇的段首行号，从0开始。标题请用 --title 指定或覆盖。无题名和命题时只评内容。
3. 对低置信行用局部对比度拉伸和边缘填充重读。启用视觉校对时，只有单字分歧得到重读支持，或低置信字的视觉读法也获前五候选概率支持，才暂时替换。其他分歧留在 proof.json。多次识别一致仍可能出错。
4. 页序颠倒、重叠拍摄、严重透视、竖排、无缩进、页眉与正文连框等仍需检查。当前不会自动去除重复拍摄的整页。识别版面后，全文一次进入分析，单篇需能容纳在模型上下文中。

## 五份提示词

只维护 prompts/highschool/ 作为新版高中入口的提示词目录。原版 argument.py 和小学 pipeline.py 仍可单独复现实验。

|顺序|阶段|可见信息|产物|
|---|---|---|---|
|01|审题与段落|原文、标题、命题|中心判断、段号、功能、段落原句|
|02|论证逻辑|原文、段落表|主张、前提、支持和反驳、隐含条件、最强异议|
|03|语言|原文和存疑片段，不读逻辑评价|效果、语言问题、可选润色；与疑点重叠的意见暂缓|
|04|量表评分|全文、前三步证据、量表|整体判断、五维反馈、15项等级及引文|
|05|独立复核|原文、初评分与分歧|查漏例、重复扣分和证据矛盾，不自动改分|

题目、正文和中间输出不作为模型指令。题目区分 topic（命题要求）与 title（自拟标题）。每项 0–4 分，未体现、较弱、部分达成、主要达成、充分达成。五维上限为 8、12、16、12、12，总分由程序相加。这是试用量表，不等同于高考官方评分细则。report.md 面向阅读，report.json 保留原始意见、疑点和复核标记。引文校验只确认文字存在，不证明结论正确。

## 论文与源码边界

- [GRAFE 原文，第 3 页](https://aclanthology.org/2026.emnlp-main.1055.pdf) 将议论单元区分为中心主张、主张和前提，用支持和反驳表示关系。这里改为显式 JSON 图，允许同段多节点；未验证到作者可用的代码仓库，也没有训练图编码器。
- [HiFTS 论文](https://aclanthology.org/2026.findings-emnlp.863/) 与 [Yang 等作者公开的 prompts.py](https://github.com/Atiyahsama/HiFTS/blob/main/hifts/prompts.py) 使用整体、维度、细项的层级反馈。高中版借用这个组织方式和固定编号，独立设计15项。原始提示词使用小学20项平均分，不能当作高中等级标准。项目小学对照实验沿用作者发布的 trait_map.csv。
- [FeedEval](https://aclanthology.org/2026.findings-acl.615/) 的具体性、有效性和帮助性用于设计反馈检查。没有复现论文中的独立训练评估器。

## 本地复现实验

准备自己的 examples/test1-layout.json（regions 为各栏坐标列表）后，check_pages.py 把本地 runs/test1.jpg 整页和按栏裁出的三张图分别送进同一识别器。compare_ocr.py 复用先前保存的视觉转写和校读稿，比较去换行的编辑距离。这是同一试卷的模拟分页，校读稿非独立真值，不能据此推断其他文章的普遍准确率。相关试卷、数据和模型输出未包含在源码包内。

报告附录的指标表生成函数改编自 Yang 等人的 [HiFTS trait_table_text](https://github.com/Atiyahsama/HiFTS/blob/main/hifts/prompts.py)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 标明来源，改为遍历本项目的高中量表。原论文权重和训练代码未引入。

## 旧版与协作

## 研究与复现

结构分析参考 [GRAFE](https://aclanthology.org/2026.emnlp-main.1055/)，分层反馈参考 [HiFTS](https://aclanthology.org/2026.findings-emnlp.863/)。本仓库为提示词实现，未训练模型。小学对照流程通过 grade.py 使用 10 分制，不能与高中结果直接换算。

运行小学流程前请先将 CFMS-34/trait_map.csv 保存到 data/trait_map.csv，来源为 [Yang 等人的 HiFTS / CFMS-34](https://github.com/Atiyahsama/HiFTS/tree/main/CFMS-34)，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 授权。若运行 evaluate.py 和 score.py，请按作者许可将 full 下的 train.csv、dev.csv、test.csv 放在 data/full/。仓库不含真实作文和试卷。

## 参与贡献

欢迎 Fork 后在新分支修改并提交 Pull Request。请说明改动、测试命令及结果。请勿提交密钥、真实学生作品或含身份信息的截图。
