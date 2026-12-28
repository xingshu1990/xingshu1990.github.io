---
title: "重复文件检测：哈希查重与倒排索引搜索｜第53课"
url: "/python-algorithm/53/"
slug: "53"
date: 2026-12-29T00:11:34+08:00
description: "第五阶段第3课重复文件检测实战：用64KB分块SHA-256与大小分桶查完全重复、SimHash与Jaccard筛相似文案、倒排索引加速检索，附工程源码。"
categories:
  - Python算法
tags:
  - 重复文件检测
  - Python哈希
  - 倒排索引
  - 综合实战
lesson: 53
seo:
  images:
    - "/images/lessons/python-algorithm/53-01.webp"
---

![第53课 文本搜索与重复数据检测工具 概念图解（1/6）](/images/lessons/python-algorithm/53-01.webp)

重复文件检测 是通过比对文件字节大小、分块哈希摘要与物理 inode 编号，找出内容完全相同的冗余副本并测算可释放磁盘空间的工程过程。

> **本课定位**：第五阶段 · 综合实战项目第 3 课（总第 53 课）。前置已学：第 09 课文件操作、第 10 课异常处理、第 11 课模块与包、第 21 课哈希表与字典、第 41 课字符串匹配、第 43—45 课性能与内存测量、第 48 课流式处理、第 50 课项目交付六环、第 51 课目录剪枝与编码容错、第 52 课日志流式聚合。全程只用 Python 标准库，被检测的原始文件**只读不改、绝不自动删除**。
> **项目位置**：多模块工程包在 `dup_search_tool` 工程包（完整模块源码见本页底部下载卡片工程包）（另附 `第53课_dup_search_tool_工程包.zip`）；主教学脚本在 `第53课_文本搜索与重复数据检测工具.py`（本页底部下载卡片可下载）；运行产物（3 份 CSV 明细 + 1 份 Markdown 报告）自动生成在 第53课_重复检测与搜索输出目录（随程序自动创建）。

---

## 一、本课学习目标

学完本课，你应该能做到（先学会、再独立做练习验证，本课结束默认状态为「已学习、待练习验证」）：

1. 解释为什么**文件名字相同或大小相同不能证明内容重复**，说清哈希函数的「雪崩效应」与 MD5（128 位）和 SHA-256（256 位）摘要长度的区别。
2. 写出 **64KB 分块循环读文件算 SHA-256** 的标准代码，知道为什么「只哈希首块」会把尾部不同的文件误判成完全重复，并能用 Python 3.11+ 官方接口 `hashlib.file_digest` 交叉验证。
3. 用**文件字节大小分桶**先做预筛（大小独一无二的文件不可能有完全副本，直接免哈希），并用 `(st_dev, st_ino)` 识别**硬链接**，算准真正多占磁盘的物理副本数与理论可释放空间。
4. 解释为什么「改几个字」SHA-256 就失效，掌握文本**规范化 → 字符 k-shingle → Jaccard 相似度精判**，并用 **SimHash 64 位指纹 + 海明距离**做两阶段粗筛降负。
5. 说明为什么持久化指纹**绝不能用 Python 内置 `hash()`**（受 `PYTHONHASHSEED` 随机盐影响、换进程就变），改用 `hashlib` / `blake2b` 稳定哈希。
6. 理解**倒排索引**（词项 → 位置列表）的内部结构，用中文重叠二字词与相对列偏移实现短语匹配，通过「索引粗筛候选行 + 原文行精确验证」保证结果与暴力扫描零误差，并用实测看清「低频词快 400 多倍、高频词只快 1 倍多」的词频影响。

## 二、本课知识地图

| 模块 | 解决什么问题 | 核心工具与算法 | 一句话记忆 |
|---|---|---|---|
| 完全查重 `scanner.py` | 哪些文件一字不差、是真多占磁盘还是硬链接？ | `st_size` 分桶、`hashlib.sha256` 64KB 分块、`st_ino` | 先比大小，再算全哈希，最后对 inode |
| 相似文案 `similar.py` | 改了几字或换了编码的文案怎么找出来？ | 规范化、k-shingle、Jaccard、SimHash 海明粗筛 | 哈希抓完全，Jaccard 抓相似，粗筛少精算 |
| 内容检索 `indexer.py` | 一句话藏在哪份文件哪一行？怎样少扫无关文件？ | 中文重叠二字词、倒排 posting 表、候选行回原文精验 | 索引只给线索，原文最终拍板 |
| 安全导出 `exporter.py` | 结果给店长/运营看，不乱码、不被 Excel 当公式执行 | `utf-8-sig`、`newline=""`、`safe_cell` | 带 BOM，见到 `=+-@` 先加单引号 |
| 流水线 `main.py` | 怎样串起检测且不把上次报告再搜一遍？ | `run_pipeline`、输出目录绝对路径自排除 | 输出目录永不做输入 |

做好重复文件检测的前提是先把目录剪枝、输出自排除和多编码读取做扎实，这部分地基可以直接回看[第 51 课重复文件批量检索工具](/python-algorithm/51/)的实现；而按规则定位子串与分词的基础，来自[第 41 课字符串匹配算法](/python-algorithm/41/)。

## 三、生活化引入与需求规格（SRS）

### 生活化场景：品牌共享盘里的「孪生文件」与「改版文案」

品牌部做完春季「草莓奶盖」活动后，设计、店长群和网盘备份各存了一份海报文案。几个月后共享盘里出现了这样的混乱：

- `海报_春季奶茶.md`、`海报备份_改名.md`、`海报再备份.txt` 内容一字不差，但文件名和目录都不同——看文件名根本看不出是同一个文件；
- 更隐蔽的是同事做的一个「硬链接」`海报_硬链接副本.md`：它在文件夹里看着也是一个文件，但操作系统底层跟原文件共用同一份磁盘数据，**并没有多占空间**；
- 还有两份微调版：一份把「第二杯半价」改成「第二杯八折」，另一份改成 GBK 编码后把「领优惠券」改成「领五元券」。因为只改了几个字，它们的 SHA-256 跟原稿**天差地别**，完全重复检测一个也抓不到它们，但人眼一看就知道是「同款改稿」；
- 老板突然问：「含『草莓奶盖』且同一行提到『退款』的文档有哪些？」几千个文件总不能逐个打开搜。

这套工具就像一位**戴白手套、绝不乱丢东西的仓库盘点员**：先按箱子尺寸粗分，再给同尺寸的箱子称「内容指纹」，标出真正占了两份仓库面积的箱子；接着挑出「包装改了两个字但内容几乎一样」的货品清单；最后做一本「词语 → 货架位置」的索引卡，查词先查卡片、只去卡片指出的那几排货架核对原文。

### 半页纸需求规格（SRS，承接第 50 课交付六环）

| 项目 | 本课约定口径（所有模块统一遵守） |
|---|---|
| 扫描范围与白名单 | `os.walk` 原地剪掉 `.git`、`__pycache__` 等目录；只统计 `.txt/.md/.csv/.json/.log`（文本）与 `.bin`（二进制测试）；`out_dir` 绝对路径自排除 |
| 两道漏斗守恒 | ① `walk_files = skipped_ext + skipped_size + candidates`；② `candidates = 可解码文本数 + 解码失败数 + 非文本扩展名跳过数` |
| 完全重复口径 | 先按 `st_size` 分桶，仅桶内文件数 >= 2 才计算 64KB 分块 SHA-256；同一哈希组内按 `(st_dev, st_ino)` 去重后 **不同 inode 数 >= 2** 才算重复副本组 |
| 可释放空间公式 | `每组可释放 = size × (不同 inode 数 - 1)`，总计求和；**只测算报告，绝不执行删除或移动** |
| 文本解码 | 二进制读全文后先试 `utf-8-sig`（兼容 BOM 与普通 UTF-8），失败试 `gbk`，仍失败返回 `None` 进失败桶，禁用 `errors="ignore"` |
| 相似文本口径 | 规范化（去非中英文数字字符、转小写）后取 `k=5` 字符 shingle；SimHash 海明距离 <= `12` 进入精算，精确 Jaccard >= `0.80` 确认相似 |
| 检索口径 | 多关键词**同行 AND**；中文用重叠二字词（bigram）按相对列偏移匹配，英文按整词；单汉字自动扩展含该字的二字词项；候选行必须回原文 `kw in line` 验证 |
| 导出与测试 | CSV 带 `utf-8-sig` BOM、`newline=""`、`safe_cell` 防公式注入；测试全部在 `tempfile` 临时目录隔离运行 |

## 四、重复文件检测核心原理（一）：哈希指纹与雪崩效应

### 1. 什么是「哈希指纹」和「雪崩效应」

- **哈希指纹（消息摘要）**：把任意长度的文件字节流喂给哈希函数，算出一串**固定长度**的十六进制字符（例如 SHA-256 永远是 64 个字符，代表 256 位二进制）。它解决的问题是「不用把两份 100MB 的文件逐字节摆在一起比，只要比两串 64 位指纹」。
- **雪崩效应（Avalanche Effect）**：输入只改动 **1 个比特/字节**，输出的摘要大约有一半比特位发生变化。本课实测把 `草莓奶盖，第二杯半价！` 末尾的全角叹号改成半角问号（仅差少量字节），SHA-256 的 256 个比特位里有 **136 位**翻转。所以「改几个字看哈希像不像」完全不可行——哈希只认「完全相同」。
- **MD5 vs SHA-256**：
  - MD5 摘要 128 位（32 个十六进制字符），速度略快，但官方文档已明确提示存在已知的构造碰撞弱点，**不能用于防恶意篡改的安全场景**；非对抗内部快指纹可用。
  - SHA-256 摘要 256 位（64 个十六进制字符），抗碰撞强度远高于 MD5，本课**完全重复判定一律用 SHA-256**。顺带说明：数学上哈希碰撞理论上仍存在，但 SHA-256 自然碰撞概率极低（约 `2^-128` 量级生日界），日常工程把「SHA-256 相同 + 文件大小相同」作为完全重复判据已是行业标准做法；若涉及极高价值法律证据，可对重复组再逐字节二次比对。

### 2. 为什么一定要「64KB 分块」而不是 `read()` 整读？

`f.read()` 不带参数会把整个文件一口气读进内存——遇到 10GB 的压缩包或视频素材，Python 进程会被操作系统直接杀掉（OOM）。分块哈希每次只向操作系统申请读 `64 * 1024 = 65536` 字节进一个小缓冲区，算完 `h.update(chunk)` 就丢掉上一块继续读下一块：

```python
import hashlib

def hash_file(path, chunk_size=65536):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)   # 每次最多读 64KB 字节
            if not chunk:                # 读到文件末尾 EOF，chunk 为空字节串
                break
            h.update(chunk)              # 把这一块「倒进」哈希搅拌机
    return h.hexdigest()                 # 所有块都搅完后一次性输出最终摘要
```

实测 16MB+ 文件：整文件 `f.read()` 再哈希的内存峰值是 **16,786,205 B（约 16 MB）**，而 64KB 分块流式哈希峰值只有 **140,542 B（约 0.14 MB）**，省内存约 **119.4 倍**，两种算法得出的摘要完全一致。

## 五、重复文件检测核心原理（二）：大小分桶与硬链接识别

![第53课 文本搜索与重复数据检测工具 概念图解（2/6）](/images/lessons/python-algorithm/53-02.webp)

### 1. 大小分桶：不花一分钱 I/O 就能确定的「不可能重复」

如果两个文件内容完全相同，它们的字节长度**必然相等**。反过来，如果一个 333 字节的文件在整个目录里找不到第二个 333 字节的文件，那它**百分之百没有完全重复副本**，连打开哈希都不用！

因此第一级漏斗是 `dict` 按 `st_size` 分组：桶里只有 1 个文件 → 直接归入「唯一大小免哈希」；桶里文件数 >= 2 → 才进入第二级 SHA-256 分块哈希。注意：同大小**不代表**同内容（例如两张像素尺寸相同的图、两份同长度配置文本），大小分桶只是「免检通行证」，最终判重仍看 SHA-256。

本课沙箱 15 个候选文件里，大小预筛直接免掉了 **5 个**文件的哈希（全是 `unique_big_200k.bin` 等大小独特的文件），实际哈希字节从 **502,422 B** 降到 **301,975 B**，少读了 **200,447 B**。

### 2. 硬链接（Hard Link）：为什么 4 个路径只有 3 份物理数据？

Windows NTFS 与 Linux 都支持「硬链接」：给磁盘上已有的同一份数据**多起一个文件名**。你可以把它想成「同一间房子挂了两块门牌号」——房间里只有一套家具，不是两套。

操作系统给每个物理文件分配两个标识：
- `st_dev`：设备号（哪块磁盘分区）；
- `st_ino`：文件序号（inode 号，分区内唯一标识这份物理数据）。

判断两个路径是否指向同一份物理数据，用 `(st_dev, st_ino)` 是否相等（或标准库 `os.path.samefile(a, b)`）。Windows 下可用 `os.link(src, dst)` 创建硬链接实测。

| 类型 | 本课沙箱例子 | 路径数 | 不同物理 inode 数 | 单份大小 | 真实多占磁盘（理论可释放） |
|---|---|---|---|---|---|
| 普通复制 vs 硬链接混合 | 海报组 4 个路径（1 对硬链接 + 2 份真实复制） | 4 | 3 | 335 B | `335 × (3-1) = 670 B` |
| 纯真实复制 | 备忘文本 `notes_a` / `notes_b` / `=活动预算.txt` | 3 | 3 | 100 B | `100 × (3-1) = 200 B` |
| 大二进制完全副本 | `logo_a.bin` 与 `子目录A/logo_copy.bin`（跨 3 个 64KB 块） | 2 | 2 | 150,000 B | `150000 × (2-1) = 150000 B` |

如果不懂硬链接、只按「路径数 - 1」去算，海报组会误报成 `335 × (4-1) = 1005 B` 可释放——多算了 335 B！所以公式里用的必须是**不同 inode 数 - 1**，并单独在报告里列出硬链接簇供人查看。

### 3. 核心源码（取自工程包 `scanner.py` 磁盘文件，未手抄）

```python
def hash_file(path, algo="sha256", chunk_size=CHUNK_SIZE, max_bytes=None):
    """分块读取文件算哈希（默认 SHA-256），max_bytes 仅用于教学演示「只读首块」错误。"""
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须为正整数")
    h = hashlib.new(algo)
    read_total = 0
    with open(path, "rb") as f:
        while True:
            want = chunk_size
            if max_bytes is not None:
                remain = max_bytes - read_total
                if remain <= 0:
                    break
                want = min(want, remain)
            chunk = f.read(want)
            if not chunk:  # EOF：文件读完了
                break
            h.update(chunk)
            read_total += len(chunk)
    return h.hexdigest()

def find_exact_duplicates(candidates, algo="sha256", chunk_size=CHUNK_SIZE):
    """两级完全重复检测：先按文件字节大小分桶，再对同大小桶内文件做分块哈希。

    数学依据：内容完全相同的文件字节长度必然相等；大小独一无二的文件不可能有完全副本。
    硬链接识别：不同路径若 `(st_dev, st_ino)` 相同，指向磁盘上同一份数据，不重复占用物理空间。
    """
    by_size = defaultdict(list)
    for c in candidates:
        by_size[c["size"]].append(c)

    hashed = []
    unique_size_files = []
    for size, group in by_size.items():
        if len(group) >= 2:
            hashed.extend(group)
        else:
            unique_size_files.extend(group)

    by_digest = defaultdict(list)
    for item in hashed:
        dg = hash_file(item["path"], algo=algo, chunk_size=chunk_size)
        row = dict(item)
        row["digest"] = dg
        by_digest[dg].append(row)

    # 硬链接簇：同一 (dev, ino) 对应多个路径
    inode_map = defaultdict(list)
    for item in hashed:
        inode_map[(item["dev"], item["ino"])].append(item["rel"])
    hardlink_clusters = sorted(
        sorted(v) for v in inode_map.values() if len(v) > 1
    )

    # 只有「不同 inode 数量 >= 2」的哈希组才是真实多占了磁盘的完全重复副本
    dup_groups = []
    for dg, rows in by_digest.items():
        distinct_inodes = {(r["dev"], r["ino"]) for r in rows}
        if len(distinct_inodes) >= 2:
            rows_sorted = sorted(rows, key=lambda r: r["rel"])
            dup_groups.append({
                "digest": dg,
                "size": rows_sorted[0]["size"],
                "files": rows_sorted,
                "inode_count": len(distinct_inodes),
            })
    dup_groups.sort(key=lambda g: (-g["size"] * (g["inode_count"] - 1), g["digest"]))

    # 若每组只保留 1 份物理副本，理论上可释放的字节（仅测算，绝不执行删除）
    reclaimable = sum(g["size"] * (g["inode_count"] - 1) for g in dup_groups)

    return {
        "algo": algo,
        "hashed_files": len(hashed),
        "hashed_bytes": sum(c["size"] for c in hashed),
        "naive_hash_bytes": sum(c["size"] for c in candidates),
        "unique_size_skipped_files": len(unique_size_files),
        "unique_size_skipped_bytes": sum(c["size"] for c in unique_size_files),
        "hardlink_clusters": hardlink_clusters,
        "dup_groups": dup_groups,
        "reclaimable_bytes": reclaimable,
    }
```

## 六、重复文件检测进阶：相似文案 Jaccard 与 SimHash 指纹

![第53课 文本搜索与重复数据检测工具 概念图解（3/6）](/images/lessons/python-algorithm/53-03.webp)

### 1. 从生活场景理解：怎样判断两篇文案「差不多是同一篇」

SHA-256 对「改一个字」零容忍，但店长合并海报文案时需要的是「找出八九成相似、可能是同一稿改了改日期的文件」。我们分三步把文字变成可比较的数学集合：

1. **规范化（Normalize）**：把空格、换行、标点全部删掉，英文转小写，只保留汉字与数字字母。为什么？因为「第二杯半价！」和「第二杯半价。」在业务上根本没改内容，如果标点不一样就算不相似，会误杀大量正常排版差异。
2. **切 k-shingle（字符 k 元片段）**：把规范化后的长字符串像「盖章」一样，从左往右每次滑动 1 个字，截取长度为 `k`（本课 `k=5`）的小片段放进 `set` 去重。例如规范化串长 `L=110` 且无重复时，约有 `L - 5 + 1` 个 5 字小片段。
3. **算 Jaccard 相似度**：两个 shingle 集合 A 和 B 的相似度 = **交集个数 ÷ 并集个数**（`|A ∩ B| / |A ∪ B|`）。范围在 `0.0 ~ 1.0`：完全同文为 1.0，毫无共同片段为 0.0。改几个字只会影响落在改动位置附近的少数几个 5 字片段，大部分片段原封不动，所以 Jaccard 依然很高（本课两份微调版实测都是 **0.8929**）。

约定边界：两个空集合时本课定义 `jaccard = 0.0`（不让两份空文件在相似表里互相配对）；长度不足 `k` 的非空短文本退化为一整个字符串当单个元素（如 `"茶"` → `{"茶"}`）。

### 2. 为什么要加一道 SimHash 粗筛？

一个目录如果有 `N` 份文本，两两比较的对数是 `N × (N - 1) / 2`（O(N²) 增长）。N=1000 就是 499,500 对，每一对都做集合交集并集很费 CPU。

**SimHash（局部敏感哈希）** 的作用是给每篇文本压出一个 **64 位整数指纹**，让「内容相近的文本指纹也接近」：
- 把每个 shingle 用 `blake2b` 哈希成 64 位整数；
- 对每一位（第 0~63 位）「投票」：这一位是 1 就加 1 票，是 0 就减 1 票；最后票数 >= 0 的位在指纹里置 1，其余置 0；
- **海明距离（Hamming Distance）**：两个指纹做按位异或 `h1 ^ h2`，再数结果二进制里有多少个 `1`（Python 3.8+ 用 `.bit_count()`，无需循环数）。海明距离越小，两篇文本越接近。

我们设粗筛规则「海明距离 <= 12 才进入精确 Jaccard 精算」。本课沙箱 55 个候选文本对中，SimHash 粗筛直接跳过了 **37 对**，只做 **18 次**精确 Jaccard（省了 **67.3%** 的精算次数），最后确认 17 对（其中 9 对是 Jaccard=1.0 的完全同文对，真正新增的微调相似对有 **8 对**），与全量暴力 Jaccard 基准对拍**漏检 0 对**。

> **工程诚实声明（重要）**：SimHash 海明距离初筛在数学上属于**概率性粗筛**，不像「大小不同必不同内容」那样有 100% 保证——理论上存在两篇 Jaccard 刚好压线 0.80 但海明距离大于 12 的极端样本。本课在演示沙箱上用暴力基准 `naive_similar_pairs` 验证了「漏检 0 对」；如果你的业务要求**召回率绝对 100% 一篇都不能漏**，应关闭粗筛（`use_prefilter=False`）直接全量 Jaccard，或改用带数学概率保证的 LSH 分带策略并实测召回率。

### 3. 为什么指纹必须用 `blake2b`/`hashlib`，绝不能用内置 `hash()`？

Python 出于安全防哈希洪水攻击（Hash-flooding DoS）的考虑，默认给字符串的内置 `hash()` 加了一个**每次启动进程随机生成**的盐（由环境变量 `PYTHONHASHSEED` 控制，默认是 `random`）。结果是：

- 在同一个 Python 进程里 `hash("草莓奶盖活动")` 两次相等；
- **退出程序明天再运行一次，同一个字符串算出来的整数完全变了**！

如果把内置 `hash()` 的值存进数据库或指纹文件里当「跨天查重指纹」，第二天所有历史指纹全部对不上账，而且**程序不会报任何错**（静默错误）。第 6 段我们会用 `PYTHONHASHSEED=1` 和 `PYTHONHASHSEED=2` 启动两个真实子进程实测这个现象。正确做法是使用 `hashlib.sha256`、`hashlib.md5(usedforsecurity=False)` 或 `hashlib.blake2b(..., digest_size=8)`——它们的输出只由输入字节决定，永久稳定。

### 4. 核心源码（取自工程包 `similar.py` 磁盘文件）

```python
def normalize_text(text):
    """去掉标点、空格、换行并转小写：排版差异不改变文案内容指纹。"""
    return KEEP_RE.sub("", text.lower())

def shingles(text, k=5):
    """字符级 k-shingle：把规范化文本切成所有连续的 k 字片段集合（去重）。"""
    s = normalize_text(text)
    if not s:
        return set()
    if len(s) < k:
        return {s}
    return {s[i:i + k] for i in range(len(s) - k + 1)}

def jaccard(a_set, b_set):
    """Jaccard 相似度 = 交集大小 / 并集大小；两集合皆空时按约定返回 0.0（防空文本互配）。"""
    if not a_set and not b_set:
        return 0.0
    union = len(a_set | b_set)
    return len(a_set & b_set) / union if union else 0.0

def simhash64(shingle_set):
    """SimHash 64 位指纹：每个片段哈希后按位投票（正票加 1，负票减 1），得正数置位 1。

    注意：不用内置 hash()，而用 blake2b——内置 hash() 默认带 PYTHONHASHSEED 随机盐，
    换个进程数值就变，不能存进指纹库跨天比对。
    """
    weights = [0] * 64
    for sh in shingle_set:
        hv = int.from_bytes(
            hashlib.blake2b(sh.encode("utf-8"), digest_size=8).digest(), "big"
        )
        for b in range(64):
            weights[b] += 1 if (hv >> b) & 1 else -1
    out = 0
    for b in range(64):
        if weights[b] >= 0:
            out |= (1 << b)
    return out

def hamming(h1, h2):
    """海明距离：两个二进制整数按位异或后，不同的位数个数（Python 3.8+ bit_count）。"""
    return (h1 ^ h2).bit_count()
```

## 七、配合重复文件检测的全文倒排索引原理

![第53课 文本搜索与重复数据检测工具 概念图解（4/6）](/images/lessons/python-algorithm/53-04.webp)

### 1. 正排 vs 倒排：像书的目录还是像书末的索引？

- **正排扫描（暴力法）**：像从头翻一本 300 页的书找「草莓奶盖」——每一页每一行都要看一遍，复杂度 O(总行数 × 每行长度)。
- **倒排索引（Inverted Index）**：像书末的「关键词索引页」——直接查「草莓」两个字后面印着「第 3 页第 12 列、第 7 页第 12 列……」。程序里这个数据结构就是一个字典 `dict`：**键是词项（token），值是一个列表，里面装着 `(文档编号, 行号, 列号)`**。这个列表就叫 **posting list（倒排记录表）**。

例如本课沙箱里词项 `'草莓'` 的前 3 条倒排记录是 `[(0, 1, 12), (1, 1, 12), (2, 1, 12)]`：表示第 0、1、2 号文档的第 1 行第 12 列都出现了「草莓」。

### 2. 中文没有空格怎么办？——重叠二字词（bigram）

英文单词之间有空格，按空格切就行；中文一句话连着写（如 `草莓奶盖`），直接按固定长度 2 字硬切（`草莓` `奶盖`）会丢掉跨边界的词。本课采用**重叠二字词**：从左往右每次只滑 1 个字切 2 字，所以 `草莓奶盖` 切成 `['草莓', '莓奶', '奶盖']`，对应的起始列偏移是 `0、1、2`（相邻两字之间只差 **1** 个字符位置！）。

> 这里有个真实踩坑点（本课开发时单元测试当场抓出）：如果按「上一个词长度 2」去推下一个词列号（`col + 2`），就会把 `'莓奶'` 的位置算成 `c+2` 而实际在 `c+1`，导致短语查询返回空！正确做法是对**查询词串本身也调同一个分词函数** `tokenize_line(keyword)`，拿到每个分词在查询串里的列偏移 `kw_offsets`（如 `[0, 1, 2]`），拿候选首词的列号加上相对偏移去精确匹配后续词的位置集合。

### 3. 「索引粗筛 + 原文精验」两阶段查询为什么缺一不可？

1. **索引粗筛**：把每个关键词在索引里对应的候选行 `(doc_idx, line_no)` 找出来，多关键词取集合交集（实现同行 AND）。
2. **原文精验**：只对这些候选行，回到原始文本列表里做真正的 Python 子串判断 `kw in text_line`。这样做有两个巨大好处：
   - **零误报**：倒排词项匹配即使遇到重叠边界或标点分隔，原文 `in` 判断也会把不符的行过滤掉，保证最终结果与暴力逐行 `kw in line` **100% 完全一致**（本课已用 `assert` 逐组对拍验证）；
   - **支持任意关键词与单字兜底**：如果有人只搜 1 个汉字 `'奶'`，二字词索引里并没有 `'奶'` 这个独立词项（它藏在 `'奶盖'`、`'奶香'` 里），单字兜底逻辑会把**所有包含 `'奶'` 的二字词项**的倒排列表都拉进候选，再靠原文 `'奶' in line` 精筛，一个也不漏。不存在的词用 `index.get(term, [])` 安全返回 `[]`，绝不抛 KeyError。

### 4. 核心源码（取自工程包 `indexer.py` 磁盘文件）

```python
def tokenize_line(line):
    """把一行文字切成 [(token, col_in_line)]，col_in_line 为 0 起始字符下标。

    - 连续英文/数字作为 1 个整词（如 `order2026`）；
    - 连续汉字做重叠二字词 bigram：`草莓奶盖` -> 草莓(0) 莓奶(1) 奶盖(2)；
    - 孤立单字（连续汉字段长度 1）保留单字 token。
    """
    out = []
    for m in TOKEN_SPLIT.finditer(line):
        seg = m.group(0)
        start = m.start()
        if "\u4e00" <= seg[0] <= "\u9fff":
            if len(seg) == 1:
                out.append((seg, start))
            else:
                for k in range(len(seg) - 1):
                    out.append((seg[k:k + 2], start + k))
        else:
            out.append((seg.lower(), start))
    return out

def build_index(doc_lines):
    """doc_lines: List[List[str]]，每个元素是一份文档按行拆好的文本（不含换行符）。

    倒排表结构：`token -> [(doc_idx, line_no, col_no), ...]`
    因为文档按固定顺序、行号从小到大扫描，倒排列表天然按文档与位置升序排列。
    """
    index = {}
    total_postings = 0
    for doc_idx, lines in enumerate(doc_lines):
        for line_idx, line in enumerate(lines):
            line_no = line_idx + 1
            for tok, col0 in tokenize_line(line):
                index.setdefault(tok, []).append((doc_idx, line_no, col0 + 1))
                total_postings += 1
    return {
        "index": index,
        "doc_count": len(doc_lines),
        "total_postings": total_postings,
        "term_count": len(index),
    }

def _phrase_candidate_lines(index, kw_tokens, kw_offsets):
    """找出一行内按查询相对列偏移 kw_offsets 精确连续出现的 (doc_idx, line_no)。

    注意：中文重叠二字词的列步长是 1（草莓列 c、莓奶列 c+1），不是词长 2；用查询串内各词
    相对首词的字符偏移（kw_offsets）判断相邻，对中英文与混合短语都准确。
    """
    if not kw_tokens:
        return set()
    first = kw_tokens[0]
    # 首词项在 index 中不存在时绝不能硬取 index[first]（会 KeyError）
    postings0 = index.get(first, [])
    if not postings0:
        return set()

    # 把每个词项的 (doc_idx, line_no, col_no) 转成集合，方便 O(1) 判断目标列上有没有
    pos_sets = [set(index.get(t, [])) for t in kw_tokens]
    hit_lines = set()
    for doc_idx, line_no, col in postings0:
        base_col = col - kw_offsets[0]
        ok = True
        for pos_idx in range(1, len(kw_tokens)):
            target_col = base_col + kw_offsets[pos_idx]
            if (doc_idx, line_no, target_col) not in pos_sets[pos_idx]:
                ok = False
                break
        if ok:
            hit_lines.add((doc_idx, line_no))
    return hit_lines

def search_lines(index, doc_lines, keywords):
    """两阶段精确查询：索引粗筛候选 (doc_idx, line_no) -> 回原文行精确子串验证，返回三元组明细。"""
    kws = [k for k in keywords if k and k.strip()]
    if not kws:
        return []
    # 每个关键词先粗筛；再把多关键词候选行取交集
    per_kw_cand = []
    for kw in kws:
        per_kw_cand.append(set(search_term(index, kw)))
    target_lines = set.intersection(*per_kw_cand)

    results = []
    for doc_idx, line_no in sorted(target_lines):
        text_line = doc_lines[doc_idx][line_no - 1]
        if all(kw in text_line for kw in kws):
            # 记录第一个关键词首次出现的 1 起始列号，方便报告定位
            first_col = text_line.index(kws[0]) + 1
            results.append((doc_idx, line_no, first_col, text_line.strip()[:60]))
    return results
```

## 八、重复文件检测完整 Python 实现与工程结构

本课提供**双形态代码**（与第 51、52 课工程实战标准一致）：

1. **自包含教学主脚本**：`第53课_文本搜索与重复数据检测工具.py`（本页底部下载卡片可下载）（单文件 6 段，不依赖工程包内部函数即可完成全部演示与三错误实测，任意目录下 `python 文件名.py` 都能跑）。
2. **多模块工程包**：`dup_search_tool` 工程包（完整模块源码见本页底部下载卡片工程包）

| 文件 | 职责 | 关键公开函数 |
|---|---|---|
| `__init__.py` | 包说明与只读安全声明 | `__version__` |
| `scanner.py` | 目录剪枝、大小分桶、分块哈希、硬链接与完全重复 | `scan_files`、`hash_file`、`find_exact_duplicates` |
| `similar.py` | 编码回退、k-shingle、Jaccard、SimHash 两阶段相似 | `decode_text`、`find_similar_pairs`、`naive_similar_pairs` |
| `indexer.py` | 分词、倒排索引、短语与多词同行 AND 检索、暴力基准 | `build_index`、`search_term`、`search_lines`、`brute_force_lines` |
| `exporter.py` | CSV（BOM/防公式注入）与 Markdown 报告导出 | `safe_cell`、`write_csv`、`export_all` |
| `main.py` | 流水线编排与跨模块对账 | `run_pipeline` |
| `test_dup_search.py` | 10 个隔离 `unittest` 用例 | `TestDupSearchTool` |

流水线核心函数 `run_pipeline` 的真实源码（取自 `main.py`）：

```python
def run_pipeline(root, out_dir, queries=(("草莓奶盖",), ("海报", "退款")),
                 jaccard_threshold=0.80, simhash_max_dist=12):
    """执行完整只读检测流水线。

    out_dir 会被显式排除在被扫描目录之外（即使放在 root 内部也不会自我污染）。
    """
    out_abs = os.path.abspath(out_dir)
    scan_info = scan_files(root, extra_exclude_abs=(out_abs,))
    cands = scan_info["candidates"]

    exact_res = find_exact_duplicates(cands)

    text_files = [c for c in cands if c["ext"] in TEXT_EXTS]
    skipped_non_text = len(cands) - len(text_files)
    text_docs = []
    decode_fail = []
    for c in text_files:
        txt = decode_text(c["path"])
        if txt is None:
            decode_fail.append(c["rel"])
        else:
            text_docs.append((c["rel"], txt))

    assert len(cands) == len(text_docs) + len(decode_fail) + skipped_non_text, "文本分类漏斗不守恒"
    text_stats = {
        "text_ok": len(text_docs),
        "decode_fail": len(decode_fail),
        "decode_fail_list": decode_fail,
        "skipped_non_text": skipped_non_text,
    }

    similar_res = find_similar_pairs(
        text_docs, k=5, simhash_max_dist=simhash_max_dist,
        jaccard_threshold=jaccard_threshold, use_prefilter=True,
    )

    doc_lines = [t.splitlines() for _, t in text_docs]
    index_info = build_index(doc_lines)
    # 供外部把 doc_idx 翻译回文件名
    rel_by_doc = [rel for rel, _ in text_docs]

    searches = {}
    for q in queries:
        kws = list(q) if isinstance(q, (tuple, list)) else [q]
        label = " + ".join(kws)
        searches[label] = search_lines(index_info["index"], doc_lines, kws)

    exported = export_all(
        out_abs, scan_info, exact_res, similar_res, text_stats,
        index_info, searches, jaccard_threshold, simhash_max_dist,
    )

    return {
        "scan": scan_info,
        "exact": exact_res,
        "text_stats": text_stats,
        "similar": similar_res,
        "index": index_info,
        "rel_by_doc": rel_by_doc,
        "searches": searches,
        "exported": exported,
    }
```

## 九、运行方法与项目文档

项目完整 13 要素文档（需求规格 SRS、数据结构选择、算法设计、源码行数清单、测试矩阵、性能分析与改进方向）随课生成，保存在：

- 课程 Markdown：本课 Markdown 课程文档
- 项目文档：随课生成的 13 要素项目文档
- 工程包压缩包：`第53课_dup_search_tool_工程包.zip`

在命令行中运行（在任意工作目录下均可运行主脚本）：

```bash
python 第53课_文本搜索与重复数据检测工具.py
```

如果你已经在 `项目工程目录` 目录下，也可以运行多模块包入口或单元测试：

```bash
python -m dup_search_tool.main
python -m unittest dup_search_tool.test_dup_search -v
```

> 注意：本课会在 演示数据沙箱目录（随程序自动创建） 下自动创建固定演示文件（包括一个 NTFS 硬链接 `os.link`）。请勿把自己的私人重要文件夹当根目录去「测试清理」——工具本身只读安全，但学习期养成只在测试目录练手的习惯。

## 十、重复文件检测与检索的性能内存取舍

设候选文件数为 `F`、需哈希的文件字节总量为 `B_hash`、文本份数为 `N`、单篇规范化后平均长度为 `L`、倒排索引总词项出现次数（postings 总数）为 `P`：

| 环节 | 时间复杂度 | 空间复杂度（额外） | 本课实测数据与解释 |
|---|---|---|---|
| 扫描与大小分桶 | O(F log F)（排序保证可复现） | O(F) | 漏斗 `16 = 1 + 0 + 15`；5 个唯一大小文件免哈希，哈希字节从 502,422 B 降到 301,975 B |
| 64KB 分块哈希 | O(B_hash)（顺序读盘） | O(1) 分块缓冲 + O(哈希表项) | 合成 60 文件大小分桶加速约 **1.59 倍**（0.01034s vs 0.00652s，单次实测波动） |
| 单文件哈希内存 | — | 流式 O(1) vs 整读 O(S)（S 为文件大小） | 16MB+ 文件峰值 16,786,205 B vs 140,542 B，省约 **119.4 倍** |
| SimHash 粗筛 | 建指纹 O(N·L)，比对 O(N²·64) | O(N) 个 64 位整数 | 55 对跳过 37 对，精算次数从 55 降到 18（省 67.3%） |
| Jaccard 精算 | O(精算对数 × L/k) | O(精算时的临时集合) | 确认 17 对（含 9 对完全同文、8 对微调 0.8929） |
| 建倒排索引 | O(全部字符量) ≈ O(P) | O(P)（词项与位置三元组） | 沙箱 11 份文档、147 个词项、662 条位置记录；4.8 万行建索引一次性约 0.419s |
| 倒排查询 vs 暴力 | 暴力 O(总行数)；倒排取决于候选 posting 长度 | O(候选行集合) | **低频词 `vip9527` 快约 417.4 倍（0.04446s vs 0.00011s）；高频双词 AND 仅快约 1.2 倍（0.04310s vs 0.03697s）** |

**为什么低频词快 417 倍，高频词只快 1.2 倍？**
暴力扫描对每一行都做 `in` 子串判断——而 `in` 在 C 语言底层（Two-Way 字符串匹配算法）执行得非常快，48,000 行也就几十毫秒。倒排索引对**低频词**只取出 30 条位置记录，几乎不扫描无关行，因此甩开暴力几百倍；但对**高频泛词组合**，候选行本身就有几百上千行，Python 层构建位置集合、做多集合求交与回原文验证的**常数开销**吃掉了算法复杂度上的优势。这再次印证第四阶段的核心教训：**Big O 描述规模增长趋势，不能直接替代真实耗时测量**；索引的价值在于「一次建索引、成千上万次查询复用」，且最适合精确长尾词/编号查询（如订单号、SKU、手机号后几位），而不是天天搜「的」「活动」这种满屏都是的高频字。

## 十一、重复文件检测运行结果（逐字核对）

![第53课 文本搜索与重复数据检测工具 概念图解（5/6）](/images/lessons/python-algorithm/53-05.webp)

以下完整输出块由构建脚本直接读取主脚本本次实跑 stdout（退出码 0）注入，未经手工改写：

```text
==============================================================================
第53课 文本搜索与重复数据检测工具（Python 标准库 · 原文件只读不改）
==============================================================================

【第 1 段】文件指纹：MD5 与 SHA-256、分块哈希与雪崩效应
MD5 摘要长度: 32 个十六进制字符（32*4=128 位） | 示例: 12afba4bf315c2d8...
SHA-256 摘要长度: 64 个十六进制字符（64*4=256 位） | 示例: 5f25592d0cdec6cb...
仅改 1 个字节标点（！→?）后，SHA-256 有 136/256 个比特位翻转（约一半，雪崩效应）
空文件（0 字节）SHA-256 = e3b0c442...b855（与已知官方测试向量一致，assert 通过）

【第 2 段】完全重复检测：大小分桶预筛 + 64KB 分块哈希 + 硬链接识别
扫描漏斗: walk_files 16 = skipped_ext 1 + skipped_size 0 + candidates 15
大小预筛：免哈希独一无二大小文件 5 个；需哈希 10 个
哈希字节量：大小预筛后 301975 B vs 全量哈希 502422 B（少读 200447 B）
完全重复组 1: 2 个路径 / 2 个物理 inode | 单份 150000 B | 可释放 150000 B
   SHA-256 前16位 5e59a7fc52cba2a4 | 文件: ['logo_a.bin', '子目录A/logo_copy.bin']
完全重复组 2: 4 个路径 / 3 个物理 inode | 单份 335 B | 可释放 670 B
   SHA-256 前16位 9f31aa00184e9d80 | 文件: ['子目录A/海报备份_改名.md', '子目录B/海报再备份.txt', '海报_春季奶茶.md', '海报_硬链接副本.md']
完全重复组 3: 3 个路径 / 3 个物理 inode | 单份 100 B | 可释放 200 B
   SHA-256 前16位 496bb4ef46712dd7 | 文件: ['=活动预算.txt', 'notes_a.txt', 'notes_b.txt']
理论可释放空间合计（保留每组 1 份物理副本，绝不自动删）：150870 B
官方 hashlib.file_digest 与自写 64KB 分块循环结果一致: True
合成 60 文件哈希实测：全量哈希 0.01034s vs 大小分桶后哈希 0.00652s（加速约 1.59 倍，单次实测有波动）

【第 3 段】相似文本检测：字符 5-shingle Jaccard 精判 + SimHash 64 位海明距离粗筛
文本分类漏斗: candidates 15 = 可解码文本 11 + 解码失败 1 ['坏字节样本.txt'] + 非文本扩展名 3
相似对总数候选 55 对：SimHash 粗筛跳过 37 对，只做 Jaccard 精算 18 次
确认相似文本对（Jaccard >= 0.80）共 17 对：其中 Jaccard=1.0 的完全同文对 9 对（已被第2段覆盖），非完全相同的微调相似对 8 对：
  子目录A/海报备份_改名.md <-> 海报_微调GBK版.txt | Jaccard=0.8929 | SimHash海明距离=3
  子目录A/海报备份_改名.md <-> 海报_微调版.txt | Jaccard=0.8929 | SimHash海明距离=5
  子目录B/海报再备份.txt <-> 海报_微调GBK版.txt | Jaccard=0.8929 | SimHash海明距离=3
  子目录B/海报再备份.txt <-> 海报_微调版.txt | Jaccard=0.8929 | SimHash海明距离=5
  海报_微调GBK版.txt <-> 海报_春季奶茶.md | Jaccard=0.8929 | SimHash海明距离=3
  海报_微调GBK版.txt <-> 海报_硬链接副本.md | Jaccard=0.8929 | SimHash海明距离=3
  海报_微调版.txt <-> 海报_春季奶茶.md | Jaccard=0.8929 | SimHash海明距离=5
  海报_微调版.txt <-> 海报_硬链接副本.md | Jaccard=0.8929 | SimHash海明距离=5
微调版与原海报 SHA-256 不同: True（字节哈希抓不到），靠 Jaccard 相似度成功抓出: True

【第 4 段】倒排索引内容检索：二字词索引粗筛 + 原文行精确验证
倒排索引规模：文档 11 份，不同词项 147 个，词条位置记录 662 条
示例分词 `tokenize('草莓奶盖')` -> ['草莓', '莓奶', '奶盖']
词项 '草莓' 的前 3 条倒排记录 (doc_idx, line_no, col_no): [(0, 1, 12), (1, 1, 12), (2, 1, 12)]
查询 草莓奶盖: 命中 10 行 -> [('=活动预算.txt', 1, 12), ('notes_a.txt', 1, 12), ('notes_b.txt', 1, 12)] ... 共10处（首尾略，完整CSV见导出）
查询 海报 + 退款: 命中 7 行 -> [('子目录A/海报备份_改名.md', 1, 6), ('子目录B/海报再备份.txt', 1, 6), ('排班表.md', 2, 3)] ... 共7处（首尾略，完整CSV见导出）
查询 奶: 命中 10 行 -> [('=活动预算.txt', 1, 14), ('notes_a.txt', 1, 14), ('notes_b.txt', 1, 14)] ... 共10处（首尾略，完整CSV见导出）
查询 不存在词xyz: 命中 0 行 -> []
一次性建立倒排索引耗时: 0.419s（词项 638 个；建一次索引可反复查，低频词倒排列表仅 30 条）
4.8 万行 [低频精确词] `vip9527`：命中 30 行且与暴力完全一致 True | 暴力 0.04446s vs 倒排 0.00011s（加速约 417.4 倍，单次实测有波动）
4.8 万行 [高频双词 AND] `草莓奶盖 + 第二杯半价`：命中 624 行且与暴力完全一致 True | 暴力 0.04310s vs 倒排 0.03697s（加速约 1.2 倍，单次实测有波动）
16MB+ 文件内存实测：整读哈希峰值 16786205 B vs 64KB 流式分块峰值 140542 B（省约 119.4 倍，哈希值一致 True）

【第 5 段】多模块工程包 run_pipeline 导出与交叉对账
交叉对账：工程包与第2-4段自包含实现的重复组/可释放字节/相似对/检索命中全部一致 True
导出文件：exact_duplicates.csv 585 B（数据行 9）| similar_text_pairs.csv 1098 B（17 行）| search_hits.csv 4210 B（27 行）| 报告 md 3081 B
CSV BOM 头检测 True | 公式注入防护单元格示例: ["'=活动预算.txt"]（safe_cell 已前置单引号）
被检测原文件未被删除修改：演示目录 walk_files 仍为 16（输出目录已被自排除）

【第 6 段】三错误隔离实测（1 崩溃 + 2 静默）与正解断言
错误1（崩溃）实测: KeyError: '榴莲披萨不存在词'（退出码非 0 级异常，整批查询中断）
错误2（静默·假重复）实测: 只哈希首64KB时两文件哈希相同=True（误判为完全重复！），读全文件哈希相同=False
正解2: 循环读到 EOF 的全文件 SHA-256 区分成功: 08035cb702ae... != b2e8f7e2eca4...
错误3（静默·指纹失效）实测: 内置 hash() 在种子1得 7615268907922404785、种子2得 -2024463318453762954（相等=False，程序不报错但跨进程对不上账）
正解3: blake2b 稳定哈希在两种子下相同=True（值 32b0a6638689c778）
边界检查通过：空目录、单文件无副本、空文件、极短文本与空关键词均安全返回不崩溃

ALL_ASSERTIONS_PASSED
```

## 十二、重复文件检测单元测试与验收

工程包 `test_dup_search.py` 共 10 个测试方法，全部用 `tempfile.TemporaryDirectory()` 在临时文件夹内自动创建测试文件、测完自动清理，不污染课程目录。重点覆盖：

1. 目录剪枝与输出目录自排除（故意把输出 CSV 放在被搜目录内的 `out_dir` 里，连跑两次确认搜到的还是同样 2 个原始文件）；
2. 大小分桶免哈希与全量暴力哈希结果对拍一致；
3. 0、1、65535、65536、65537 字节等跨 64KB 块边界文件哈希与官方 `hashlib.file_digest` 完全一致；
4. NTFS 硬链接与真实复制的 inode 计数和可释放空间对账；
5. UTF-8 BOM 剥除、GBK 中文回退与全坏字节 `None` 返回；
6. 规范化、空集合与极短文本边界；
7. 相似粗筛漏斗守恒与全量暴力 Jaccard 基准一致；
8. 倒排索引在短语、双词 AND、单汉字、不存在词、空关键词下与暴力基准 100% 相等（本条测试在本课开发时真实抓出过大 bug，见第十三章「自踩坑」）；
9. CSV BOM 字节头与 `safe_cell` 对 `=+-@` 开头的防注入单引号；
10. 完整流水线空目录安全、输出目录自排除与重复运行 CSV 字节数稳定。

实跑命令与逐字输出（退出码 0）：

```bash
python -m unittest dup_search_tool.test_dup_search -v
```

```text
test_01_scan_funnel_prune_and_output_self_exclusion (dup_search_tool.test_dup_search.TestDupSearchTool.test_01_scan_funnel_prune_and_output_self_exclusion) ... ok
test_02_size_prefilter_skips_unique_size_bytes (dup_search_tool.test_dup_search.TestDupSearchTool.test_02_size_prefilter_skips_unique_size_bytes) ... ok
test_03_chunk_boundaries_and_empty_file_match_hashlib (dup_search_tool.test_dup_search.TestDupSearchTool.test_03_chunk_boundaries_and_empty_file_match_hashlib) ... ok
test_04_hardlink_shares_inode_and_not_counted_as_extra_disk_waste (dup_search_tool.test_dup_search.TestDupSearchTool.test_04_hardlink_shares_inode_and_not_counted_as_extra_disk_waste) ... ok
test_05_decode_fallback_utf8_bom_gbk_and_bad_bytes (dup_search_tool.test_dup_search.TestDupSearchTool.test_05_decode_fallback_utf8_bom_gbk_and_bad_bytes) ... ok
test_06_normalize_shingle_jaccard_and_simhash_semantics (dup_search_tool.test_dup_search.TestDupSearchTool.test_06_normalize_shingle_jaccard_and_simhash_semantics) ... ok
test_07_similar_prefilter_conserves_conservation_and_matches_naive (dup_search_tool.test_dup_search.TestDupSearchTool.test_07_similar_prefilter_conserves_conservation_and_matches_naive) ... ok
test_08_inverted_index_equals_bruteforce_including_single_char_and_empty (dup_search_tool.test_dup_search.TestDupSearchTool.test_08_inverted_index_equals_bruteforce_including_single_char_and_empty) ... ok
test_09_csv_bom_and_safe_cell_formula_injection (dup_search_tool.test_dup_search.TestDupSearchTool.test_09_csv_bom_and_safe_cell_formula_injection) ... ok
test_10_pipeline_empty_and_repeat_run_stable (dup_search_tool.test_dup_search.TestDupSearchTool.test_10_pipeline_empty_and_repeat_run_stable) ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.084s

OK
```

## 十三、重复文件检测常见错误与解决方法

![第53课 文本搜索与重复数据检测工具 概念图解（6/6）](/images/lessons/python-algorithm/53-06.webp)

### 1. 本课三错误隔离实测（1 崩溃 + 2 静默）

- **错误 1（崩溃型）**：对倒排索引直接写 `inv['榴莲披萨不存在词']`。词项不存在时字典抛出 `KeyError: '榴莲披萨不存在词'`，整个批量查询中断。正解：`index.get(term, [])` 或先判 `if term not in index`，查询不存在的词返回 `[]`。
- **错误 2（静默型·最坑人）**：写分块哈希时图省事只算首 64KB（`f.read(65536)` 一次就返回）。实测两个文件前 64KB 全是 `'H'`，第 65,537 字节往后一个是 `'A'*8192` 一个是 `'B'*8192`——首块哈希居然 **True（相同）**，直接把不同文件误判成完全重复！若真拿去清理磁盘就会误删唯一原件。正解：`while chunk: h.update(chunk); chunk = f.read(CHUNK)` 循环到 EOF，正解全文件 SHA-256 为 `False` 成功区分。
- **错误 3（静默型·跨天翻车）**：用内置 `hash('草莓奶盖活动')` 当持久化指纹。在子进程设 `PYTHONHASHSEED=1` 得到 `7615268907922404785`，设 `PYTHONHASHSEED=2` 得到 `-2024463318453762954`——退出码都是 0，没报任何错，但两个值 `相等=False`！正解用 `blake2b` 稳定哈希，两种子下结果完全相同（`32b0a6638689c778`，assert True）。

### 2. 开发过程真实自踩坑记录（已当场修复并写入错题库）

| 踩坑 | 现象 | 根因 | 修复与预防 |
|---|---|---|---|
| 重叠二字词列偏移按词长 2 累加 | 单测 `search_lines` 查 `'草莓奶盖'` 返回 `[]`，暴力基准明明有 2 行命中 | 中文 bigram 步长是 1（`草莓`在 c，`莓奶`在 c+1），却用 `len('草莓')=2` 推下一列位置 | 改为对查询串先 `tokenize_line` 取每个分词的相对列偏移 `kw_offsets`，用 `base_col + kw_offsets[j]` 匹配 |
| 测试列表推导式解包写错层级 | `search_lines` 里写 `{dl for dl, _ in search_term(...)}` 把返回的 `(doc_idx, line_no)` 拆错 | `search_term` 返回的本来就是二元组 `(doc_idx, line_no)`，多剥一层就把行号丢了 | 改为直接 `set(search_term(index, kw))`；用「与暴力基准逐组相等」assert 做兜底 |
| 单测误把别的语料建的索引配空 `doc_lines` | 第 8 测末尾 `search_lines(idx, [], ['草莓'])` 报 `IndexError` | 传入的 `idx` 是用 3 行文档建好的索引，却配了空列表 `doc_lines`，索引与原文不配套 | 空语料边界测试改用 `build_index([])["index"]`；工程教训：索引与原文快照必须绑定生命周期 |
| `str.replace` 默认全替换拉低测试相似度 | `test_07` 期望 `base` 与 `v1` 相似，实际 Jaccard 低于 0.75 | 模板串乘了 6 遍，`replace(old, new)` 把 6 处全改了，相似度掉到阈值外 | 显式写 `replace(old, new, 1)` 只改一处；构造相似测试样本后先算一次真实 Jaccard 再定阈值 |

### 3. 其他高频错误对照表

| 坑 | 后果 | 正确做法 |
|---|---|---|
| 只比文件名或文件大小判重 | 同大小不同内容误判重复 / 改名副本漏检 | 大小只作免哈希预筛，最终看全文件 SHA-256 |
| 把 `.git` 等隐藏目录一起扫，输出 CSV 也放进被扫目录且不剪枝 | 扫进无关文件；第二次跑把上次的 CSV 报告当输入（自我污染） | `dirnames[:] = ...` 原地剪枝 + `out_dir` 绝对路径加入 `extra_exclude_abs` |
| 用文本模式默认编码 `open(p).read()` 读所有候选文件 | 遇到 GBK 或二进制文件抛 `UnicodeDecodeError` 整批崩 | 先按扩展名分文本/非文本；文本用 `utf-8-sig → gbk` 回退并保留失败桶计数 |
| 用 `hashlib.md5()` 直接做安全防篡改凭证 | 已知碰撞攻击风险 | 安全与正式查重默认 SHA-256；非对抗内部提速才考虑 MD5 且写 `usedforsecurity=False` |
| 把 `Jaccard=1.0` 的对子当成「相似检测新发现」向老板汇报 | 完全副本重复报两遍，报告虚胖 | 分开统计：`Jaccard=1.0` 归完全重复清单，重点汇报 `0.80 <= Jaccard < 1.0` 的非完全相同微调对（本课 8 对） |
| 拿到「可释放空间」后写代码自动 `os.remove` | 误删用户唯一资料，不可逆 | 本课工具只读扫描，只输出清单与测算；真实清理必须人工复核、先进回收站/隔离区 |

## 十四、实际应用场景与第三方库对照（了解）

### 1. 学完就能迁移的真实场景

1. **办公网盘/电脑下载目录瘦身**：找出微信/企业微信/邮件重复下载的 `(1)(2)(3)` 附件副本与跨文件夹备份，先出 CSV 清单让同事确认再清理。
2. **活动文案/标书版本归并**：市场部多个人改同一版宣传稿、标书，用 Jaccard >= 0.80 捞出相似稿件供主编合并定稿，避免不同门店用了不同旧版话术。
3. **代码仓库重复文件与抄袭初筛**：对课程作业或代码库先按 SHA-256 找一字不差的拷贝，再用规范化 + k-shingle 找「只改了变量名/空格」的近似文件（代码 plagiarism 初筛会进一步把变量名归一化，属扩展思路）。
4. **本地海量笔记/合同关键词速查**：给几千份 `.md`/`.txt` 建倒排索引，按合同编号、SKU、专有名词秒级定位到具体文件与行号（为第 56 课「本地文件索引与快速搜索工具」直接打底）。

### 2. 标准库与第三方库对照（只做发现与评估入门，本机未安装第三方库、不编造速度倍数）

| 工具/库 | 官方/包索引入口 | 主要用途 | 与本课标准库方案的取舍 |
|---|---|---|---|
| Python `hashlib` / `os` / `re` | https://docs.python.org/3/library/hashlib.html | 分块哈希、inode 元数据、分词与索引 | 零安装、标准库长期维护、SHA-256 有 C 加速；完全满足本地中小规模查重与索引 |
| `xxhash`（第三方包） | https://pypi.org/project/xxhash/ | 非加密用途的极速哈希（xxh64/xxh3） | 官方定位就是比 MD5/SHA 更快的非加密哈希，适合大数据指纹预筛；但**非加密抗碰撞**，安全查重仍需 SHA-256 兜底。本课未安装，未实测其加速倍数 |
| `imagehash`（第三方包） | https://pypi.org/project/imagehash/ | 图片感知哈希（平均/差值/感知 pHash） | 解决「同一图片换格式 PNG↔JPG、缩放几像素后字节哈希全变」的问题——字节级 SHA-256 对图片微调无能为力；依赖 Pillow。本课未安装实测 |
| `Whoosh` 衍生维护版（如 `whoosh-reloaded`，第三方包） | https://pypi.org/search/?q=whoosh | 纯 Python 全文检索引擎（倒排索引、BM25 排序、持久化落盘） | 本课手写倒排是教学级内存版（重启需重建、无相关性排序）；数据上十万文档且要按相关度打分排序时，评估成熟全文检索库或 SQLite FTS5（Python 自带 `sqlite3` 模块若编译启用了 FTS5 可直接用 SQL 建全文索引，无需装第三方包） |
| 外部专业工具 `Everything`（Windows）/ `ripgrep`（CLI） | https://www.voidtools.com/ 、https://github.com/BurntSushi/ripgrep | 文件名秒搜（NTFS USN 日志）/ 文本内容极速搜索（Rust 正则与多线程） | 单机日常用现成工具往往比自己写快得多；学本课是为了理解底层索引与查重原理、定制业务流水线（如自动对账 CSV 与相似合并） |

## 十五、本课重点回顾

1. **三级查重各司其职**：大小分桶负责「免费排除不可能重复的文件」，SHA-256 64KB 分块负责「一字不差的完全重复」，规范化 5-shingle Jaccard 负责「改了字、换了编码或标点的相似文案」。
2. **物理空间看 inode，不看路径数**：硬链接 `(st_dev, st_ino)` 与原文件相同，不多占磁盘；可释放公式是 `size × (不同 inode 数 - 1)`。
3. **分块必须读到 EOF**：只哈希首 64KB 会把尾部不同的文件误判成完全重复（静默假重复），内存省 119 倍的前提是「循环读到空块为止」。
4. **稳定哈希用 `hashlib`/`blake2b`**：内置 `hash()` 带随机盐 `PYTHONHASHSEED`，换进程就变，只能进程内临时用，绝不能存进跨天指纹库。
5. **相似与检索都靠「粗筛 + 精验」**：相似先用 SimHash 海明粗筛再用 Jaccard 精算（注意粗筛非 100% 召回保证，严格场景关掉粗筛）；检索先用倒排索引召回候选行再回原文 `in` 验证（对暴力结果 100% 一致）。
6. **倒排加速看词频 df**：低频精确词加速几百倍，高频泛词因候选行多和常数开销只快一点；大索引适合建一次反复查。
7. **工程安全三条底线**：输出目录自排除防自我污染、CSV 三件套防乱码与公式注入、原始文件只读绝不自动删。

## 十六、课后练习（建议先独立写 20—30 分钟再看答案）

1. **手算大小分桶与 inode 对账**：某目录共 6 个文本文件：A=100 B 与 B=100 B **内容相同**；C=200 B 与 D=200 B **内容相同**，而 E=200 B 是 **C 的硬链接**（与 C 同 `st_dev` 同 `st_ino`）；F=333 B 是全目录唯一大小。问：① 免哈希与需哈希的文件各几个？② C/D/E 组有几个路径、几个物理 inode、理论可释放多少字节？③ 全目录所有完全重复组合计理论可释放多少字节？
2. **手算 shingle、Jaccard 与两阶段判定**：某字符串规范化后长度 12，假设 `k=3` 且无重复片段，集合 A 恰有 10 个元素；另一集合 B 有 12 个元素，交集 `|A∩B|=9`，两 SimHash 指纹异或后的二进制串里有 7 个 `1`。问：① 初始切片有几个？并集 `|A∪B|` 是几？Jaccard 是多少（保留 4 位小数）？② 若业务粗筛阈值 `simhash_max_dist=12`、精算阈值 `jaccard_threshold=0.80`，这对文本能否通过粗筛？最终能否确认相似？为什么？
3. **改阈值重跑实验**：把主脚本第 3 段（或 `run_pipeline` 参数）的 `jaccard_threshold` 从 `0.80` 改成 `1.0` 重跑。预测：「确认相似对总数」与「非完全相同微调相似对数」分别会变成多少？并用自己的话解释为什么 Jaccard=1.0 在「相似检测」里能出现、却不该当成新的相似发现向老板汇报。（跑完恢复原阈值 `0.80`）
4. **修复「只读首块」假重复代码**：下面函数错在哪里？写出完整正确的 `hash_file_full(path, chunk_size=65536)` 实现，并补充一句断言验证 `a` 与 `b`（两文件前 65536 字节均为 `b'X'`，后续分别为 `b'left'` 与 `b'right'`）全文件 SHA-256 不同。

```python
import hashlib

def bad_hash_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read(65536)).hexdigest()
```

5. **自测 3 道判断题**（对 / 错）：
   - ① 两个文件路径不同但 SHA-256 摘要相同，它们就一定多占了一份物理磁盘空间。
   - ② 同一台电脑上，今天和明天分别启动 Python 进程执行内置 `hash("草莓奶盖")`，返回值默认是相同的。
   - ③ 倒排索引查询低频精确词的加速效果通常远大于查询满屏都是的高频泛词，因为低频词候选位置列表短、需要回原文验证的行少。

<details>
<summary>点击查看课后练习参考答案</summary>
1. ① F 唯一大小免哈希（1 个），A/B/C/D/E 共 5 个需哈希。② C/D/E 组有 3 个路径，但 C 与硬链接 E 共享同一 inode，加 D 共 2 个不同物理 inode；可释放 200 × (2 - 1) = 200 B。③ A/B 组 2 个不同 inode 可释放 100 B，加上 C/D/E 组 200 B，全目录合计可释放 300 B。
2. ① 初始候选切片 12 - 3 + 1 = 10 个（无重复故集合恰 10 个元素）；并集 = 10 + 12 - 9 = 13；Jaccard = 9 / 13 ≈ 0.6923。② 海明距离为 7 <= 12，能通过粗筛进入精算；但 Jaccard 0.6923 < 0.80 精算阈值，最终不确认为相似对。这正说明「过了粗筛不等于相似，粗筛只是省精算成本」。
3. 阈值改成 1.0 后，Jaccard=0.8929 的非完全相同微调对（本课沙箱 8 对）全部被滤掉，只剩 Jaccard=1.0 的对子（本课沙箱 17 - 8 = 9 对）；非完全相同微调对数从 8 变为 0。Jaccard=1.0 出现是因为规范化去掉标点空格后同文文本 shingle 集合完全相同，加上完全同字节副本 Jaccard 也是 1.0；这些完全同文对第 2 段完全重复检测已经抓过了，相似检测真正的新增价值是抓「字节哈希不同但内容相似」的对子（0.80 <= Jaccard < 1.0）。
4. `bad_hash_file` 只哈希了前 65536 字节，后续内容不同也完全看不出来。正解：def hash_file_full(path, chunk_size=65536): h = hashlib.sha256(); f = open(path, 'rb'); 用 while True 循环 chunk = f.read(chunk_size)，若 not chunk 则 break，否则 h.update(chunk)，最后关闭文件并 return h.hexdigest()（或写成 with open 包裹的循环结构）。断言写 assert hash_file_full(a) != hash_file_full(b) 即可区分前 64KB 相同的两个文件。
5. ① 错：硬链接路径不同但 `(st_dev, st_ino)` 相同，共享同一份物理数据，不多占磁盘。② 错：Python 内置字符串 hash 默认带随机 PYTHONHASHSEED 盐，跨进程值不同；跨天持久化须用 hashlib/blake2b。③ 对：低频词倒排列表短，候选行少，省去大量无关行扫描；高频词候选集合庞大，索引常数开销抵消部分优势（本课实测 417.4 倍对 1.2 倍）。
</details>

## 十七、下一课预告

**第 54 课：CSV、JSON 数据处理工具**（第五阶段 · 综合实战项目第 4 课）。本课我们已经处理了文本编码回退、哈希去重与导出 CSV 报告；下一课正式深入两类最常见的数据交换格式——用标准库 `csv` 与 `json` 处理带脏表头、缺列、BOM、嵌套结构与混合编码的数据表，完成 CSV 与 JSON 双向转换、字段对齐、数据校验与清洗报表，并与第 51 课检索、第 52 课日志统计、第 53 课查重结果打通。

## 重复文件检测常见问题 FAQ

### Q1：重复文件检测为什么不能只看文件名或文件大小？

文件名可以随意改，大小相同也可能内容不同；大小只能用来提前排除不可能重复的文件，最终仍需比对全文件哈希摘要确认字节一致。

### Q2：重复文件检测算出可释放空间后，工具会直接删掉副本吗？

本课工具全程只读被检测目录，只导出重复分组与理论可释放字节测算报告，绝不自动删除；清理前必须人工核对并优先放入回收站隔离。

### Q3：文案只改了几个字导致哈希全变，怎么做相似文本重复检测？

先把标点空格规范化并切五字片段算 Jaccard 相似度，再配合 SimHash 海明距离粗筛，就能抓出字节不同但内容高度重合的微调稿。

### Q4：重复文件检测为什么要区分硬链接和普通复制？

硬链接路径虽不同，但共享同一物理 inode，本身不多占磁盘；只有不同 inode 的副本才会真正重复占用空间，混算会虚报可释放容量。

---

## 参考资料与实测说明

- Python 官方文档 `hashlib`（哈希算法安全性说明、MD5/SHA-256 摘要长度、`hash_file`/`file_digest` 分块接口说明）：https://docs.python.org/3/library/hashlib.html （2026-12-29 核对）
- Python 官方文档 `os`（`os.stat` / `st_ino` / `st_dev` / `os.link` / `os.walk` 行为说明）：https://docs.python.org/3/library/os.html （2026-12-29 核对）
- RFC 1321（MD5 Message-Digest Algorithm 原始规范）：https://www.rfc-editor.org/rfc/rfc1321 （2026-12-29 核对；MD5 安全局限参见上方 Python `hashlib` 官方安全提示）
- 本课所有耗时与内存数字均于 **2026-12-29** 在 Windows 11（10.0.22631）+ Python 3.13.14 实跑测得；耗时取有限次数重复中的最小值（内存测试与耗时测试分开进行），机器负载变化时重跑数值会有小幅波动，但文件哈希、inode 计数、Jaccard 值与命中行集合均为确定性结果（脚本内已用 `assert` 与暴力基准逐字/逐项对账）。
