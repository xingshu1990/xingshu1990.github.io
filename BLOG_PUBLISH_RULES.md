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
title: "第N课｜主题"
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
- `title` 用 `第N课｜主题` 格式，与现有文章一致；`lesson` 必须为纯整数（排序依赖它）。
- `description` 里不要出现 `---`，否则会截断 front matter。
- 正文首行放图解引用，图片文件需先复制到 `static/images/lessons/<系列目录>/<slug>.png`。
- 保留课程 Markdown 的所有围栏代码块闭合完整；行内代码/公式原样保留。
- 不要包含文末 `seo-internal-links`、`code-downloads` 等博客自动追加模块。

## 3. 复制图解与（可选）源码

- 把本次生成的 `第NN课_主题_图解.png` 复制为 `D:\hugo\blog\static\images\lessons\<系列目录>\<slug>.png`（如 `psychology/50.png`）。若文件名已存在，不得覆盖。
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
- [ ] front matter 完整（title/url/slug/date/description/categories/tags/lesson）
- [ ] 图解 PNG 已复制到 `static/images/lessons/` 且正文引用路径一致
- [ ] `git commit` 与 `git push origin main` 均成功（给出 commit 短哈希）
- [ ] 线上 URL 轮询返回 HTTP 200（给出 URL 与耗时）
