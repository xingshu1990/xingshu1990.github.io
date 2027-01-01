# 课程发布到 GitHub Pages 博客规范（供定时任务调用）

> 每次定时任务生成新课后，在完成邮件发送后执行以下步骤，把课程发布到 `https://xingshu1990.github.io`。
> 只操作 `D:\hugo\blog` 仓库并 `git push`，不改动邮箱流程、不触碰其他系列已有文章。

## 1. 三类系列的映射

| 系列 | categories | url 前缀 | 文件名（content/posts/） | 配图目录（static/images/lessons/） |
|---|---|---|---|---|
| Python 算法 | `Python算法` | `/python-algorithm/<N>/` | `python-algorithm__<NN>.md`（NN 两位补零，如 48） | `python-algorithm/<slug>.png` |
| Python 技术栈 | `Python技术栈` | `/py-tech-stack/<N>-<短词>/` | `py-tech-stack__<NN>.md` | `py-tech-stack/<slug>.png` |
| 心理学 | `心理学` | `/psychology/<N>/` | `psychology__<NN>.md` | `psychology/<slug>.png` |

- `<N>` 为课号，不补零；`<slug>` 为 url 最后一段（如 `48` 或 `48-asyncio`）。
- 若目标文件已存在，**不得覆盖**：停止发布并在报告中说明「目标文章已存在」。

## 2. 写入博客文章 Markdown

文件路径：`D:\hugo\blog\content\posts\<文件名>`，UTF-8 无 BOM，front matter 使用 YAML（`---` 包裹）：

```markdown
---
title: "关键词在前、主题说明｜第N课"
url: "/python-algorithm/48/"
slug: "48"
date: 2026-12-26T00:00:00+08:00
description: "一句话摘要（不超过 120 字，禁止包含连续的三个短横线 ---）"
categories:
  - Python算法
tags:
  - 关键词1
  - 关键词2
lesson: 48
---

![第N课 主题 概念图解](/images/lessons/python-algorithm/48.png)

> 本课定位/前置知识等引用块（可沿用课程 Markdown 开头引用块；其中「第 X 课」会由博客自动渲染为链接）

（课程正文，保持原课程 Markdown 的标题层级、代码块围栏闭合、表格）
```

要点：
- `title` 用「**关键词在前、主题说明｜第N课**」格式（例：`Python 二分查找：原理与代码｜第27课`、`认知失调：为什么贵的东西越看越好｜第12课`），**≤50 字**（加上站点后缀「 - 行书的个人博客」后 ≤60 字，避免搜索结果页截断）；不要用 ASCII 单引号 `'`（会被转义成 `&#39;` 多占 4 字），改用「」；`lesson` 必须为纯整数（排序依赖它）。
- `description` 里不要出现 `---`，否则会截断 front matter。
- 正文首行放图解引用，图片文件需先复制到 `static/images/lessons/<系列目录>/<slug>.png`，再按第 3 节切成 6 片竖排 JPEG 并把首行替换为 6 行引用。
- 保留课程 Markdown 的所有围栏代码块闭合完整；行内代码/公式原样保留。
- 不要包含文末 `seo-internal-links`、`code-downloads` 等博客自动追加模块。

### 2.1 正文 SEO/GEO 结构要求（2026-12-28 起，依据 8003 SERP 月度因素与 8001/8002 审计）

在保留原教学内容与图解引用位置的前提下，对写入博客的正文做以下合理调整：

| 要求 | 具体做法 | 依据 |
|---|---|---|
| 答案前置、定义句开头 | 图解引用之后的第一段，用 40-80 字直接给出「<关键词> 是……」定义句，关键词前置 | 8002 的 `geo_definition_lead` / `geo_answer_first`；Cross-Encoder 偏好定义句 |
| H2 结构 | 全篇 ≥6 个 H2，小标题尽量带关键词，层级不跳级 | 8003 前 3 名平均 H2 = 7.7、前 10 = 6.1 |
| 关键词自然覆盖 | 核心关键词自然出现约 15-25 次（至少 3 次），不堆砌 | 8003 前 3 名平均正文关键词 20.1 次；关键词堆砌有负面效果 |
| 可切片结构 | 至少 1 个列表或表格；文末加 3-5 条 FAQ（每问一句 40-80 字短答） | 8002 的 `geo_extractable_blocks`；FAQ/表格易被 RAG 切片引用 |
| 数据点与权威引用 | 引用 1-2 条官方/权威来源（官方文档、论文、标准），标注实测数据与日期 | 8002 的 `/geo/citation` 结构信号（data_points、references） |
| 正文内链 | 正文中自然插入 1-2 条同系列文章链接，锚文本带关键词；文末「同系列相关 5 篇」由模板自动生成，不要手写重复块 | 8003 前 3 名平均内链 181.5、前 10 = 115.6；本站原仅 36 条 |

不要改变教学顺序、代码示例、实测输出和图解渲染规则；上述要求只影响博客正文的表达与结构。

### 2.2 正文出处清洗（发布前必做，2026-12-26 起）

课程 Markdown 是写给本地工作区看的，含读者拿不到的本地路径与「本机」表述。写入博客文章前必须改写成读者可用的出处：

| 原文（本地工作区表述） | 博客正文改成 |
|---|---|
| `` `算法/Python/代码/第NN课_xxx.py` ``、`` `编程/Python/课程/...` `` 等本地路径前缀 | 去掉路径前缀，只留文件名；并在句中写「（本页底部下载卡片可下载）」 |
| `cd 算法/Python/代码` / `cd "E:/WorkBuddy AI/..."` 等命令块首行 | 删除该行；命令块只剩 `python 第NN课_xxx.py` |
| `` `code/dayNN_xxx.py` ``、`在 code/ 目录运行` | 去掉 `code/` 前缀，改成「运行 `python dayNN_xxx.py`（脚本见本页底部下载卡片）」 |
| `本机实测` / `本机运行结果` / `本机实跑` | `实测` / `运行结果` / `实跑` |
| `完整源码见附件 .py` | `完整源码见本页底部下载卡片` |
| `` `lessons/_outNN_xxx.txt` `` 等本地输出文件 | 删除该路径引用（「（输出存到 …）」整段删） |
| `E:/WorkBuddy AI/...`、`C:/Users/Administrator/...` 等绝对路径 | 不得出现在正文（示例输出里的除外，需保留原样） |

- 只改正文与 front matter，**不改代码块内的代码本体**（仅删 `cd` 到本地目录的行）。
- 发布前自检：文章正文中不得出现 `算法/Python/代码`、`编程/Python/`、`本机运行`、`本机实测`、`见附件`。

## 3. 复制图解并切成竖排切片（必做）

### 3.0 图解字体规范（2026-12-31 起，三类目统一，网站与邮件同时生效）

- `.excalidraw` 源文件中禁止使用 `fontFamily=1`（Virgil）和 `fontFamily=5`（Excalifont）手写体；文本统一使用 `fontFamily=3`（Cascadia）或 `2`（Helvetica），由渲染模板统一映射字体。
- 渲染入口固定为 `C:\Users\Administrator\.workbuddy-ai\skills\excalidraw-diagram\scripts\render_template.html`：已用 `@font-face` + `unicode-range` 把 Excalidraw 的 4 个字体族名重新绑定到本机真实字体——西文/数字/符号走 `Cascadia Code`（等宽、零号带斜杠，`0` 与 `o/O`、`1/l/I` 互不混淆），中文走 `Noto Sans SC`（端正黑体）。字体文件随 skill 自带于 `scripts/fonts/`，无需安装。
- 模板在 `exportToSvg` 后还会强制把 `<text>` 的 `font-family` 改写为 `"Cascadia Code", "Noto Sans SC", "Microsoft YaHei", sans-serif`，以绕开 Excalidraw 动态注入的 `Excalifont`/`Xiaolai`/`Virgil` 手写字体（仅靠 `@font-face` 映射对 `fontFamily=5` 无效，曾导致算法第56/57课残留手写体）。
- **不得自行改模板或事后改 `<text>` 的 `font-family`**，否则会破坏 Excalidraw 的排版测量，导致换行与框宽错位。验收时必须目视抽查覆盖 `fontFamily=5/1` 的课目，不能只靠文件 md5 一致。
- 细则与邮件侧同步规则见 `C:\Users\Administrator\.workbuddy-ai\scripts\MAIL_RENDER_RULES.md`「图解字体规范」。
- 例外：2026-12-31 对既有三类目 83 张图解做字体统一回填时，允许覆盖历史 PNG/WebP（用户明确要求）；日常新增课程仍遵守下方「不得覆盖」规则。

- 把本次生成的 `第NN课_主题_图解.png` 复制为 `D:\hugo\blog\static\images\lessons\<系列目录>\<slug>.png`（如 `psychology/50.png`）。若文件名已存在，不得覆盖。
- **首图必须切成竖排多片 WebP**（整张 Excalidraw 巨图像素动辄 6000 万，iPhone 会被系统降采样，点击放大后模糊）。复制完 PNG 后立刻执行：

```bash
python /d/hugo/blog/tools/slice_images.py --post /d/hugo/blog/content/posts/<文件名>.md
```

脚本行为：按横向空白带把首图切成最多 6 片、每片裁掉右侧空白、缩到 2000px 宽，并折叠片内多余垂直空白列（右侧/卡片间留白只保留约 48px，避免 iPhone 竖屏上文字过小），输出 WebP quality 82 到同目录 `<slug>-01.webp` … `<slug>-06.webp`，同时生成 1200px 的 `<slug>-NN-sm.webp` 供手机端内联显示（点击放大仍用 2000px 原片）；并把文章首行 `![标题](.../<slug>.png)` 替换为 6 行 `![标题（1/6）](.../<slug>-01.webp)` 等。原 PNG 保留不动（供分享卡片 image 字段使用）。
- 切片后文章里应出现 6 行（或脚本输出的片数）`/images/lessons/.../<slug>-NN.webp` 引用；未出现则说明切片失败，按失败处理并在报告中写明。
- **切片不得全部堆在文章开头**（2026-12-26 起）：按「正文讲到相关内容再点图」就近插入——
  - 第 1 片（总览）放「知识地图」节下；没有该节则放在「本课图解（点击可放大）」提示行之后。
  - 其余片按图解块顺序插入正文对应小节标题（`## `）之后；内容对不上时按顺序均匀分布到正文内容小节（跳过学习目标/知识地图/重点回顾/课后练习/下一课预告/作业/自测/文件清单等元信息节）。
  - 每张切片单独成段，紧跟对应 `## ` 标题空一行插入。
- **切片内容重排原则**（2026-12-26 起，面向 iPhone 竖屏）：
  - 顶部多块横排卡片 + 下方仅占半幅的文字 → 改为双栏或竖排堆叠，消除右侧大留白，再等比放大内容；
  - 色柱右侧的「数字+秒」等独立数字 → 加高色柱、把数字改为白色放进色柱内右对齐，缩短色柱后等比放大；
  - 若放大后正文行超出卡片高度，**优先缩小行间距**（不低于 12px 等效间距），不截断文字、不缩小字号。
- 源码打包下载（`data/downloads.json` + `static/downloads/py-tech-stack/`）由人工按需补充，定时任务不强制生成，避免出错。

## 4. 提交并推送上线

在 bash 中执行（必须全部成功）：

```bash
cd /d/hugo/blog
git add -A
git commit -m "post: <系列名> 第N课 <主题>"
git push origin main
```

- 推送成功后 GitHub Actions 约 60–90 秒自动构建部署。
- 用 Python/curl 轮询 `https://xingshu1990.github.io<url前缀>`（如 `https://xingshu1990.github.io/psychology/50/`），每 15 秒一次、最多 4 分钟，返回 HTTP 200 且页面包含新标题才算发布成功。
- 若 push 或部署失败：保留本地提交与文件，不重试破坏性操作（禁止 `git reset --hard` / `push --force`），在执行报告中如实写明失败原因与最后状态。

## 5. 发布检查清单（写入执行报告）

- [ ] 文章文件已写入 `D:\hugo\blog\content\posts\`（路径）
- [ ] front matter 完整（title/url/slug/date/description/categories/tags/lesson）；title 关键词在前、≤50 字、无 ASCII 单引号
- [ ] 图解 PNG 已复制到 `static/images/lessons/` 且正文引用路径一致
- [ ] `git commit` 与 `git push origin main` 均成功（给出 commit 短哈希）
- [ ] 线上 URL 轮询返回 HTTP 200（给出 URL 与耗时）
- [ ] `README.md` 已同步更新（最新课程、系列课数、当日更新记录）

## 6. 更新 README.md（每次发布必做，与新文章同一 commit）

推送前必须更新 `D:\hugo\blog\README.md`。先读取原文件，只改对应位置，保留其他全部内容与格式：

1. **顶部系列条目**：
   - 系列行数 `（NN 课，...）` 改为本次文章 front matter 的 `lesson`。
   - 「最新：第 N 课 <标题>」行改为本次课程，链接改为线上 URL `https://xingshu1990.github.io<url前缀>`（如 `https://xingshu1990.github.io/psychology/61/`）。
   - 「系列目录」链接保持不变。
2. **「每日更新记录」表格**：
   - 日期取 front matter `date` 的 `YYYY-MM-DD`。
   - 表内已有该日期行：在对应系列单元格末尾追加 `第N课 <主题>`，与已有内容用中文分号 `；` 分隔，不覆盖旧内容。
   - 表内无该日期行：在表头分隔行之后新增一行 `| YYYY-MM-DD | ... | ... | ... |`，本次系列填 `第N课 <主题>`，另两列填 `无新增`。
   - 保留所有历史日期行，按日期从新到旧排列。
3. `<主题>` 取文章 `title` 去掉 `｜第N课` 后缀；课号、标题必须与本次 front matter 一致。
4. 自检：无重复日期行、三列齐全、最新链接与 url 一致，再执行第 4 节 `git add -A && git commit && git push origin main`（README、文章、图解在同一 commit）。
5. 执行报告「博客发布」小节追加：README.md 更新结果（系列、课号、日期行）。
