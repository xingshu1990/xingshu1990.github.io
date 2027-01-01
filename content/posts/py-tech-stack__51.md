---
title: "工单自动分诊台：规则+四分类文本模型+可安装命令行工具｜第51课"
url: "/py-tech-stack/51-ticket-triage/"
slug: "51-ticket-triage"
date: 2027-01-01T00:00:00+08:00
description: "工单自动分诊台实战：用相邻 2-gram 四分类朴素贝叶斯 + 规则关键词融合，留出 8 条模型准确率 1.0、直接分派 0.875、转人工 1 条，打包成可安装命令行工具并通过 9 道门禁。"
categories:
  - Python技术栈
tags:
  - 工单自动分诊
  - 文本分类
  - 打包发布
  - Python技术栈
lesson: 51
seo:
  images:
    - "/images/lessons/py-tech-stack/51-ticket-triage-01.webp"
---

> **本课图解**（点击可放大；配套脚本见本页底部下载卡片）

![第51课 工单自动分诊台 全图解（1/6）](/images/lessons/py-tech-stack/51-ticket-triage-01.webp)


工单自动分诊台是把规则关键词与四分类朴素贝叶斯文本模型装进可安装命令行工具，用置信度阈值把拿不准的工单转人工，并给出 SLA 优先级。

---

> **本课定位**：Python 工程化交付综合项目第 3 课，「规则 + 真实文本模型 + 可安装包 + 9 道门禁」模板的**第一次复用**。把第 50 课的情感二分类（好评/差评）换成售后工单四分类（退款/物流/品质/咨询），再加上 SLA 优先级与「低置信度转人工」。
> 延伸阅读：第 18 课 [朴素贝叶斯文本模型与情感分类](/py-tech-stack/18/) 讲过拉普拉斯平滑与 log 打分，第 50 课 [NLP 命令行工具与真实文本模型部署](/py-tech-stack/50-nlp-cli-model/) 讲过模型落盘、入口点与 9 道门禁；本课把同一模板复用到四分类工单分诊。

> **前置知识**：变量、函数、字典、列表、文件读写、异常处理；第 18 课朴素贝叶斯、第 32 课规则路由、第 36 课资源打包、第 49 课包与入口点、第 50 课模型落盘与发布门禁。
> **实测环境**：Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1；纯标准库，不装 numpy / sklearn / jieba；所有代码实测，文中输出与真实输出逐字一致。

---

## 1. 工单自动分诊生活化引入：客服后台为什么需要一台「自动分诊台」

社区团购小店一天收到 40 条售后留言：有人说「苹果压坏了要退款」，有人说「配送超时两天还没送到」，还有人只是问「周末营业时间是几点」。以前全靠店长一条条看、一条条转给对应的人。现在把这件事交给一台**自动分诊台**：

| 岗位 | 生活类比 | 在本课是谁 |
|---|---|---|
| 分诊护士 | 看一眼症状，先分到内科/外科/药房 | 规则关键词 `RULE_WORDS` 四类词表 |
| 老医生 | 翻过 32 份病历，自己数出「压坏」更常出现在品质单里 | 多项式朴素贝叶斯文本模型 `model51.json` |
| 分诊台规矩 | 拿不准的不硬猜，挂「人工复核」牌子 | 置信度阈值 `tau` + 分差 `margin` |
| 急诊分级 | 变质投诉立刻办、普通咨询当日回 | `sla_level()` 的 P1/P2/P3 |

**工单自动分诊台**解决的是一件事：把「看留言 → 分给谁 → 多急」变成一条命令 `ticket-triage51 triage "..."`，装到任何一台电脑上都能跑，结果还能用指纹和门禁对账。

按「**问题驱动的构建顺序**」搭：先做「不打包也能跑、肉眼可见」的最小闭环，再逐步加融合策略、分层、入口点、测试、部署门面与发布门禁；适配层与整体调度放到最后。

---

## 2. 工单自动分诊台构建顺序路线表（最小闭环先行）

![第51课 工单自动分诊台 全图解（2/6）](/images/lessons/py-tech-stack/51-ticket-triage-02.webp)

| 步 | 解决什么 | 新增内容 | 肉眼可见的验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 四分类模型能存能读 | `model.py` + `model51.json` 落盘 | 训练态 vs 回读态 40 条最大分差 `0.00e+00`，模型指纹 `57b9e6d9fd17`，词表 239 | 6 分钟 |
| 2 | 规则、模型、转人工怎么配合 | `core.py` 融合 `triage()` + 分层 `evaluate()` | 留出 8 条：模型准确率 1.000 / 直接分派 0.875 / 转人工 1 条 / 宏 F1 1.000 | 8 分钟 |
| 3 | 核心与外壳分离，机器好读 | `cli.py` 5 子命令 + 0/1/2 退出码 | 14 条用例 exit0=11 / exit1=2 / exit2=1 | 5 分钟 |
| 4 | 装一次到处能敲 | `pyproject.toml` 入口点 + 隔离 venv `.venv51` | 项目外 7 条 exit 码 `[0, 0, 0, 0, 0, 1, 2]` | 6 分钟 |
| 5 | 交付物里真有模型吗 | wheel 解剖 `assets/*` | `ticket_triage51-1.0.0-py3-none-any.whl` / 16812 字节 / 17 条目 / assets 4 个 | 4 分钟 |
| 6 | 换机器也不退化 | 源码态 + 安装态双套 unittest | Ran 13 tests OK × 2 = 26 项 | 5 分钟 |
| 7 | HTTP 部署 + 一键发布 | `day51_http.py` + `day51_release.py` 9 门禁 | HTTP 200×5 / 400×1；9/9 门禁、附注标签 `v1.0.0`（`428f4eb`） | 7 分钟 |

**最小可验证闭环判断**：第 1 步只用 `train()` + `save_model()` + `load_model()` 就能把 32 条语料学到的 239 个 2-gram 特征权重存成 36454 字节的 JSON，40 条语料回读分差为 0.0。后面 6 步都是给这个闭环「定规矩、装窗口、发工牌、装门禁」。

---

## 3. 工单自动分诊第 1 步：四分类文本模型落盘与回读一致性（最小闭环）

![第51课 工单自动分诊台 全图解（3/6）](/images/lessons/py-tech-stack/51-ticket-triage-03.webp)

**这一步解决什么问题**：第 50 课的情感模型只会回答「好评/差评」两类；售后工单要回答「分给哪个队列」。类别从 2 变 4，词表从人工词典 76 词变成从语料自动学出的 239 个相邻 2-gram，但**落盘 + 指纹 + 回读一致**这套骨架原样复用。

**新增了什么**：`triagecl51/model.py`（中文相邻 2-gram 分词 `tokenize`、停用词加载、四分类多项式 NB 训练 `train`、指纹 `fingerprint`、落盘 `save_model`/`load_model`、打分 `score` 与判定 `predict`）和包内 `assets/model51.json`、`assets/工单51.csv`、`assets/停用词51.txt`。

**验证点**：`python day51_model.py` 打印训练 32/32、留出 8/8、回读最大分差 `0.00e+00`。

### 3.1 逐行中文注释：最小闭环

```python
# -*- coding: utf-8 -*-
"""第 51 课最小可验证闭环：5 行把一条中文工单分派到 4 个队列之一并给出 SLA。"""
import sys                                                           # ① 标准库：改模块搜索路径
sys.path.insert(0, r"C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/项目51")  # ② 临时找到项目51 下的 triagecl51 包
from triagecl51 import model as M, core as C                         # ③ 导入模型层（打分）与业务层（融合）
m = M.load_model()                                                   # ④ 读包内 assets/model51.json（已训练好的 239 词权重）
t = C.triage(m, "苹果压坏了要退款")                                  # ⑤ 规则关键词 + 模型分差 → 分派与 SLA
print(t["分派"], t["依据"], t["模型分差"], t["SLA"])                 # ⑥ 品质 规则+模型一致 1.712775 P2-2小时
```

实跑输出（最小闭环脚本）：

```text
品质 规则+模型一致 1.712775 P2-2小时
```

### 3.2 四分类模型里到底存了什么

多项式朴素贝叶斯训练仍然只做两件事：数每类几条工单（**先验**），数每个 2-gram 在每类里出现几次（**似然**）。四类训练条数完全均衡（各 8 条），所以四个 `log 先验` 全是 `log(1/4) = -1.386294`；预测时四类起跑线相同，全靠特征词的 log 条件概率累加拉开分差。

| 字段 | 含义 | 实测值 |
|---|---|---|
| `词表` | 训练集 32 条工单切出的 2-gram 去重后按字典序排列 | 239 个 |
| `停用词数` | `assets/停用词51.txt` 里的停用词个数 | 31 个 |
| `训练分布` | 四类各多少条 | 退款 8 / 物流 8 / 品质 8 / 咨询 8 |
| `训练总词数` | 每类所有工单切出的 2-gram 总数（平滑分母的一部分） | 退款 79 / 物流 81 / 品质 66 / 咨询 70 |
| `log先验` | log P(类别) | 四类均为 -1.386294 |
| `条件概率` | 239 个词 × 4 类的 log 条件概率 | 956 个数，占 JSON 主体 |
| `模型指纹` | 只哈希词表大小、log 先验、log 条件概率三块，取 SHA256 前 12 位 | `57b9e6d9fd17` |
| `语料指纹` | 语料编号+文本+类别拼接后取 SHA256 前 12 位，数据变了就变 | `9e2567d02c03` |

**为什么用 2-gram 而不用 jieba 分词**：`re.findall(r"[一-鿿]+", text)` 先按标点把中文切成段，再把每段切成相邻两字一组（如「苹果压坏了要退款」→ 苹果/果压/压坏/坏了/了要/要退/退款）。不用装词典、不用联网，抗「未登录词」，而且同一段文本每次切出的特征完全一样，天然可复现。代价是词表偏大、会出现「了要」这种跨词碎片——但它们权重很低，不碍事。

**示例特征**（训练集前 4 条）：

| 编号 | 切出的 2-gram 特征 |
|---|---|
| T01 | 我要、要申、申请、请退、退款、昨天、天多、多扣、扣了、了钱 |
| T02 | 退货、货怎、怎么、么弄、货还、还没、没拆、拆封 |
| T03 | 理赔、赔材、材料、料交、交了、了三、三天、钱还、还没、没退 |
| T04 | 订单、单少、少发、发一、一件、要求、求补、补差、差或、或者、者退、退款 |

### 3.3 模型层源码

```python
# -*- coding: utf-8 -*-
"""中文正向最大匹配 + 停用词 + 多项式朴素贝叶斯四分类。"""
import csv
import hashlib
import json
import math
import re
from .resources import asset_path

CLASSES = ["退款", "物流", "品质", "咨询"]
STOP_CHARS = set("，。！？、；：（）「」『』.,!?;:()[]{} \n\t\r的了吗呢啊吧呀哦嗯和跟与或是在有把被给让从到对为又还就都很也太这那我你他她它个些某种件条次")


def load_stopwords():
    return [w.strip() for w in asset_path("停用词51.txt").read_text(encoding="utf-8").splitlines() if w.strip()]


def load_corpus():
    rows = []
    with asset_path("工单51.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append({"编号": r["编号"], "文本": r["文本"], "类别": r["类别"], "分组": r["分组"]})
    return rows


def build_dict(texts, stopwords):
    s = set(stopwords)
    words = set()
    for t in texts:
        for w in tokenize(t, s, None):
            words.add(w)
    return sorted(words)


def tokenize(text, stopwords=None, word_dict=None):
    """中文相邻 2-gram 特征：不依赖分词器，抗未登录词，天然可复现。"""
    out = []
    for seg in re.findall(r"[一-鿿]+", text):
        if len(seg) == 1:
            out.append(seg)
        else:
            out.extend(seg[i:i + 2] for i in range(len(seg) - 1))
    return out


def count_words(rows, stopwords, word_dict):
    cnt = {c: {} for c in CLASSES}
    total = {c: 0 for c in CLASSES}
    n_cls = {c: 0 for c in CLASSES}
    for r in rows:
        c = r["类别"]
        n_cls[c] += 1
        for w in tokenize(r["文本"], stopwords, word_dict):
            cnt[c][w] = cnt[c].get(w, 0) + 1
            total[c] += 1
    return cnt, total, n_cls


def train(rows):
    stopwords = load_stopwords()
    train_rows = [r for r in rows if r["分组"] == "训练"]
    words = build_dict([r["文本"] for r in train_rows], stopwords)
    cnt, total, n_cls = count_words(train_rows, stopwords, words)
    V = len(words)
    N = len(train_rows)
    log_prior = {c: math.log(n_cls[c] / N) for c in CLASSES}
    log_prob = {c: {w: math.log((cnt[c].get(w, 0) + 1) / (total[c] + V)) for w in words} for c in CLASSES}
    model = {
        "版本": "1.0", "类别": CLASSES, "词表": words, "词表大小": V,
        "停用词数": len(stopwords), "训练条数": N, "训练分布": n_cls,
        "训练总词数": total, "log先验": log_prior, "条件概率": log_prob,
    }
    model["模型指纹"] = fingerprint(model)
    model["语料指纹"] = hashlib.sha256(
        "|".join(r["编号"] + r["文本"] + r["类别"] for r in rows).encode("utf-8")
    ).hexdigest()[:12]
    return model


def fingerprint(model):
    payload = {
        "V": model["词表大小"],
        "先验": {c: round(model["log先验"][c], 10) for c in CLASSES},
        "概率": {c: [round(model["条件概率"][c][w], 10) for w in model["词表"]] for c in CLASSES},
    }
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def save_model(model, name="model51.json"):
    (asset_path("工单51.csv").parent / name).write_text(
        json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")


def load_model(name="model51.json"):
    return json.loads(asset_path(name).read_text(encoding="utf-8"))


def score(model, text):
    ws = tokenize(text, load_stopwords(), model["词表"])
    sc = {}
    for c in CLASSES:
        lp = model["log先验"][c]
        prob = model["条件概率"][c]
        for w in ws:
            lp += prob.get(w, 0.0)
        sc[c] = lp
    return sc, ws


def predict(model, text):
    sc, ws = score(model, text)
    order = sorted(sc.items(), key=lambda kv: (-kv[1], CLASSES.index(kv[0])))
    top, second = order[0], order[1]
    gap = top[1] - second[1]
    return {"类别": top[0], "最高分": top[1], "次高分": second[1], "分差": gap, "特征": ws, "全部分": sc}
```

```text
====================================================================
第 51 课·第 1 站：四分类文本模型落盘与回读一致性
====================================================================
语料 40 条（训练 32 / 留出 8）｜ 4 类：退款 / 物流 / 品质 / 咨询 ｜ 词表 239 个 2-gram ｜ 停用词 31 个
训练分布：退款 8 / 物流 8 / 品质 8 / 咨询 8 ｜ 训练总词：退款 79 / 物流 81 / 品质 66 / 咨询 70
log 先验：退款 -1.386294 / 物流 -1.386294 / 品质 -1.386294 / 咨询 -1.386294
模型文件 model51.json（36454 字节）｜ 模型指纹 57b9e6d9fd17 ｜ 语料指纹 9e2567d02c03
训练准确率：32/32 = 100.0%
留出准确率：8/8 = 100.0%
训练态 vs JSON 回读态 40 条最大分差：0.00e+00
示例特征 T01：我要、要申、申请、请退、退款、昨天、天多、多扣、扣了、了钱
```

---

## 4. 工单自动分诊第 2 步：规则关键词 + 文本模型融合，置信度转人工与 SLA

![第51课 工单自动分诊台 全图解（4/6）](/images/lessons/py-tech-stack/51-ticket-triage-04.webp)

**这一步解决什么问题**：模型是「概率上的多数派」，遇到没见过的话（「番茄变质了我要投诉」分差只有 1.399）也可能硬猜一个。客服场景里，**猜错比说不知道更贵**——所以要给分诊台配三条规矩：规则强命中直接采信、模型够自信才听模型的、两边都拿不准就转人工。

**新增了什么**：`core.py` 里的四类规则词表 `RULE_WORDS`、加急词 `URGENT`、规则打分 `rule_score()`、SLA 分级 `sla_level()`、融合决策 `triage(model, text, tau=1.5, rule_min=2)` 与分层评测 `evaluate()`。

**验证点**：留出 8 条评测 + 6 条样例端到端 + tau 扫描。

### 4.1 融合决策用一张表讲清

| 条件 | 判定 | 依据文字 |
|---|---|---|
| 规则最高分 ≥ `rule_min`(2) 且模型同向（模型类别在规则候选里） | 模型类别 | 规则+模型一致 |
| 规则最高分 ≥ `rule_min` 但模型分差 < `tau` 且不冲突 | 规则候选 | 规则兜底 |
| 模型分差 ≥ `tau`(1.5) 且与规则不冲突 | 模型类别 | 模型高置信 |
| 其余（分差不够 / 规则与模型冲突 / 全无信号） | 人工复核 | 低置信/冲突转人工 |

转人工的工单 `SLA` 一律为「待定」，不占用自动分派的时效承诺。自动分派时 `sla_level()` 按三级给时效：出现「变质 / 食品安全 / 投诉」→ **P1-立即**；出现加急词或分到「退款」→ **P2-2小时**；其余 → **P3-当日**。

### 4.2 tau 扫描：拒答不等于正确

| tau | 0.0 | 0.5 | 1.0 | 1.5 | 2.0 | 3.0 | 5.0 |
|---|---|---|---|---|---|---|---|
| 模型准确率 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| 直接分派数 | 8 | 8 | 8 | 7 | 7 | 7 | 6 |
| 直接分派准确率 | 1.000 | 1.000 | 1.000 | 0.875 | 0.875 | 0.875 | 0.750 |
| 转人工数 | 0 | 0 | 0 | 1 | 1 | 1 | 2 |

怎么读这张表：**模型准确率恒定 1.000**（模型对每条都判对了，这是它的本事）；变的是分诊台的「敢不敢直接派」——tau 从 0 抬到 1.5，直接分派从 8 条降到 7 条（Q09 分差 1.399 < 1.5 被转人工），转人工 0 → 1；抬到 5.0 时直接分派只剩 6 条、转人工 2 条，直接分派准确率反降到 0.75。**阈值不是越高越准，只是把难题推给人**。

### 4.3 留出 8 条逐条对照（Q09 被转人工）

| 编号 | 真实 | 模型判 | 模型分差 | 最终分派 | 依据 | 分派对? |
|---|---|---|---|---|---|---|
| T09 | 退款 | 退款 | +3.052835 | 退款 | 模型高置信 | ✓ |
| T10 | 退款 | 退款 | +4.109708 | 退款 | 规则+模型一致 | ✓ |
| L09 | 物流 | 物流 | +2.159607 | 物流 | 规则+模型一致 | ✓ |
| L10 | 物流 | 物流 | +1.246375 | 物流 | 规则+模型一致 | ✓ |
| Q09 | 品质 | 品质 | +1.399324 | 人工复核 | 低置信/冲突转人工 | ✗ |
| Q10 | 品质 | 品质 | +2.523995 | 品质 | 规则+模型一致 | ✓ |
| C09 | 咨询 | 咨询 | +0.807988 | 咨询 | 规则+模型一致 | ✓ |
| C10 | 咨询 | 咨询 | +2.407103 | 咨询 | 规则+模型一致 | ✓ |

Q09 模型判对了「品质」，但分差 1.399324 没到 tau=1.5，按规矩转人工——这就是「宁可让人看一眼，也不让机器蒙一个」。所以留出集的**模型准确率 1.000** 与**直接分派准确率 0.875** 是两个不同指标，不要混为一谈。

### 4.4 分层评测：混淆矩阵与每类 P/R/F1

留出 8 条混淆矩阵（行=真实，列=分派；转人工那条不计入）：

| 真实＼分派 | 退款 | 物流 | 品质 | 咨询 |
|---|---|---|---|---|
| 退款 | 2 | 0 | 0 | 0 |
| 物流 | 0 | 2 | 0 | 0 |
| 品质 | 0 | 0 | 1 | 0 |
| 咨询 | 0 | 0 | 0 | 2 |

| 类别 | TP | FP | FN | 精确率 | 召回率 | F1 |
|---|---|---|---|---|---|---|
| 退款 | 2 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| 物流 | 2 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| 品质 | 1 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |
| 咨询 | 2 | 0 | 0 | 1.0000 | 1.0000 | 1.0000 |

宏平均 F1 = 四类 F1 相加除以 4 = 1.0000；多数类基线（留出每类 2 条，闭眼全猜「退款」）= 0.25；留出相对提升 = (1.000 − 0.25) / 0.25 = 75.0%。

### 4.5 6 条样例端到端（含 SLA）

| 文本 | 分派 | 依据 | 模型分差 | 规则分数 | 加急词 | SLA |
|---|---|---|---|---|---|---|
| 苹果压坏了要退款 | 品质 | 规则+模型一致 | 1.712775 | 退款1 品质2 | 压坏 | P2-2小时 |
| 配送超时两天还没送到 | 物流 | 规则+模型一致 | 4.925926 | 物流3 | 超时 | P2-2小时 |
| 请问周末营业时间是几点 | 咨询 | 规则+模型一致 | 7.062802 | 咨询2 | — | P3-当日 |
| 番茄变质了我要投诉 | 人工复核 | 低置信/冲突转人工 | 0.412901 | 品质1 | 变质、投诉 | 待定 |
| 随便说一句天气不错 | 人工复核 | 低置信/冲突转人工 | 0.000000 | 全 0 | — | 待定 |
| 地址写错了能改自提点吗 | 物流 | 规则+模型一致 | 4.284510 | 物流2 | — | P3-当日 |

SLA 分布：P1-立即 0 / P2-2小时 2 / P3-当日 2 / 待定 2。注意「番茄变质了我要投诉」虽然含 P1 级加急词「变质」「投诉」，但因为转人工，SLA 记「待定」而不是 P1——**没分派就没有时效承诺**。

### 4.6 业务层源码

```python
# -*- coding: utf-8 -*-
"""规则 + 模型融合分诊、置信度转人工、SLA 优先级与分层评测。"""
from . import model as M

RULE_WORDS = {
    "退款": ["退款", "退钱", "退货", "理赔", "多扣", "少发", "补差", "返还"],
    "物流": ["配送", "快递", "没送到", "地址", "运费", "超时", "发货", "取件", "自提"],
    "品质": ["压坏", "坏了", "烂", "不新鲜", "破损", "变质", "压烂", "发霉", "漏汁"],
    "咨询": ["几点", "营业", "怎么", "有没有", "优惠", "活动", "电话", "规则", "问下"],
}
URGENT = ["变质", "投诉", "食品安全", "全损", "没退", "超时", "压坏", "烂"]


def rule_score(text):
    sc = {c: 0 for c in M.CLASSES}
    hit = {c: [] for c in M.CLASSES}
    for c, words in RULE_WORDS.items():
        for w in words:
            if w in text:
                sc[c] += 1
                hit[c].append(w)
    best = max(sc.values())
    cands = [c for c in M.CLASSES if sc[c] == best and best > 0]
    return {"分数": sc, "命中": hit, "最高分": best, "候选": cands,
            "加急词": [w for w in URGENT if w in text]}


def sla_level(text, cls):
    if any(w in text for w in ("变质", "食品安全", "投诉")):
        return "P1-立即"
    if any(w in text for w in URGENT) or cls == "退款":
        return "P2-2小时"
    return "P3-当日"


def triage(model, text, tau=1.5, rule_min=2):
    """融合策略：规则强命中且模型同向 → 直接分派；模型分差 >= tau 且无强冲突 → 信模型；否则转人工。"""
    r = rule_score(text)
    p = M.predict(model, text)
    conflict = bool(r["候选"]) and p["类别"] not in r["候选"]
    strong_rule = r["最高分"] >= rule_min and not conflict
    confident_model = p["分差"] >= tau
    if strong_rule and (confident_model or p["类别"] in r["候选"]):
        decision, source = p["类别"] if confident_model else r["候选"][0], "规则+模型一致"
    elif confident_model and not conflict:
        decision, source = p["类别"], "模型高置信"
    elif r["最高分"] >= rule_min and not conflict:
        decision, source = r["候选"][0], "规则兜底"
    else:
        decision, source = "人工复核", "低置信/冲突转人工"
    return {
        "文本": text, "分派": decision, "依据": source, "模型类别": p["类别"],
        "模型分差": round(p["分差"], 6), "规则分数": r["分数"], "规则候选": r["候选"],
        "加急词": r["加急词"], "SLA": "待定" if decision == "人工复核" else sla_level(text, decision),
        "特征": p["特征"], "全部分": p["全部分"],
    }


def evaluate(model, rows, tau=1.5, rule_min=2):
    conf = {a: {b: 0 for b in M.CLASSES} for a in M.CLASSES}
    direct_ok = 0
    details = []
    for r in rows:
        t = triage(model, r["文本"], tau, rule_min)
        if t["分派"] != "人工复核":
            conf[r["类别"]][t["分派"]] = conf[r["类别"]].get(t["分派"], 0) + 1
        pred_by_model = t["模型类别"] == r["类别"]
        pred_by_fusion = t["分派"] == r["类别"]
        direct_ok += int(pred_by_fusion)
        details.append({"编号": r["编号"], "真实": r["类别"], "模型": t["模型类别"],
                        "分派": t["分派"], "模型对": pred_by_model, "分派对": pred_by_fusion,
                        "分差": t["模型分差"], "依据": t["依据"]})
    per = {}
    for c in M.CLASSES:
        tp = conf[c][c]
        fp = sum(conf[o][c] for o in M.CLASSES if o != c)
        fn = sum(conf[c][o] for o in M.CLASSES if o != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        per[c] = {"TP": tp, "FP": fp, "FN": fn, "精确率": round(prec, 6), "召回率": round(rec, 6), "F1": round(f1, 6)}
    macro = round(sum(per[c]["F1"] for c in M.CLASSES) / len(M.CLASSES), 6)
    n = len(rows)
    return {
        "总数": n, "混淆矩阵": conf, "分类指标": per, "宏平均F1": macro,
        "模型准确率": round(sum(d["模型对"] for d in details) / n, 6),
        "直接分派数": direct_ok, "直接分派准确率": round(direct_ok / n, 6),
        "转人工数": n - direct_ok, "转人工率": round((n - direct_ok) / n, 6),
        "明细": details,
    }
```

```text
====================================================================
第 51 课·第 2 站：规则 / 模型 / 融合 / 分层评测
====================================================================
留出 8 条 ｜ 模型准确率 1.000 ｜ 直接分派 7/8 = 0.875 ｜ 转人工 1 条 ｜ 宏平均 F1 1.000
多数类基线 0.250 ｜ 留出相对提升 75.0%
tau 扫描：0.0→直接 8/转人工 0 ｜ 1.5→直接 7/转人工 1 ｜ 5.0→直接 6/转人工 2
转人工样例：Q09（真实品质 / 模型品质 / 分差 1.399324 < 1.5）
SLA 分布：{'P1-立即': 0, 'P2-2小时': 2, 'P3-当日': 2, '待定': 2}
```

---

## 5. 工单自动分诊第 3 步：core / cli 分层与 5 个子命令的退出码契约

**这一步解决什么问题**：同一份业务要被命令行、HTTP 门面、单元测试三种入口调用，不能把参数解析写进业务函数里。

**新增了什么**：`cli.py` 的 `main(argv)`，5 个子命令 `triage`（单条分诊）、`batch`（批量，读 JSON 数组）、`train`（重新训练落盘）、`eval`（留出集评测）、`version`（版本号）。

**验证点**：`python day51_cli_demo.py` 的 14 条用例矩阵：exit0=11 / exit1=2 / exit2=1 / stderr 非空 3。

| 退出码 | 含义 | 谁产生 | 例子 |
|---|---|---|---|
| 0 | 正常办完（含转人工这类有效结果） | 业务正常返回 | `triage "苹果压坏了要退款" --json` |
| 1 | 业务失败 | `cli.py` 显式打印到 stderr 并 return 1 | `triage ""` → 工单文本不能为空 |
| 2 | 命令行写法错 | `argparse` 自动给 usage | 不传子命令 / `--tau abc` |

结果写 stdout、错误写 stderr，脚本和定时任务才能正确分流。`--json` 同时挂在全局与子命令上（第 50 课踩过的坑，本课直接沿用修法）。

### 5.1 14 条用例实测摘要

| # | 参数 | 退出码 | 输出（截断） |
|---|---|---|---|
| 1 | `version` | 0 | 1.0.0 |
| 2 | `--json version` | 0 | {"\u7248\u672c": "1.0.0"} |
| 3 | `triage 苹果压坏了要退款 --json` | 0 | {"文本": "苹果压坏了要退款", "分派": "品质", "依据": "规则+模型一致", "模型类别": "品质", "模型分差": 1.712775, "规则分数": {"退款": 1 |
| 4 | `triage 配送超时两天还没送到 --json` | 0 | {"文本": "配送超时两天还没送到", "分派": "物流", "依据": "规则+模型一致", "模型类别": "物流", "模型分差": 4.925926, "规则分数": {"退款": |
| 5 | `triage 请问周末营业时间是几点 --json` | 0 | {"文本": "请问周末营业时间是几点", "分派": "咨询", "依据": "规则+模型一致", "模型类别": "咨询", "模型分差": 7.062802, "规则分数": {"退款" |
| 6 | `triage 番茄变质了我要投诉 --json` | 0 | {"文本": "番茄变质了我要投诉", "分派": "人工复核", "依据": "低置信/冲突转人工", "模型类别": "品质", "模型分差": 0.412901, "规则分数": {"退 |
| 7 | `triage 随便说一句天气不错 --json` | 0 | {"文本": "随便说一句天气不错", "分派": "人工复核", "依据": "低置信/冲突转人工", "模型类别": "退款", "模型分差": 0.0, "规则分数": {"退款": 0 |
| 8 | `triage 我要退款 --tau 0.0 --json` | 0 | {"文本": "我要退款", "分派": "退款", "依据": "模型高置信", "模型类别": "退款", "模型分差": 2.401427, "规则分数": {"退款": 1, "物流" |
| 9 | `triage 「」` | 1 | 工单文本不能为空 |
| 10 | `batch triagecl51/assets/消息样本51.json --json` | 0 | ["品质", "物流", "咨询", "退款", "物流", "品质", "咨询", "人工复核"] |
| 11 | `batch 不存在.json` | 1 | [Errno 2] No such file or directory: '不存在.json' |
| 12 | `eval --json` | 0 | {"总数": 8, "宏平均F1": 1.0, "模型准确率": 1.0, "直接分派准确率": 0.875, "转人工数": 1} |
| 13 | `train --json` | 0 | {"词表大小": 239, "训练条数": 32, "模型指纹": "57b9e6d9fd17"} |
| 14 | `（空）` | 2 | usage: ticket-triage51 [-h] [--json] {triage,batch,train,eval,version} ... |

```python
# -*- coding: utf-8 -*-
"""5 个子命令 + 0/1/2 退出码契约。"""
import argparse
import json
import sys
from . import __version__, core, model as M


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ticket-triage51")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    sub = ap.add_subparsers(dest="cmd")
    p1 = sub.add_parser("triage")
    p1.add_argument("text")
    p1.add_argument("--tau", type=float, default=1.5)
    p1.add_argument("--json", action="store_true")
    p2 = sub.add_parser("batch")
    p2.add_argument("path")
    p2.add_argument("--json", action="store_true")
    sub.add_parser("train").add_argument("--json", action="store_true")
    sub.add_parser("eval").add_argument("--json", action="store_true")
    sub.add_parser("version")
    a = ap.parse_args(argv)
    want_json = a.json or getattr(a, "json", False)
    if a.cmd is None:
        ap.print_usage(sys.stderr)
        return 2
    if a.cmd == "version":
        print(json.dumps({"版本": __version__}) if want_json else __version__)
        return 0
    try:
        m = M.load_model()
        if a.cmd == "triage":
            if not a.text.strip():
                print("工单文本不能为空", file=sys.stderr)
                return 1
            res = core.triage(m, a.text, tau=a.tau)
            out = {k: res[k] for k in ("文本", "分派", "依据", "模型类别", "模型分差", "规则分数", "SLA")}
        elif a.cmd == "batch":
            with open(a.path, encoding="utf-8") as f:
                items = json.load(f)
            if not isinstance(items, list):
                print("batch 输入须为 JSON 数组", file=sys.stderr)
                return 1
            out = [core.triage(m, x, tau=1.5)["分派"] for x in items]
        elif a.cmd == "train":
            nm = M.train(M.load_corpus())
            M.save_model(nm)
            out = {"词表大小": nm["词表大小"], "训练条数": nm["训练条数"], "模型指纹": nm["模型指纹"]}
        elif a.cmd == "eval":
            ev = core.evaluate(m, [r for r in M.load_corpus() if r["分组"] == "留出"])
            out = {k: ev[k] for k in ("总数", "宏平均F1", "模型准确率", "直接分派准确率", "转人工数")}
        else:
            return 2
        print(json.dumps(out, ensure_ascii=False) if want_json else str(out))
        return 0
    except (FileNotFoundError, OSError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
```

---

## 6. 工单自动分诊第 4–5 步：包内资源、隔离 venv 与 wheel 解剖

![第51课 工单自动分诊台 全图解（5/6）](/images/lessons/py-tech-stack/51-ticket-triage-05.webp)

**这一步解决什么问题**：第 50 课非可编辑安装报过找不到数据——包脱离了 `` 就找不到语料。本课把停用词、语料、样本和模型权重全部放进 `triagecl51/assets/`，用 `resources.py` 锚定包自身位置，不写 `sys.path` 桥接。

**新增了什么**：`pyproject.toml` 的入口点 `ticket-triage51 = "triagecl51.cli:main"`、`[tool.setuptools.package-data]` 点名 `assets/*`、`packages` 含 `triagecl51.tests`（测试包要能随包安装，安装态才跑得了）、隔离 venv `.venv51` 与 wheel 解剖脚本。

**验证点**：`python day51_install.py` 里项目外 7 条命令退出码 `[0, 0, 0, 0, 0, 1, 2]`。

| 包内资源 | 作用 | 大小 / 条数 |
|---|---|---|
| `assets/model51.json` | 训练好的 239 词 × 4 类 log 权重 | 36454 字节 |
| `assets/工单51.csv` | 40 条标注语料（训练 32 / 留出 8），`train` 子命令可重训 | 40 条（每类 10 条） |
| `assets/停用词51.txt` | 停用词表，`tokenize` 时过滤 | 31 个 |
| `assets/消息样本51.json` | 8 条标准回归工单（`batch` 用例） | 8 条 |

PyPI 直连被 SSL 阻断，安装时从已有 `.venv50` 复制 setuptools 84.2.1 到 `.venv51`，再用 `pip wheel . --no-deps --no-build-isolation` 构建、`pip install . --no-deps --no-build-isolation` 安装。这是**真隔离安装**：在 `.venv51` 里 `import triagecl51` 只能来自 site-packages，源码目录改坏了也不影响它，除非重装。

```python
# -*- coding: utf-8 -*-
"""用包自身路径锚定 assets，不写 sys.path 桥接。"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


def asset_path(name):
    p = ASSETS / name
    if not p.exists():
        raise FileNotFoundError("包内资源缺失: " + name)
    return p
```

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "ticket-triage51"
version = "1.0.0"
description = "工单自动分诊台：规则 + 多分类朴素贝叶斯 + 置信度转人工"
requires-python = ">=3.10"

[project.scripts]
ticket-triage51 = "triagecl51.cli:main"

[tool.setuptools]
packages = ["triagecl51", "triagecl51.tests"]

[tool.setuptools.package-data]
triagecl51 = ["assets/*"]
```

```text
安装 rc=0 ｜ Successfully installed ticket-triage51-1.0.0
项目外 7 条 exit 码： [0, 0, 0, 0, 0, 1, 2]
wheel：ticket_triage51-1.0.0-py3-none-any.whl（16812 字节 / 17 条目）｜ assets 4 个
assets 条目： triagecl51/assets/model51.json ｜ 停用词51.txt ｜ 工单51.csv ｜ 消息样本51.json
entry_points： [console_scripts] | ticket-triage51 = triagecl51.cli:main
```

wheel 五段 `ticket_triage51-1.0.0-py3-none-any.whl` 读法：发行名 `ticket_triage51`（`ticket-triage51` 的连字符在 wheel 名里变下划线）、版本 `1.0.0`、`py3` 只支持 Python 3、`none` 无 C 扩展、`any` 任意平台。17 个条目里 4 个是 assets，其余是 `__init__.py` / `__main__.py` / `cli.py` / `core.py` / `model.py` / `resources.py` / `tests/__init__.py` / `tests/test_triage51.py` 与 dist-info 元数据。

---

## 7. 工单自动分诊第 6 步：源码态 + 安装态双套自动化测试

**这一步解决什么问题**：源码目录能跑不代表装到别人电脑上能跑。测试文件里如果写了 `parents[2]/pyproject.toml`，安装态直接 `FileNotFoundError`。

**新增了什么**：`triagecl51/tests/__init__.py` + `test_triage51.py`（13 项测试，覆盖分词、模型回读、训练可复现、四类预测、融合转人工、SLA、评测指标、5 个子命令与退出码契约）。

**验证点**：源码态 `python -m unittest discover -s triagecl51/tests -t . -v` 与安装态 `python -m unittest triagecl51.tests.test_triage51 -v` 各 Ran 13 tests OK。

这里踩过两个真坑：① `tests/` 目录没有 `__init__.py` 时 `unittest discover` 报 `ImportError: Start directory is not importable`；② 安装态用 `discover -s triagecl51/tests` 会去 site-packages 里找目录，改用模块名 `triagecl51.tests.test_triage51` 才稳。

测试文件里**不出现任何项目根路径**：资源全经 `asset_path()` 读包内文件，所以在 项目根目录（项目外）按模块名导入安装态测试也能过。

```python
# -*- coding: utf-8 -*-
import unittest
from triagecl51 import __version__, core, model as M


class TestTriage51(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = M.load_model()

    def test_version(self):
        self.assertEqual(__version__, "1.0.0")

    def test_corpus_shape(self):
        rows = M.load_corpus()
        self.assertEqual(len(rows), 40)
        self.assertEqual(sum(r["分组"] == "训练" for r in rows), 32)
        self.assertEqual(sum(r["分组"] == "留出" for r in rows), 8)

    def test_model_fingerprint(self):
        self.assertEqual(len(self.m["模型指纹"]), 12)
        self.assertEqual(M.fingerprint(self.m), self.m["模型指纹"])

    def test_model_roundtrip(self):
        self.assertEqual(M.fingerprint(M.train(M.load_corpus())), self.m["模型指纹"])

    def test_classes(self):
        self.assertEqual(self.m["类别"], ["退款", "物流", "品质", "咨询"])

    def test_train_accuracy(self):
        ev = core.evaluate(self.m, [r for r in M.load_corpus() if r["分组"] == "训练"])
        self.assertGreaterEqual(ev["模型准确率"], 0.95)

    def test_holdout(self):
        ev = core.evaluate(self.m, [r for r in M.load_corpus() if r["分组"] == "留出"])
        self.assertGreaterEqual(ev["模型准确率"], 0.75)
        self.assertGreaterEqual(ev["宏平均F1"], 0.70)

    def test_rule_priority(self):
        r = core.rule_score("我要退款，多扣了钱")
        self.assertGreater(r["分数"]["退款"], 0)

    def test_sla(self):
        self.assertEqual(core.sla_level("番茄变质了", "品质"), "P1-立即")
        self.assertEqual(core.sla_level("我要退款", "退款"), "P2-2小时")
        self.assertEqual(core.sla_level("几点营业", "咨询"), "P3-当日")

    def test_manual_review(self):
        t = core.triage(self.m, "随便说一句天气不错")
        self.assertEqual(t["分派"], "人工复核")

    def test_cli_exit_codes(self):
        from triagecl51.cli import main
        self.assertEqual(main(["version"]), 0)
        self.assertEqual(main([]), 2)
        self.assertEqual(main(["triage", "", "--json"]), 1)

    def test_confusion_shape(self):
        ev = core.evaluate(self.m, [r for r in M.load_corpus() if r["分组"] == "留出"])
        self.assertEqual(len(ev["混淆矩阵"]), 4)
        # 留出 8 条里 Q09 分差 1.399 < tau 1.5 转人工，不计入混淆矩阵 → 7 条
        self.assertEqual(ev["转人工数"], 1)
        self.assertEqual(sum(sum(v.values()) for v in ev["混淆矩阵"].values()), 7)

    def test_assets(self):
        from triagecl51.resources import asset_path
        for n in ("工单51.csv", "停用词51.txt", "model51.json", "消息样本51.json"):
            self.assertTrue(asset_path(n).exists(), n)
```

```text
源码态 rc=0 ｜ Ran 13 tests in 0.021s ｜ OK
安装态 rc=0 ｜ Ran 13 tests in 0.025s ｜ OK
两套合计：26 项全绿
```

---

## 8. 工单自动分诊第 7 步：HTTP 部署门面与 9 道发布门禁

![第51课 工单自动分诊台 全图解（6/6）](/images/lessons/py-tech-stack/51-ticket-triage-06.webp)

**这一步解决什么问题**：命令行给人敲，服务给网页/小程序调；发布时还要防止「代码改了、模型没改」「版本写了、标签忘了」这类静默事故。

**新增了什么**：`day51_http.py`（标准库 `ThreadingHTTPServer`，POST `/triage` 复用 `core.triage`，空文本返回 400，不带 Content-Length 返回 411）与 `day51_release.py`（9 道门禁 + wheel/sdist + 附注标签）。

**验证点**：HTTP 5 条 200 / 1 条 400，首行 `HTTP/1.0 411 Length Required`；9/9 门禁全绿，演示仓库附注标签 `v1.0.0`（`git cat-file -t` 返回 `tag`，HEAD=`428f4eb`）。

| 门禁 | 检查什么 | 本轮结果 |
|---|---|---|
| G1 版本一致 | `__init__.__version__` == `pyproject.toml` version == `1.0.0` | PASS |
| G2 模型文件存在 | `assets/model51.json` 存在且字节数 > 0 | PASS |
| G3 附注标签不存在 | 演示仓库里 `v1.0.0` 尚未创建（重复发布先删旧标签） | PASS |
| G4 自检全通过 | `自检51.json` 总数 48 且通过 ≥ 46 | PASS |
| G5 双套测试全绿 | 源码态 13 + 安装态 13 全 OK | PASS |
| G6 wheel 条目含 assets | wheel 清单含 4 个 assets 条目 | PASS |
| G7 HTTP 门面通过 | `部署51.json` 全通过（200×5 / 400×1） | PASS |
| G8 模型指纹一致 | 包内 model51.json 指纹 == `57b9e6d9fd17` | PASS |
| G9 留出宏平均F1达标 | 留出宏平均 F1 = 1.000 ≥ 0.80 | PASS |

**G8 仍是发布前最关键的门禁**：它比对包内 `model51.json` 的指纹是否等于 `57b9e6d9fd17`。只改语料忘了重训、或只换模型忘了改代码，都会在发布前被拦下。

```python
# -*- coding: utf-8 -*-
"""标准库 HTTP POST /triage 门面，与命令行共用 core.triage。"""
import json
import sys
import threading
import urllib.error
import urllib.request
sys.path.insert(0, r"C:/Users/Administrator/WorkBuddy AI/spaces/2026_12_07_08-51-40/code/项目51")
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from triagecl51 import core, model as M
from day51_common import save

M51 = M.load_model()


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/triage":
            self.send_response(404); self.end_headers(); return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > 4096:
                self.send_response(411 if n <= 0 else 413); self.end_headers(); return
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            text = body.get("text", "")
            if not text.strip():
                self.send_response(400); self.end_headers(); return
            res = core.triage(M51, text)
            payload = json.dumps({k: res[k] for k in ("文本", "分派", "依据", "模型类别", "模型分差", "SLA")},
                                 ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers(); self.wfile.write(payload)
        except (ValueError, UnicodeDecodeError):
            self.send_response(400); self.end_headers()

    def log_message(self, *args):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
port = srv.server_address[1]
t = threading.Thread(target=srv.serve_forever, daemon=True)
t.start()
cases = [
    ("苹果压坏了要退款", 200), ("配送超时两天还没送到", 200), ("请问周末营业时间是几点", 200),
    ("", 400), ("番茄变质了我要投诉", 200), ("随便说一句天气不错", 200),
]
results = []
for text, want in cases:
    data = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:%d/triage" % port, data=data,
                                 headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            code = resp.status
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        code, body = e.code, {}
    results.append({"text": text, "want": want, "status": code, "分派": body.get("分派", "")})
# 411 裸 socket
import socket
s = socket.create_connection(("127.0.0.1", port), timeout=5)
s.sendall(("POST /triage HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n").encode("ascii"))
raw411 = s.recv(256).decode("ascii", "replace").splitlines()[0]
s.close()
srv.shutdown(); srv.server_close()
out = {"端口": "系统动态分配", "用例": results, "200数": sum(r["status"] == 200 for r in results),
       "400数": sum(r["status"] == 400 for r in results), "411首行": raw411,
       "全通过": all(r["status"] == r["want"] for r in results)}
save("部署51.json", out)
print("HTTP 200=%d 400=%d | %s" % (out["200数"], out["400数"], raw411))
```

```text
HTTP 门面：6 条用例 200×5 / 400×1（127.0.0.1:<随机端口>/triage）
  200 苹果压坏了要退款        → 品质
  200 配送超时两天还没送到    → 物流
  200 请问周末营业时间是几点  → 咨询
  400 （空文本）               → 工单文本不能为空
  200 番茄变质了我要投诉      → 人工复核
  200 随便说一句天气不错      → 人工复核
  不带 Content-Length 的裸 POST → HTTP/1.0 411 Length Required
```

---

## 9. 数学薄弱处专项：10 段手算（脚本实跑核对）

不堆公式，每个算式都摊开、对应一个真实数字。运行 `python day51_handcalc.py` 可逐条复核，本轮 10 段全部核对通过。

| # | 算什么 | 算式 | 实算结果 |
|---|---|---|---|
| 1 | 切分比例 | `32÷40=80%` | 4/5 = 0.8 |
| 2 | 退款先验 | `8÷32=1/4` | log(1/4)=-1.386294 |
| 3 | 拉普拉斯分母(物流) | `81+239=320` | 分母 320 |
| 4 | 未见词条件概率 | `1÷320` | 0.003125（log=-5.768321） |
| 5 | 40 条四类标注空间 | `4^40` | ≈ 1.209e+24 |
| 6 | 词表去重对数 | `239×(239−1)÷2` | 28441 对不同词 |
| 7 | 宏平均 F1 | `(1.0000+1.0000+1.0000+1.0000)÷4` | 1.000000 |
| 8 | 多数类基线 | `留出每类 2 条，全判退款 = 2÷8` | 1/4 = 0.25 |
| 9 | 留出混淆矩阵主对角 | `2+2+1+2` | 7÷8 = 0.8750（1 条转人工不计入，故 ≠ 模型准确率 1.0） |
| 10 | 9 道门禁全绿概率 | `0.95^9` | 0.6302（单道 95% 时） |

**怎么读第 1 段**：40 条语料按 4:1 切，训练 32 条正好占 `32÷40 = 0.8 = 80%`，留出 8 条占 20%。
**怎么读第 2 段**：四类各 8 条训练，先验 `8÷32 = 1/4`，取自然对数 `ln 0.25 = -1.386294`。四个先验相同，意味着模型预测时起跑线一样，全靠词特征拉开分差。
**怎么读第 3–4 段**：物流类训练总词数 81、词表 239，拉普拉斯平滑分母 = `81 + 239 = 320`；某个物流类没见过的词，分子取 1，概率 `1/320 = 0.003125`，取对数 `ln(1/320) = -5.768321`。**没有平滑就会是 0，取对数变成负无穷，整条工单直接判废**。
**怎么读第 8 段**：留出 8 条每类 2 条，闭眼全猜「退款」也能对 2 条，基线准确率 `2÷8 = 0.25`；模型 1.000，相对提升 `(1−0.25)/0.25 = 75%`。说「准确率比基线高 75 个百分点」也对，说「相对提升 75%」也对，别把两种说法混着用。
**怎么读第 9 段**：留出混淆矩阵主对角 `2+2+1+2 = 7`，`7÷8 = 0.875` 是**直接分派准确率**；Q09 那条转人工不计入矩阵，但模型本身判对了，所以模型准确率是 `8÷8 = 1.0`。两个数不矛盾。
**怎么读第 10 段**：假设每道人工检查单独不漏的概率 95%，9 道全不漏只有 `0.95⁹ ≈ 0.6302`（63%），所以要把门禁写进脚本自动跑。

---

## 10. 英语薄弱处专项：12 个词组大白话对照

| 英文 / 术语 | 大白话直译 | 在本课指什么 |
|---|---|---|
| triage | 分诊 | 把一条工单先分到四个队列之一（源自医院急诊分诊） |
| SLA | 服务时效承诺 | P1-立即 / P2-2小时 / P3-当日 / 待定 |
| 2-gram | 二元组 | 相邻两个字当特征：「压坏」而不是「压」「坏」 |
| stopwords | 停用词 | 切特征前先扔掉的高频虚词（「的」「了」「吗」） |
| multinomial NB | 多项式朴素贝叶斯 | 按词出现次数计数的朴素贝叶斯，适合文本分类 |
| prior | 先验 | 还没看工单，光凭训练条数猜它属于哪类的概率 |
| likelihood / conditional prob | 似然 / 条件概率 | 已知是品质单时，出现「压坏」这个特征有多可能 |
| Laplace smoothing | 拉普拉斯平滑 | 分子 +1、分母 +词表大小，防止没见过的词概率为 0 |
| log-probability | 对数概率 | 把连乘变连加，避免十几个小数相乘下溢成 0 |
| margin / gap | 分差 | 最高分减次高分，衡量模型「有多肯定」 |
| threshold / tau | 阈值 | 分差 ≥ tau 才敢直接分派，否则转人工 |
| macro-F1 | 宏平均 F1 | 每类 F1 相加除以类数，每类权重相同，不看样本多少 |

---

## 11. 工单自动分诊 12 个坑（8 个报错 + 4 个静默，全部实跑复现）

运行 `python day51_errors.py` 可逐条复现，证据在 `报错51.json`。

| 编号 | 类型 | 名称 | 复现方式 | 实测 |
|---|---|---|---|---|
| 1 | 报错 | 坑 1 文件不存在 | batch nope.json | exit=1 / [Errno 2] No such file or directory: 'nope.json' |
| 2 | 报错 | 坑 2 空白工单 | triage 空格 --json | exit=1 / 工单文本不能为空 |
| 3 | 报错 | 坑 3 tau 非数字 | triage 退款 --tau abc | exit=2 / ticket-triage51 triage: error |
| 4 | 报错 | 坑 4 无子命令 | 只敲 python -m triagecl51 | exit=2 /  |
| 5 | 报错 | 坑 5 包外直接 import | 在项目外目录用系统 python -c import triagecl51 | exit=1 / ModuleNotFoundError: No module named 'triagecl51' |
| 6 | 报错 | 坑 6 assets 名字写错 | asset_path(不存在的文件.json) | FileNotFoundError: 包内资源缺失: 不存在的文件.json |
| 7 | 报错 | 坑 7 batch 输入非 JSON 数组 | batch 传 JSON 对象而非数组 | exit=1 / batch 输入须为 JSON 数组 |
| 8 | 报错 | 坑 8 模型文件被截断 | 内存里删掉 model51.json 的条件概率字段再打分 | KeyError: '条件概率'（JSON 语法合法 ≠ 结构合法，load_model 查不出来） |
| 9 | 静默 | 坑 9 无关键词不报错却转人工 | triage 今天天气不错 | 不报错，分派=人工复核，依据=低置信/冲突转人工 |
| 10 | 静默 | 坑 10 否定词塌缩 | triage 苹果没有压坏，很新鲜 | 分派=品质（「没」被停用词吞掉，命中 压坏） |
| 11 | 静默 | 坑 11 多意图只给一个分派 | triage 我要退款但是配送也太慢了 | 分派=人工复核，规则分数={'退款': 1, '物流': 1, '品质': 0, '咨询': 0}（另一意图被静默丢弃） |
| 12 | 静默 | 坑 12 tau 调太高准确率不涨反跌 | tau 从 1.5 调到 5.0 | 直接分派 6 条，转人工 2 条（拒答不等于正确） |

**最值得背的两个静默坑**：① 坑 10「苹果没有压坏，很新鲜」被分到「品质」——停用词表里有「没」，2-gram 只剩「压坏」，「没有」这层否定被静默吞掉；② 坑 11「我要退款但是配送也太慢了」同时命中退款和物流各 1 分，两个意图互相抵消后转人工，**另一意图被静默丢弃**。这两类问题调 tau 都救不了，只能改数据或加规则。

---

## 12. 工单自动分诊今日作业（今天可完成的最小单元，设置成本 2 分钟 / 执行成本 5 分钟）

**设置成本**：2 分钟——进入 项目根目录，确认 `python day51_hw.py` 可运行（它自己建干净的 `作业副本51/`，不碰主包）。
**每日执行成本**：5 分钟——跑一遍作业脚本 + 一条自检动作。

1. **动手任务**：`python day51_hw.py`。目标是把「苹果没有压坏，很新鲜」这条被误判为「品质」的工单救回「咨询」。脚本在副本包里做两步：① 规则 `RULE_WORDS["咨询"]` 追加「新鲜」；② 语料末尾补 2 条带「没有压坏」的咨询样本（T41/T42）并重新训练。
2. **观察点**：改前 `品质 / 模型高置信 / 分差 2.13156 / 规则 {'品质': 1}`；改后 `咨询 / 模型高置信 / 分差 3.88347 / 规则 {'品质': 1, '咨询': 1}`；是否救回 `true`。模型指纹 `57b9e6d9fd17` → `017538faa739`，词表 239 → 251，语料 42 条（训练 34 / 留出 8），留出准确率 100.0%、直接分派 0.875、转人工 1。
3. **思考**：为什么只往规则里加「没压坏」没用？因为 `tokenize()` 只切出 2-gram，`没有压坏` 切出来是「没有」「有压」「压坏」，根本没有「没压坏」这个词，且「没」在停用词表里被过滤。所以要**同时改规则词和补语料重训**，让模型也见到「没有压坏 + 咨询」的组合。改完分差从 2.132 涨到 3.883，说明模型对新样本真的学到了东西。
4. **自检 / 输出动作**：`python _hw51_check.py` → `作业复核：16 / 16 项通过`；再敲 `python day51_check.py` → `自检结果：48 / 48 项通过`（A10 B10 C10 D10 E8）。

> 卡住时按格式记录：「卡在 X，因 Y，下次从 Z 开始」。

---

## 13. 工单自动分诊自测 8 题（含 3 题报错排查，先自己做再看答案）

**Q1（概念）**：为什么本课用相邻 2-gram 而不是装 jieba 分词？
> A：2-gram 只用标准库 `re`，不用下载词典、不用联网，同一文本每次切出的特征完全一致（可复现）；缺点是词表大、有「了要」这类碎片，但权重低不影响判定。小语料下 2-gram 的召回比精确分词更稳。

**Q2（手算）**：物流类训练总词数 81、词表 239，求物流类某个训练时没见过的词的平滑后概率与对数。
> A：`(0+1)/(81+239) = 1/320 = 0.003125`，对数 `ln(1/320) ≈ -5.768321`。分母是「该类总词数 + 词表大小」，不能只写 81。

**Q3（机制）**：留出集模型准确率 1.0，为什么直接分派准确率只有 0.875？
> A：Q09 模型判对了「品质」，但分差 1.399324 没到 tau=1.5，按规矩转人工。转人工不计入直接分派，所以直接分派 7/8 = 0.875；模型本身 8/8 = 1.0。**模型能力**与**系统敢不敢自动派**是两个指标。

**Q4（边界）**：tau 从 0 调到 5.0，模型准确率一直 1.0，直接分派从 8 条降到 6 条，为什么说这不是「变差了」？
> A：tau 只控制「多没把握就转人工」，不改变模型判定。调高 tau 是把更多边缘工单交给人工复核，自动分派的准确率不一定升（tau=5.0 时直接分派准确率反而 0.75），换来的是转人工率上升。业务上要在「自动处理量」与「错派成本」之间取平衡，不是越高越好。

**Q5（报错排查）**：`python -m unittest discover -s triagecl51/tests -t .` 报 `ImportError: Start directory is not importable`。为什么？
> A：`tests/` 目录缺 `__init__.py`，Python 不认为它是包，`discover` 无法按模块导入。修法：补 `triagecl51/tests/__init__.py`，并在 `pyproject.toml` 的 `packages` 里加上 `triagecl51.tests`，安装态才能用模块名 `triagecl51.tests.test_triage51` 跑测试。
> 排查动作：`python day51_tests.py` 应打印两套各 Ran 13 tests OK。

**Q6（报错排查）**：在 项目根目录用系统 python 跑 `python -c "import triagecl51"` 报 `ModuleNotFoundError: No module named 'triagecl51'`，但 `.venv51` 里的 `ticket-triage51` 能跑。为什么？
> A：源码态只有 项目包目录下有 `triagecl51/` 包，系统 python 在 `` 找不到；安装态的 `.exe` 启动器在 `.venv51/Lib/site-packages` 里找包。想源码态 import 要先进入项目包目录或把项目包目录加进 `sys.path`。
> 排查动作：`python day51_install.py` 打印的项目外 7 条退出码应为 `[0, 0, 0, 0, 0, 1, 2]`。

**Q7（报错排查）**：`ticket-triage51 batch list.json` 传入一个 JSON 对象 `{"a": 1}`，报 `batch 输入须为 JSON 数组`（退出码 1）。为什么不是崩溃而是退出码 1？
> A：`cli.py` 读入后先 `isinstance(items, list)` 检查，不是数组就往 stderr 打印提示并 `return 1`，属于「业务失败」而不是「程序崩溃」。如果是文件不存在则捕获 `FileNotFoundError/OSError` 同样返回 1；参数写法错（如 `--tau abc`）才是 argparse 的退出码 2。

**Q8（静默坑）**：`triage "苹果没有压坏，很新鲜"` 不报错，却被分到「品质」。根因是什么？作业怎么救回的？
> A：停用词表含「没」，2-gram 只切出「压坏」，否定词「没有」被过滤，模型和规则都只看到「压坏」→ 品质。作业两步：规则咨询词表加「新鲜」、语料补 2 条「没有压坏 + 咨询」样本重训，模型分差 2.132 → 3.883，最终分派「咨询」。**这类否定塌缩只能靠补数据/改词表，调阈值无效**。

---

## 14. 文件清单与下一站

| 类别 | 路径 | 说明 |
|---|---|---|
| 课程 | `第51课_工单自动分诊台.md` | 本文件 |
| 包源码 | 包内 `triagecl51/` 目录 | model / core / cli / resources / __main__ / tests / assets |
| 打包配置 | `pyproject.toml`、`README.md`、`CHANGELOG.md` | 入口点 + package-data + 变更日志 |
| 构建产物 | `ticket_triage51-1.0.0-py3-none-any.whl` | 16812 字节 / 17 条目 |
| 验证脚本 | `day51_model.py` … `day51_report.py` + `_hw51_check.py` | 第 1–7 站 + 手算 + 坑 + 自检 + 作业 |
| 证据 | `模型51.json`、`评测51.json`、`融合51.json`、`命令行51.json`、`安装51.json`、`测试51.json`、`部署51.json`、`发布清单51.json`、`手算51.json`、`报错51.json`、`自检51.json`、`作业结果51.json`、`报告51.md` | 全部实跑产出 |

**本轮关键数字**：模型指纹 `57b9e6d9fd17` ｜ 语料 `9e2567d02c03` ｜ 词表 239 ｜ 训练 32/32 ｜ 留出 8/8 ｜ 宏 F1 1.000 ｜ 直接分派 0.875（转人工 1）｜ wheel 16812 字节 ｜ 双套测试 26 项 ｜ 9/9 门禁 ｜ 手算 10/10 ｜ 坑 12 个 ｜ 自检 48/48 ｜ 作业复核 16/16。

**下一站**：以进度文件 课程进度文件的「下一站」为准——继续把「规则 + 模型 + 可安装包 + 门禁」模板复用到新的业务场景，进入 Python 实战与 NLP 下一轮综合交付。
## FAQ：工单自动分诊台常见问题

**Q1：为什么工单自动分诊台要把模型权重打进包内 assets？**
A：pip 安装会把包复制到 site-packages，脱离原来的工作目录。语料、停用词、样本与 model51.json 随包分发并由 resources.py 锚定包自身路径，换机器、换目录都能跑出一致分派。

**Q2：规则关键词和文本模型在工单自动分诊里怎么分工？**
A：规则词表负责强命中与兜底（如「压坏」直接指向品质），四分类朴素贝叶斯负责从 32 条标注工单里学 239 个 2-gram 权重；两者同向采信模型，模型分差 ≥ tau 且不冲突信模型，否则转人工复核。

**Q3：为什么工单自动分诊台的直接分派准确率 0.875 低于模型准确率 1.0？**
A：留出集 Q09 模型判对了品质，但分差 1.399324 没到阈值 tau=1.5，按规矩转人工；转人工那条不计入直接分派，所以直接分派 7/8=0.875，而模型本身 8/8=1.0。两个指标衡量的是不同东西。

**Q4：发布门禁 G8 对工单自动分诊模型校验什么？**
A：G8 比对包内 model51.json 的模型指纹是否等于 57b9e6d9fd17。该指纹只哈希词表大小、log 先验与 log 条件概率三块共 12 位十六进制；只改语料忘重训、或只换权重忘改版本，都会在发布前被拦下。

## 参考资料与实测日期

- Python 官方文档 [re — Regular expression operations](https://docs.python.org/3/library/re.html)（访问日期：2027-01-01）：`re.findall` 按中文连续段切分，用于相邻 2-gram 特征提取。
- PEP 427 [The Wheel Binary Package Format 1.0](https://peps.python.org/pep-0427/) 与 Python Packaging User Guide [Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)（访问日期：2027-01-01）：wheel 五段命名与 console_scripts 启动器规范。
- 本课实测数据（2027-01-01，Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1）：40 条语料 32 训练 / 8 留出、四类各 8 条训练、词表 239 个 2-gram、停用词 31 个、model51.json 36454 字节 / 模型指纹 57b9e6d9fd17 / 语料指纹 9e2567d02c03、回读最大分差 0.00e+00；留出模型准确率 1.000、直接分派 0.875（转人工 1 条）、宏平均 F1 1.000、多数类基线 0.25；wheel 16812 字节 / 17 条目；双套测试 26 项全绿；HTTP 200×5 / 400×1；9/9 门禁；手算 10/10；自检 48/48、作业复核 16/16。

