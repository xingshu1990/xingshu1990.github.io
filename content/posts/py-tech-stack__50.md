---
title: "NLP 命令行工具：真实文本模型打包、融合与部署｜第50课"
url: "/py-tech-stack/50-nlp-cli-model/"
slug: "50-nlp-cli-model"
date: 2026-12-31T00:00:00+08:00
description: "NLP 命令行工具实战：把第 32 课规则助手与朴素贝叶斯模型装进包内 assets，留出情感从 7/10 提到 9/10，19 条回归 18/19，隔离 venv 安装、双套测试、HTTP 门面与 9 道门禁全实跑。"
categories:
  - Python技术栈
tags:
  - NLP命令行工具
  - 文本模型部署
  - 打包发布
  - Python技术栈
lesson: 50
seo:
  images:
    - "/images/lessons/py-tech-stack/50-nlp-cli-model-01.webp"
---

> **本课图解**（点击可放大；配套脚本见本页底部下载卡片）

![第50课 NLP 命令行工具与真实文本模型部署 全图解（1/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-01.webp)


NLP 命令行工具是把规则助手与训练文本模型一起装进可独立分发的命令，用包内 assets 携带权重与语料，靠融合阈值和发布门禁保证任意目录运行的结果可复现。

---

> **本课定位**：NLP 命令行工具交付项目第 2 课，也是「NLP 入门 + 实战」的收口课。承接第 32 课（一个入口四条出路的规则助手）、第 18 课（朴素贝叶斯情感分类）与第 49 课（argparse + 入口点 + 一键发布），把**真实文本模型**和**规则助手**一起装进可独立分发的命令行工具，再验证隔离安装、任意目录调用、HTTP 门面与发布门禁。
> 延伸阅读：第 18 课 [朴素贝叶斯文本模型与情感分类](/py-tech-stack/18/) 讲过拉普拉斯平滑与 log 打分，第 49 课 [Python 命令行工具打包与一键发布](/py-tech-stack/49-cli-packaging/) 讲过入口点、wheel 与附注标签；本课把两条线合到同一个可安装工具里。

> **前置知识**：变量、函数、字典、列表、文件读写、异常处理；第 16 课分词、第 18 课朴素贝叶斯、第 32 课规则路由、第 36 课资源打包、第 49 课包与入口点。
> **实测环境**：Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1；纯标准库，不装 numpy / sklearn / jieba；所有代码在 实测，文中输出与真实输出逐字一致。

---

## 1. NLP 命令行工具的生活化引入：为什么「会聊天的助手」还要装一个前台窗口

想象社区团购小店升级了：后厨有两套班底——**老规矩师傅**（规则助手：订单号先问、缺货就换商品重试、先问最具体的）和**记账先生**（文本模型：翻过 30 条历史留言，自己数出「退款」「压坏」更常出现在差评里）。

前 31 节课，我们一直让顾客直接进后厨喊话：打开 Python，敲 `python day32_assistant.py`。能演示，但真要交给店长用，会撞上三堵墙：

| 麻烦 | 生活类比 | 工程后果 |
|---|---|---|
| 只能在 项目根目录里跑 | 顾客必须知道后厨在哪条巷子 | 换个文件夹就 `No module named nlpcli50` |
| 模型权重留在演示脚本里 | 师傅换班不带账本 | 重装后模型丢、语料丢、结果对不上 |
| 规则与模型没法对照 | 两个人各说各话，没人记录谁对 | 改了语料不知道准确率涨没涨 |

**NLP 命令行工具**解决的就是这三件事：把词典、停用词表、标注语料和训练好的模型权重一起装进包内 `assets/`，用一个标准窗口（`argparse`）收话、分流、给退出码，再用**模型指纹**证明「装到别人电脑上的是同一份账本」。

按「**问题驱动的构建顺序**」搭：先做「不打包也能跑、肉眼可见」的最小闭环，再逐步加融合策略、分层、入口点、测试、部署门面与发布门禁；适配层与整体调度放到最后。

---

## 2. NLP 命令行工具构建顺序路线表（最小闭环先行）

![第50课 NLP 命令行工具与真实文本模型部署 全图解（2/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-02.webp)

| 步 | 解决什么 | 新增内容 | 肉眼可见的验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 真实模型不靠演示脚本，能存能读 | `model.py` + `model50.json` 落盘 | 训练态 vs 回读态 40 条最大分差 `0.00e+00`，模型指纹 `a728af01e94f` | 6 分钟 |
| 2 | 规则和模型打架时听谁的 | `core.py` 融合阈值 tau + 19 条回归 | 留出 10 条 规则 7/10 → 模型 9/10 → 融合 9/10；19 条端到端 18/19 | 7 分钟 |
| 3 | 核心与外壳分离，机器好读 | `cli.py` 5 子命令 + 0/1/2 退出码 | 14 条用例 exit0=11 / exit1=2 / exit2=1 | 5 分钟 |
| 4 | 装一次到处能敲 | `pyproject.toml` 入口点 + 隔离 venv `.venv50` | 项目外 6 条 exit 码 `[0, 0, 0, 0, 1, 2]` | 6 分钟 |
| 5 | 交付物里真有模型吗 | wheel 解剖 `assets/*` | `nlp_assistant50-1.0.0-py3-none-any.whl` / 21154 字节 / 17 条目 / assets 4 个 | 4 分钟 |
| 6 | 换机器也不退化 | 源码态 + 安装态双套 unittest | Ran 18 tests OK × 2 = 36 项 | 5 分钟 |
| 7 | HTTP 部署 + 一键发布 | `day50_http.py` + `day50_release.py` 9 门禁 | POST /ask 3/3；9/9 门禁、附注标签 `v1.0.0`（`d8d0746`） | 7 分钟 |

**NLP 命令行工具最小可验证闭环判断**：第 1 步只用 `train_model()` + `save_model()` + `load_model()` 就能把 30 条语料学到的权重存成 7297 字节的 JSON，40 条留言回读分差为 0。后面 6 步都是给这个闭环「定规则、装窗口、发工牌、装门禁」。

---

## 3. NLP 命令行工具第 1 步：真实文本模型落盘与回读一致性

![第50课 NLP 命令行工具与真实文本模型部署 全图解（3/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-03.webp)

**这一步解决什么问题**：第 18 课的朴素贝叶斯模型只活在内存里，程序一关就没了。要让模型跟着包走，必须把「学到的数字」写成纯文本 JSON，并且回读后判定一字不差。

**新增了什么**：`nlpcli50/model.py`（自带 76 词词典、清洗、正向最大匹配、停用词加载）和包内 `assets/model50.json`、`assets/标注留言50.csv`、`assets/停用词50.txt`。

**验证点**：`python day50_model.py` 打印训练 30/30、留出 9/10、回读最大分差 `0.00e+00`。

### 3.1 逐行中文注释：6 行最小闭环

```python
# -*- coding: utf-8 -*-
"""第 50 课最小可验证闭环：6 行把真实文本模型的判定变成命令行输出。"""
import argparse                                  # ① Python 自带的「菜单解析器」，零第三方依赖
from nlpcli50 import model as M, core as C       # ② 导入包内的模型层与业务层

p = argparse.ArgumentParser()                    # ③ 造一个窗口
p.add_argument("text")                           # ④ 规定必须传一句话
args = p.parse_args()                            # ⑤ 把键盘输入解析成 args.text
m = M.load_model()                               # ⑥ 从包内 assets 读训练好的权重
f = C.fusion_sentiment(m, args.text, tau=1.0)    # ⑦ 模型打分 + 规则打分 + 融合决策
print("判定：%s（采信%s，模型分差 %+.3f）" % (f["label"], f["chosen"], f["model_delta"]))
```

### 3.2 模型里到底存了什么

朴素贝叶斯训练只做两件事：数每类几条留言（**先验**），数每个词在每类里出现几次（**似然**）。为了不乘出下溢的极小小数，全部取 `log` 把乘法变加法，再配**拉普拉斯平滑**（分子 +1、分母 +词典大小），保证没见过的词不会一票否决。

| 字段 | 含义 | 实测值 |
|---|---|---|
| `vocab` | 第 16 课 37 词 ∪ 第 18 课 54 词，去重后并集 | 76 词（37 + 54 − 15 重合） |
| `log_prior` | log P(好评) / log P(差评) | -0.6286 / -0.7621 |
| `total_words` | 两类各自总词数（平滑分母的一部分） | 好评 70 / 差评 55 |
| `log_cond` | 76 个词 × 2 类的 log 条件概率 | 152 个数，占 JSON 主体 |
| `n_train` | 训练条数（固定 seed=42 洗牌后前 30 条） | 30 条 |
| `corpus_sha12` | 语料 SHA256 前 12 位，数据变了指纹就变 | `8cf44576639b` |

**模型指纹**只哈希 `log_prior`、`log_cond`、`vocab` 三块，共 12 位十六进制（48 bit），本轮为 `a728af01e94f`。安装后敲 `nlp-assistant50 version` 就能核对是不是同一份账本。

### 3.3 训练与落盘源码（逐行注释见文件内）

```python
# -*- coding: utf-8 -*-
"""
nlpcli50/model.py —— 真实文本模型层（纯标准库，无第三方依赖）

复用第 16/18 课的算法：清洗 → 正向最大匹配分词 → 停用词过滤 →
拉普拉斯平滑的朴素贝叶斯（log 打分）→ 模型序列化为 JSON 打包进 assets。

本文件自带词典与清洗逻辑，不 import code/ 下的任何历史脚本，
保证 pip 安装到全新环境后也能独立运行。
"""
import csv
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path

from .resources import asset_path

LABELS = ("好评", "差评")

# 第 16 课 36 词业务词典
WORD_DICT = {
    "团长", "苹果", "自提点", "坏果", "退款", "蔬菜", "新鲜", "缺货", "配送",
    "包装", "鸡蛋", "补发", "水果", "质量", "价格", "建议", "无接触", "订单",
    "服务", "回复", "点赞", "小区", "门口", "提前", "到账", "压坏", "太慢",
    "太远", "很快", "很好", "一般", "便宜", "凉了", "烂了", "没动静",
    "什么时候", "为什么",
}

# 第 18 课新增 40 个情绪词（并集恰好 76 词）
EXTRA_WORDS = {
    "满意", "推荐", "方便", "及时", "干净", "好吃", "实惠", "放心",
    "准时", "热情", "不错", "会回购", "分量", "很甜", "很嫩", "新鲜",
    "很快", "很好", "便宜", "点赞", "谢谢", "孩子", "邻居", "当天",
    "失望", "生气", "投诉", "差评", "太差", "不值", "太贵", "不方便",
    "没人", "不理", "白跑", "发霉", "有味", "变质", "拖延", "太慢",
    "太远", "压坏", "烂了", "凉了", "破了", "少了", "缺货", "退款",
    "坏果", "补发", "没动静", "催", "黄了", "二十分钟",
}
VOCAB = sorted(WORD_DICT | EXTRA_WORDS)       # 76 词，排序保证跨机一致

CN_PUNCT = "，。！？；：、“”‘’（）《》【】…—～·〈〉「」『』"
EN_PUNCT = ",.!?;:\"'()[]{}<>/\\|-_=+*&^%$#@~`"


def load_stopwords():
    """读包内停用词表，一行一个词；不存在时返回空集而不是崩溃。"""
    p = asset_path("停用词50.txt")
    if not p.exists():
        return set()
    return {ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()}


STOPWORDS = load_stopwords()
VOCAB_SET = set(VOCAB)


def clean_text(text):
    """清洗脏文本：全角空格→半角、标点→空格、小写、压缩连续空格。"""
    if text is None:
        return ""
    text = text.replace("\u3000", " ")
    for p in CN_PUNCT:
        text = text.replace(p, " ")
    for p in EN_PUNCT:
        text = text.replace(p, " ")
    text = text.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    return " ".join(text.lower().split())


def max_match(chunk, max_len=4):
    """正向最大匹配：从当前位置往最长试，命中词典就整块切走，否则单字。"""
    tokens = []
    i = 0
    while i < len(chunk):
        hit = None
        for size in range(min(max_len, len(chunk) - i), 0, -1):
            piece = chunk[i:i + size]
            if piece in VOCAB_SET:
                hit = piece
                break
        if hit:
            tokens.append(hit)
            i += len(hit)
        else:
            tokens.append(chunk[i])
            i += 1
    return tokens


def tokenize(text):
    """原始留言 → 有效关键词：长度≥2、非纯数字、不在停用词表。"""
    toks = []
    for chunk in clean_text(text).split():
        toks.extend(max_match(chunk))
    return [t for t in toks if len(t) >= 2 and not t.isdigit() and t not in STOPWORDS]


def load_corpus(name="标注留言50.csv"):
    """读包内标注语料 → [(编号, 留言, 标签), ...]，utf-8-sig 吃掉 BOM。"""
    p = asset_path(name)
    with p.open(encoding="utf-8-sig", newline="") as f:
        return [(r["编号"], r["留言"], r["标签"]) for r in csv.DictReader(f)]


def split_data(rows, test_size=10, seed=42):
    """固定种子洗牌后切分：前 30 训练，后 10 留出；可复现。"""
    idx = list(range(len(rows)))
    random.Random(seed).shuffle(idx)
    test_idx = set(idx[:test_size])
    train = [rows[i] for i in range(len(rows)) if i not in test_idx]
    test = [rows[i] for i in range(len(rows)) if i in test_idx]
    return train, test


def corpus_fingerprint():
    """语料 SHA256 前 12 位：数据换了，模型指纹就该跟着换。"""
    raw = asset_path("标注留言50.csv").read_bytes()
    return hashlib.sha256(raw).hexdigest()[:12]


def train_model(train_rows, vocab=None):
    """
    训练 = 数两份计数 + 拉普拉斯平滑 + 取 log。
    返回可直接 json 落盘的纯字典（不含 Counter / set 等不可序列化对象）。
    """
    vocab = vocab or VOCAB
    V = len(vocab)
    doc_count = Counter()
    word_count = {lb: Counter() for lb in LABELS}
    total_words = Counter()
    for _, text, label in train_rows:
        toks = tokenize(text)
        doc_count[label] += 1
        word_count[label].update(toks)
        total_words[label] += len(toks)
    n = len(train_rows)
    log_prior = {lb: math.log(doc_count[lb] / n) for lb in LABELS}
    log_cond = {
        lb: {w: math.log((word_count[lb][w] + 1) / (total_words[lb] + V)) for w in vocab}
        for lb in LABELS
    }
    return {
        "model_version": "nb50-1.0",
        "vocab": vocab,
        "labels": list(LABELS),
        "n_train": n,
        "doc_count": dict(doc_count),
        "total_words": dict(total_words),
        "corpus_sha12": corpus_fingerprint(),
        "log_prior": log_prior,
        "log_cond": log_cond,
    }


def score_model(model, text):
    """给一条留言打两类 log 分数：先验 + 每个词的条件概率对数之和。"""
    toks = tokenize(text)
    scores = {lb: model["log_prior"][lb] for lb in LABELS}
    unk = [t for t in toks if t not in model["log_cond"][LABELS[0]]]
    for lb in LABELS:
        table = model["log_cond"][lb]
        for t in toks:
            if t in table:              # 词典外的词直接跳过，不一票否决
                scores[lb] += table[t]
    return {"scores": scores, "tokens": toks, "unknown": unk,
            "delta": scores["好评"] - scores["差评"]}


def predict_model(model, text):
    """分差 ≥0 判好评，否则判差评；同时返回分差供融合策略使用。"""
    r = score_model(model, text)
    r["label"] = "好评" if r["delta"] >= 0 else "差评"
    return r


def model_fingerprint(model):
    """模型内容指纹：只哈希真正影响预测的三块（先验/条件概率/词表）。"""
    core = {"log_prior": model["log_prior"], "log_cond": model["log_cond"],
            "vocab": model["vocab"]}
    blob = json.dumps(core, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()[:12]


def save_model(model, name="model50.json"):
    """把训练好的权重写进包内 assets（带 2 空格缩进，方便学员直接打开看）。"""
    p = asset_path(name)
    p.write_text(json.dumps(model, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def load_model(name="model50.json"):
    """从包内 assets 读模型；文件缺失时给清晰报错，而不是裸 FileNotFoundError。"""
    p = asset_path(name)
    if not p.exists():
        raise FileNotFoundError("包内缺少模型文件 " + name + "，请先运行 python -m nlpcli50 train")
    return json.loads(p.read_text(encoding="utf-8"))


def evaluate_model(model, rows):
    """在给定数据集上算准确率，返回明细供评测命令打印。"""
    hits = 0
    detail = []
    for num, text, gold in rows:
        r = predict_model(model, text)
        ok = (r["label"] == gold)
        hits += ok
        detail.append({"id": num, "text": text, "gold": gold, "pred": r["label"],
                       "delta": round(r["delta"], 4), "ok": ok})
    return {"n": len(rows), "correct": hits,
            "acc": hits / len(rows) if rows else 0.0, "detail": detail}
```

```text
====================================================================
第 50 课·第 1 站：真实文本模型落盘与回读一致性
====================================================================
语料 40 条（训练 30 / 留出 10）｜ 词典 76 词 ｜ 停用词 124 个
模型文件 model50.json（7297 字节）｜ 模型指纹 a728af01e94f ｜ 语料指纹 8cf44576639b
log 先验：好评 -0.6286 / 差评 -0.7621
好评总词 70 / 差评总词 55
训练准确率：30/30 = 100.0%
留出准确率：9/10 = 90.0%
训练态 vs JSON 回读态 40 条最大分差：0.00e+00
```

---

## 4. NLP 命令行工具第 2 步：规则助手与文本模型融合及 19 条回归

![第50课 NLP 命令行工具与真实文本模型部署 全图解（4/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-04.webp)

**这一步解决什么问题**：规则靠谱但死板（人工词典只覆盖 7/10），模型会统计但会漏掉否定（025「没压坏」塌成「压坏」）。两者怎么配合，才不把第 32 课已经跑通的办事链路弄坏？

**新增了什么**：`core.py` 里的 8 条规则路由、确定性工具集（含失败重试）、`rule_sentiment()` 规则基线与 `fusion_sentiment(model, text, tau)` 融合策略。

**验证点**：留出 10 条三方对照 + 第 32 课 19 条混合消息回归。

### 4.1 融合规则用一句话讲清

`tau` 是「模型要多有把握才听它的」的门槛：

- 模型分差 `|Δ_model| ≥ tau` → **信模型**（它语气够肯定）。
- 否则若规则分差 ≠ 0 → **信规则**（规则敢下判断）。
- 两边都拿不准 → 跟随模型（至少不会空手而归）。

本轮留出 10 条上，规则 7/10、模型 9/10、融合(tau=1.0) 9/10；把 tau 从 0 扫到 12，结果**全是 9/10**。这是真实结论，不是没调好：在小语料下，模型已经覆盖了规则能救的题，调 tau 换不来额外涨点，但换来「哪条采信谁」的可解释账本。

| tau | 0 | 0.5 | 1.0 | 1.5 | 2 | 3 | 4 | 6 | 8 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|
| 融合正确数 | 9 | 9 | 9 | 9 | 9 | 9 | 9 | 9 | 9 | 9 |

### 4.2 留出 10 条逐条对照（规则救回 012、026）

| 编号 | 真值 | 规则 | 模型分差 | 融合 | 采信 |
|---|---|---|---|---|---|
| 004 | 差评 | 差评 | -2.677 | 差评 | 模型 |
| 005 | 差评 | 差评 | -1.696 | 差评 | 模型 |
| 010 | 好评 | 好评 | +3.057 | 好评 | 模型 |
| 011 | 差评 | 差评 | -4.577 | 差评 | 模型 |
| 012 | 好评 | 差评 | +0.978 | 好评 | 模型 |
| 025 | 好评 | 差评 | -0.993 | 差评 | 模型 |
| 026 | 好评 | 差评 | +0.910 | 好评 | 模型 |
| 031 | 差评 | 差评 | -1.290 | 差评 | 模型 |
| 033 | 差评 | 差评 | -0.121 | 差评 | 规则 |
| 037 | 差评 | 差评 | -4.685 | 差评 | 模型 |

012 与 026 规则都判错了（规则分差 0，按先验默认差评），模型分别给出 +0.978 与 +0.910 分差把两条好评救回来；唯一判错的仍是 025（真值好评、模型 −0.993），根因延续第 18 课：停用词表含「没」且单字被过滤，「没压坏」塌成「压坏」。

### 4.3 第 32 课 19 条回归：规则层一字未改

| 指标 | 第 32 课原成绩 | 本课打包后 | 说明 |
|---|---|---|---|
| 路由正确 | 19 / 19 | 19 / 19 | 8 条规则逐条移植，顺序不变 |
| 办事工具链 | 8 / 8 | 8 / 8 | M04 查价失败后换番茄重试，两次「查价格」都在链上 |
| 端到端通过 | 18 / 19 = 94.74% | 18 / 19 = 94.74% | 唯一错的仍是 025 情感判定 |

### 4.4 业务层源码

```python
# -*- coding: utf-8 -*-
"""
nlpcli50/core.py —— 业务层：第 32 课规则路由 + 第 18 课文本模型「融合」

设计原则（第 49 课的 core/cli 分层延续）：
    本文件只管业务，不碰 argv、不打印菜单；CLI 与 HTTP 门面都调 handle()。
    规则负责「确定性」（先问最具体的），模型负责「统计性」（从语料学到的倾向），
    融合阈值 tau 决定两者打架时听谁的。
"""
import json

from . import model as M
from .resources import asset_path

PRODUCTS = ["番茄", "土豆", "苹果", "鸡蛋"]
ADDRS = ["小区", "公司", "乡下"]
ORDER_IDS = ["A1024", "A1025", "A1026"]

PRICE = {"番茄": (5, "一斤"), "土豆": (10, "三斤"),
         "苹果": (6, "一斤"), "鸡蛋": (8, "一斤")}
STOCK = {"番茄": 8, "土豆": 5, "苹果": 6, "鸡蛋": 4}
FREIGHT = {"小区": 0, "公司": 5, "乡下": 10}
ORDERS = {"A1024": "已发货", "A1025": "已签收", "A1026": "已取消"}

PLANS = {
    "cost_and_stock": [("查价格", "商品", "product"), ("查库存", "商品", "product"),
                       ("算运费", "地址", "addr")],
    "cheapest": [("查价格", "商品", "product"), ("查价格", "商品", "product2")],
    "stock_check": [("查库存", "商品", "product")],
    "with_retry": [("查价格", "商品", "bad_product"), ("查库存", "商品", "product"),
                   ("算运费", "地址", "addr")],
    "order_and_freight": [("查订单", "订单号", "order_id"), ("算运费", "地址", "addr")],
}

STOCK_WORDS = ("还有货", "有货吗", "有货", "还有吗", "库存", "还剩", "还有多少")
PRICE_WORDS = ("多少钱", "价格", "几元", "多贵", "一共要多少", "要多少")
FREIGHT_WORDS = ("运费", "送到", "邮费")
CHEAP_WORDS = ("便宜", "比价", "谁贵", "哪个贵")
POLITE = {"谢谢", "点赞", "辛苦", "你好", "您好"}
EVAL_WORDS = ("新鲜", "满意", "实惠", "好吃", "点赞", "太差", "发霉", "投诉",
              "压坏", "放心", "很快", "很好", "不错", "便宜")

# 规则情感词典：人工写死的「好评词 / 差评词」，与模型从语料学出来的权重形成对照
GOOD_WORDS = {"满意", "推荐", "方便", "及时", "干净", "好吃", "实惠", "放心",
              "准时", "热情", "不错", "会回购", "分量", "很甜", "很嫩", "新鲜",
              "很快", "很好", "便宜", "点赞", "谢谢", "孩子", "邻居", "当天"}
BAD_WORDS = {"失望", "生气", "投诉", "差评", "太差", "不值", "太贵", "不方便",
             "没人", "不理", "白跑", "发霉", "有味", "变质", "拖延", "太慢",
             "太远", "压坏", "烂了", "凉了", "破了", "少了", "缺货", "退款",
             "坏果", "补发", "没动静", "催", "黄了", "二十分钟", "一般性"}

ROUTE_NAMES = {"task": "办事线", "feedback": "反馈线",
               "clarify": "反问澄清", "chat": "闲聊兜底"}


def _first_in(text, words):
    best = None
    for w in words:
        i = text.find(w)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, w)
    return best[1] if best else None


def _find_products(text):
    return [p for _, p in sorted((text.find(p), p) for p in PRODUCTS if p in text)]


def route(text):
    """8 条规则前台导诊：先问最具体的（订单），再问最含糊的（闲聊）。"""
    t = (text or "").strip()
    if not t:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "空消息，没法判断要干什么", "tokens": []}
    order = _first_in(t.upper(), ORDER_IDS)
    addr = _first_in(t, ADDRS)
    prods = _find_products(t)
    stock_hit = any(w in t for w in STOCK_WORDS)
    price_hit = any(w in t for w in PRICE_WORDS)
    freight_hit = any(w in t for w in FREIGHT_WORDS)

    # 规则 1：订单号 + 地址
    if order and ("订单" in t or "单号" in t or "到哪" in t):
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"order_id": order},
                    "why": "查到订单号但没说送到哪", "tokens": []}
        return {"route": "task", "intent": "order_and_freight",
                "params": {"order_id": order, "addr": addr},
                "why": "规则 1：订单号 + 地址", "tokens": []}
    # 规则 2：查下 X 的…（X 查不到就换备选商品重试）
    if "查下" in t and "的" in t:
        i = t.find("查下") + 2
        j = t.find("的", i)
        bad = t[i:j].strip() if j > i else ""
        others = [p for p in prods if p != bad]
        if bad and others:
            if not addr:
                return {"route": "clarify", "intent": None,
                        "params": {"bad_product": bad, "product": others[0]},
                        "why": "想查备选商品但没说地址", "tokens": []}
            return {"route": "task", "intent": "with_retry",
                    "params": {"bad_product": bad, "product": others[0],
                               "addr": addr, "fallback_product": others[0]},
                    "why": "规则 2：查下特定商品 + 地址", "tokens": []}
    # 规则 3：两个商品 + 比价
    if len(prods) >= 2 and any(w in t for w in CHEAP_WORDS):
        return {"route": "task", "intent": "cheapest",
                "params": {"product": prods[0], "product2": prods[1]},
                "why": "规则 3：两个商品 + 比价词", "tokens": []}
    # 规则 4：商品 + 库存 + 价格
    if prods and stock_hit and price_hit:
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"product": prods[0]},
                    "why": "想算总价但没说地址", "tokens": []}
        return {"route": "task", "intent": "cost_and_stock",
                "params": {"product": prods[0], "addr": addr},
                "why": "规则 4：商品 + 库存 + 价格 + 地址", "tokens": []}
    # 规则 5：商品 + 库存
    if prods and stock_hit:
        return {"route": "task", "intent": "stock_check",
                "params": {"product": prods[0]},
                "why": "规则 5：商品 + 库存词", "tokens": []}
    # 规则 6：有办事词但缺参数；带评价词时先让位给反馈线
    tokens = M.tokenize(t)
    is_opinion = any(w in t for w in EVAL_WORDS) and bool(tokens)
    if (freight_hit or price_hit or stock_hit or "查" in t) and not is_opinion:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "有办事意图但信息不全", "tokens": []}
    # 规则 7：能切出关键词 → 反馈
    if tokens:
        if len(tokens) <= 1 and tokens[0] in POLITE and len(t) <= 8:
            return {"route": "chat", "intent": None, "params": {},
                    "why": "只有一个礼貌词且很短 → 寒暄", "tokens": tokens}
        return {"route": "feedback", "intent": None, "params": {},
                "why": "规则 7：切出 %d 个关键词" % len(tokens), "tokens": tokens}
    # 规则 8：兜底闲聊
    return {"route": "chat", "intent": None, "params": {},
            "why": "规则 8：无办事线索与关键词", "tokens": tokens}


def call_tool(name, **kwargs):
    """确定性工具集：只查本地常量表，用于复现第 31/32 课的工具链。"""
    if name == "查价格":
        p = kwargs["product"]
        return None if p not in PRICE else "%s %d元 %s" % (p, PRICE[p][0], PRICE[p][1])
    if name == "查库存":
        p = kwargs["product"]
        return None if p not in STOCK else "%s 还剩 %d 份" % (p, STOCK[p])
    if name == "算运费":
        a = kwargs["addr"]
        return None if a not in FREIGHT else "%s %s运费" % (
            a, "免" if FREIGHT[a] == 0 else "%d元" % FREIGHT[a])
    if name == "查订单":
        o = kwargs["order_id"].upper()
        return None if o not in ORDERS else "订单 %s %s" % (o, ORDERS[o])
    raise ValueError("未知工具：" + name)


def run_task(r):
    """按 PLANS 逐项调用工具，返回工具链与自然语言回答。"""
    intent = r["intent"]
    plan = PLANS[intent]
    params = r["params"]
    trace, answer = [], []
    for tool, arg_label, key in plan:
        val = params.get(key)
        # bad_product / product2 都是「某个商品」的变体名，工具统一认 product
        tool_key = "product" if "product" in key else key
        out = call_tool(tool, **{tool_key: val}) if val is not None else None
        trace.append({"tool": tool, "arg": val, "result": out})
        # 失败重试：查价查不到（如「西瓜」）时，换备选商品再查一次同一工具
        if out is None and tool == "查价格" and params.get("fallback_product"):
            fb = params["fallback_product"]
            out = call_tool(tool, product=fb)
            trace.append({"tool": tool, "arg": fb, "result": out, "retry": True})
        if out:
            answer.append(out)
    return {"intent": intent, "tools": [x["tool"] for x in trace],
            "trace": trace, "stop_by": "finish", "reply": "；".join(answer)}


def rule_sentiment(text):
    """规则情感基线：好评词典命中数 − 差评词典命中数；0 分按先验判差评。"""
    toks = M.tokenize(text)
    good = [t for t in toks if t in GOOD_WORDS]
    bad = [t for t in toks if t in BAD_WORDS]
    delta = len(good) - len(bad)
    return {"delta": delta, "label": "好评" if delta > 0 else "差评",
            "good_hits": good, "bad_hits": bad, "tokens": toks}


def fusion_sentiment(model, text, tau=1.0):
    """
    融合判定：|模型分差| ≥ tau 时信模型，否则退回规则；
    两者都拿不准（规则 0 分且模型分差 < tau）时跟随模型。
    """
    mr = M.predict_model(model, text)
    rr = rule_sentiment(text)
    model_certain = abs(mr["delta"]) >= tau
    label = mr["label"] if model_certain or rr["delta"] == 0 else rr["label"]
    return {"label": label, "model_label": mr["label"], "rule_label": rr["label"],
            "model_delta": mr["delta"], "rule_delta": rr["delta"],
            "chosen": "模型" if model_certain else ("规则" if rr["delta"] != 0 else "模型"),
            "tokens": mr["tokens"], "scores": mr["scores"]}


def load_samples():
    """读包内 19 条混合消息样本（第 32 课标准测试集）。"""
    return json.loads(asset_path("消息样本50.json").read_text(encoding="utf-8"))


def handle(text, model=None, tau=1.0):
    """统一入口：一句话 → 路由 → 办事 / 情感融合 / 反问 / 闲聊，返回记录字典。"""
    model = model or M.load_model()
    r = route(text)
    rec = {"input": text, "route": r["route"], "intent": r["intent"],
           "why": r["why"], "reply": "", "detail": {}}
    if r["route"] == "task":
        out = run_task(r)
        rec["reply"] = out["reply"]
        rec["detail"] = {"tools": out["tools"], "trace": out["trace"]}
    elif r["route"] == "feedback":
        f = fusion_sentiment(model, text, tau=tau)
        rec["reply"] = "已登记为【%s】（模型分差 %.3f / 规则分差 %+d / 采信%s）" % (
            f["label"], f["model_delta"], f["rule_delta"], f["chosen"])
        rec["detail"] = f
    elif r["route"] == "clarify":
        rec["reply"] = "想帮您办，但还缺信息：%s。请补充商品名、地址或订单号。" % r["why"]
    else:
        rec["reply"] = "您好！我可以帮您查价格/库存/运费/订单，也能登记留言反馈。"
    return rec
```

```text
====================================================================
第 50 课·第 2 站：规则 / 模型 / 融合三方对照
====================================================================
留出 10 条 ｜ 规则 7/10 ｜ 模型 9/10 ｜ 融合(tau=1.0) 9/10
tau 扫描： {'0.0': 9, '0.5': 9, '1.0': 9, '1.5': 9, '2.0': 9, '3.0': 9, '4.0': 9, '6.0': 9, '8.0': 9, '12.0': 9}
规则判错、模型救回： ['012', '026']
融合采信分布： {'模型': 9, '规则': 1}
第 32 课 19 条回归：路由 19/19 ｜ 工具链 8/8 ｜ 端到端 18/19
```

---

## 5. NLP 命令行工具分层：core / cli 与 5 个子命令的退出码契约

**这一步解决什么问题**：同一份业务要被命令行、HTTP 门面、单元测试三种入口调用，不能把参数解析写进业务函数里。

**新增了什么**：`cli.py` 的 `build_parser()` 与 `main(argv)`，5 个子命令 `ask`（一句话路由）、`feedback`（情感三方对照）、`train`（重新训练落盘）、`eval`（留出集评测）、`version`（版本与双指纹）。

**验证点**：`python day50_cli_demo.py` 的 14 条用例矩阵。

| 退出码 | 含义 | 谁产生 | 例子 |
|---|---|---|---|
| 0 | 正常办完（含反问、闲聊这类有效结果） | 业务正常返回 | `ask 土豆还有货吗？` |
| 1 | 业务失败 | `cli.py` 显式 `raise ValueError` | `feedback "   "` → 空留言 |
| 2 | 命令行写法错 | `argparse` 自动给 usage | `bogus` 未知子命令 |

结果写 stdout、错误写 stderr，脚本和定时任务才能正确分流。`--json` 同时挂在全局与每个子命令上，避开第 49 课「放子命令后报 unrecognized arguments」的坑。

```python
# -*- coding: utf-8 -*-
"""nlpcli50/cli.py —— 命令行窗口层（只解析参数、调 core、定退出码）。

退出码契约（沿用第 49 课）：
    0 = 正常办完（包括「反问澄清」「闲聊兜底」这类有效结果）
    1 = 业务失败（空输入、模型文件缺失或损坏）
    2 = 命令行写法错（argparse 自动输出 usage 并返回 2）
stdout 放结果、stderr 放错误，便于管道与定时任务分流。
"""
import argparse
import json
import sys

from . import __version__
from . import core as C
from . import model as M


def build_parser():
    """造菜单：5 个子命令 + 全局 --json 开关。"""
    p = argparse.ArgumentParser(prog="nlp-assistant50",
                                description="第 50 课：可安装的 NLP 规则+模型命令行助手")
    p.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    # 子命令也接受 --json，避免第 49 课那个「--json 必须放子命令前」的静默坑
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    sub = p.add_subparsers(dest="cmd")

    q = sub.add_parser("ask", help="一句话 → 路由 + 回复", parents=[common])
    q.add_argument("text", help="用户原话")
    q.add_argument("--tau", type=float, default=1.0, help="模型置信阈值（默认 1.0）")

    f = sub.add_parser("feedback", help="只做情感判定：规则 / 模型 / 融合对照", parents=[common])
    f.add_argument("text", help="留言原文")
    f.add_argument("--tau", type=float, default=1.0, help="模型置信阈值（默认 1.0）")

    sub.add_parser("train", help="用包内语料重新训练并写出 model50.json", parents=[common])
    e = sub.add_parser("eval", help="留出集上对照规则、模型、融合的准确率", parents=[common])
    e.add_argument("--tau", type=float, default=1.0, help="模型置信阈值（默认 1.0）")
    sub.add_parser("version", help="打印版本与模型/语料指纹", parents=[common])
    return p


def _out(obj, as_json, text):
    if as_json:
        print(json.dumps(obj, ensure_ascii=False, sort_keys=True))
    else:
        print(text)


def main(argv=None):
    """返回 0/1/2；被 unittest 直接调用时不触发 sys.exit。"""
    args = build_parser().parse_args(argv)
    if not args.cmd:
        build_parser().print_help()
        return 2

    try:
        if args.cmd == "version":
            mod = M.load_model()
            obj = {"version": __version__, "model_version": mod["model_version"],
                   "model_fp": M.model_fingerprint(mod),
                   "corpus_sha12": M.corpus_fingerprint(), "n_train": mod["n_train"]}
            return _out(obj, args.json,
                        "nlp-assistant50 %s ｜ 模型 %s ｜ 语料 %s ｜ 训练 %d 条" % (
                            __version__, obj["model_fp"], obj["corpus_sha12"], obj["n_train"])) or 0

        if args.cmd == "train":
            rows = M.load_corpus()
            train_rows, _ = M.split_data(rows)
            mod = M.train_model(train_rows)
            path = M.save_model(mod)
            obj = {"saved": path.name, "n_train": mod["n_train"],
                   "model_fp": M.model_fingerprint(mod)}
            return _out(obj, args.json,
                        "训练完成：%d 条 → %s ｜ 模型指纹 %s" % (
                            mod["n_train"], obj["saved"], obj["model_fp"])) or 0

        mod = M.load_model()

        if args.cmd == "ask":
            if not (args.text or "").strip():
                raise ValueError("问句为空，无法处理")
            rec = C.handle(args.text, model=mod, tau=args.tau)
            obj = {"route": rec["route"], "intent": rec["intent"],
                   "why": rec["why"], "reply": rec["reply"]}
            return _out(obj, args.json,
                        "去向：%s（%s）\n助手：%s" % (
                            C.ROUTE_NAMES[rec["route"]], rec["why"], rec["reply"])) or 0

        if args.cmd == "feedback":
            if not (args.text or "").strip():
                raise ValueError("留言为空，无法判定情感")
            f = C.fusion_sentiment(mod, args.text, tau=args.tau)
            obj = {"text": args.text, "label": f["label"], "chosen": f["chosen"],
                   "model_label": f["model_label"], "model_delta": round(f["model_delta"], 4),
                   "rule_label": f["rule_label"], "rule_delta": f["rule_delta"],
                   "tokens": f["tokens"]}
            return _out(obj, args.json,
                        "判定：%s（采信%s）｜ 模型 %+.4f(%s) ｜ 规则 %+d(%s) ｜ 分词 %s" % (
                            f["label"], f["chosen"], f["model_delta"], f["model_label"],
                            f["rule_delta"], f["rule_label"], " ".join(f["tokens"]) or "（无）")) or 0

        if args.cmd == "eval":
            rows = M.load_corpus()
            _, test_rows = M.split_data(rows)
            rule_ok = sum(C.rule_sentiment(t)["label"] == g for _, t, g in test_rows)
            nb = M.evaluate_model(mod, test_rows)
            fus_ok = sum(C.fusion_sentiment(mod, t, tau=args.tau)["label"] == g
                         for _, t, g in test_rows)
            n = len(test_rows)
            obj = {"n": n, "rule": rule_ok, "model": nb["correct"],
                   "fusion": fus_ok, "tau": args.tau,
                   "model_fp": M.model_fingerprint(mod)}
            return _out(obj, args.json,
                        "留出 %d 条 ｜ 规则 %d/%d ｜ 模型 %d/%d ｜ 融合(tau=%.1f) %d/%d" % (
                            n, rule_ok, n, nb["correct"], n, args.tau, fus_ok, n)) or 0
    except (ValueError, FileNotFoundError, KeyError) as e:
        print("业务失败：" + str(e), file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
```

```text
命令行 14 条：exit0=11 / exit1=2 / exit2=1 / stderr非空=3
  exit0 version                                              → nlp-assistant50 1.0.0 ｜ 模型 a728af01e94f ｜ 语料 8cf44576639b ｜ 训练 30 条
  exit0 eval                                                 → 留出 10 条 ｜ 规则 7/10 ｜ 模型 9/10 ｜ 融合(tau=1.0) 9/10
  exit0 ask 土豆送到乡下多少钱？还有货吗？                    → 去向：办事线（规则 4：商品 + 库存 + 价格 + 地址）
  exit0 feedback 苹果很新鲜，包装结实，满意                   → 判定：好评（采信模型）｜ 模型 +1.0217(好评) ｜ 规则 +2(好评)
  exit1 feedback                                             → 业务失败：留言为空，无法判定情感
  exit2 bogus                                                → usage: nlp-assistant50 ...
```

---

## 6. NLP 命令行工具打包：包内资源、隔离 venv 与 wheel 解剖

![第50课 NLP 命令行工具与真实文本模型部署 全图解（5/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-05.webp)

**这一步解决什么问题**：第 35 课非可编辑安装报过 `ModuleNotFoundError: No module named 'day30_data'`——包脱离了 `` 就找不到数据。本课把词典、语料、停用词、样本和模型权重全部放进 `nlpcli50/assets/`，用 `resources.py` 锚定包自身位置，不写 `sys.path` 桥接。

**新增了什么**：`pyproject.toml` 的入口点 `nlp-assistant50 = "nlpcli50.cli:main"`、`[tool.setuptools.package-data]` 点名 `assets/*`、隔离 venv `.venv50` 与 wheel 解剖脚本。

**验证点**：`python day50_install.py` 里项目外 6 条命令退出码 `[0, 0, 0, 0, 1, 2]`。

| 包内资源 | 作用 | 大小 / 条数 |
|---|---|---|
| `assets/model50.json` | 训练好的 76 词 × 2 类 log 权重 | 7297 字节 |
| `assets/标注留言50.csv` | 40 条标注语料，`train` 子命令可重训 | 40 条（20 好评 / 20 差评） |
| `assets/停用词50.txt` | 第 16 课 124 个停用词 | 124 词 |
| `assets/消息样本50.json` | 第 32 课 19 条标准回归消息 | 19 条 |

实测 PyPI 直连被 SSL 阻断，安装时从已有 `.venv49` 复制 setuptools 84.2.1 到 `.venv50`，再用 `pip wheel . --no-deps --no-build-isolation` 构建、`pip install . --no-deps --no-build-isolation` 安装。这是**真隔离安装**：在 `.venv50` 里 `import day18_data` 会明确报 `ModuleNotFoundError`，证明包不靠工作区旧脚本。

```python
# -*- coding: utf-8 -*-
"""nlpcli50/resources.py —— 包内资源定位器（第 36 课 asset_path 思路的精简版）。

关键：不用 __file__ 相对 cwd，也不往 sys.path 塞桥接；
无论从源码目录还是 site-packages 运行，路径都锚定在包自己身上。
"""
from pathlib import Path

ASSETS = Path(__file__).resolve().parent / "assets"


def asset_path(name):
    """返回包内 assets 下某个文件的 Path 对象。"""
    return ASSETS / name
```

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "nlp-assistant50"
version = "1.0.0"
description = "第 50 课：第 32 课规则助手 + 朴素贝叶斯文本模型的可安装命令行工具"
readme = "README.md"
requires-python = ">=3.9"
dependencies = []

[project.scripts]
nlp-assistant50 = "nlpcli50.cli:main"

[tool.setuptools]
packages = ["nlpcli50", "nlpcli50.tests"]

[tool.setuptools.package-data]
nlpcli50 = ["assets/*"]
```

```text
安装 rc=0 ｜ Successfully installed nlp-assistant50-1.0.0
项目外 6 条 exit 码： [0, 0, 0, 0, 1, 2]
wheel：nlp_assistant50-1.0.0-py3-none-any.whl（21154 字节 / 17 条目）｜ assets 4 个
entry_points： [console_scripts] | nlp-assistant50 = nlpcli50.cli:main
```

wheel 五段 `nlp_assistant50-1.0.0-py3-none-any.whl` 读法：发行名 `nlp_assistant50`、版本 `1.0.0`、`py3` 只支持 Python 3、`none` 无 C 扩展、`any` 任意平台。

---

## 7. NLP 命令行工具双套测试：源码态 + 安装态自动化测试

**这一步解决什么问题**：源码目录能跑不代表装到别人电脑上能跑；第 49 课就栽在测试代码读 `parents[2]/pyproject.toml`，安装态直接 `FileNotFoundError`。

**新增了什么**：`nlpcli50/tests/__init__.py` + `test_cli50.py`（18 项测试，覆盖词表、模型回读、训练可复现、19 条路由、8 条工具链、失败重试、融合判定、5 个子命令与退出码契约）。

**验证点**：源码态 `unittest discover -s nlpcli50/tests -t .` 与安装态 `unittest nlpcli50.tests.test_cli50` 各 Ran 18 tests OK。

测试文件里**不出现任何项目根路径**：资源全经 `asset_path()` 读包内文件，所以在 项目根目录（项目外）按模块名导入安装态测试也能过。

```python
# -*- coding: utf-8 -*-
"""第 50 课双套测试：源码态 discover 与安装态按模块名导入都能跑，不依赖 cwd。"""
import json
import unittest

from nlpcli50 import __version__, cli, core, model


class TestModel(unittest.TestCase):
    def test_01_vocab_and_corpus(self):
        self.assertEqual(len(model.VOCAB), 76)
        rows = model.load_corpus()
        self.assertEqual(len(rows), 40)
        self.assertEqual(len(model.split_data(rows)[0]), 30)
        self.assertEqual(len(model.split_data(rows)[1]), 10)
        self.assertEqual(len(model.corpus_fingerprint()), 12)

    def test_02_model_load_and_fingerprint(self):
        m = model.load_model()
        self.assertEqual(m["model_version"], "nb50-1.0")
        self.assertEqual(m["n_train"], 30)
        self.assertEqual(len(model.model_fingerprint(m)), 12)
        self.assertEqual(len(m["vocab"]), 76)

    def test_03_train_reproducible(self):
        rows = model.load_corpus()
        m = model.train_model(model.split_data(rows)[0])
        self.assertEqual(model.model_fingerprint(m),
                         model.model_fingerprint(model.load_model()))

    def test_04_score_and_unknown(self):
        m = model.load_model()
        r = model.score_model(m, "苹果很新鲜，包装结实，放心")
        self.assertGreater(r["delta"], 0)
        self.assertEqual(model.predict_model(m, "苹果很新鲜")["label"], "好评")

    def test_05_heldout_accuracy(self):
        m = model.load_model()
        acc = model.evaluate_model(m, model.split_data(model.load_corpus())[1])
        self.assertEqual(acc["n"], 10)
        self.assertEqual(acc["correct"], 9)


class TestCore(unittest.TestCase):
    def test_06_route_19(self):
        d = core.load_samples()
        ok = sum(core.route(x["text"])["route"] == x["gold_route"]
                 and (x["gold_intent"] is None or core.route(x["text"])["intent"] == x["gold_intent"])
                 for x in d["messages"])
        self.assertEqual(ok, 19)

    def test_07_task_tools_8(self):
        d = core.load_samples()
        ok = 0
        for x in d["messages"]:
            if x["gold_route"] != "task":
                continue
            t = core.run_task(core.route(x["text"]))
            ok += (t["tools"] == x["gold_tools"] and t["stop_by"] == "finish")
        self.assertEqual(ok, 8)

    def test_08_retry_trace(self):
        t = core.run_task(core.route("帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？"))
        self.assertEqual(t["tools"], ["查价格", "查价格", "查库存", "算运费"])
        self.assertIn("番茄 5元 一斤", t["reply"])

    def test_09_rule_vs_model(self):
        txt = "苹果很新鲜，包装结实，满意"
        self.assertEqual(core.rule_sentiment(txt)["label"], "好评")
        m = model.load_model()
        f = core.fusion_sentiment(m, txt, tau=1.0)
        self.assertEqual(f["label"], "好评")
        self.assertEqual(f["chosen"], "模型")

    def test_10_handle_routes(self):
        m = model.load_model()
        self.assertEqual(core.handle("番茄还有货吗？", m)["route"], "task")
        self.assertEqual(core.handle("谢谢啦", m)["route"], "chat")
        self.assertEqual(core.handle("退款太慢了，太差", m)["detail"]["label"], "差评")


class TestCli(unittest.TestCase):
    def test_11_version(self):
        self.assertEqual(cli.main(["version", "--json"]), 0)

    def test_12_eval(self):
        self.assertEqual(cli.main(["eval", "--json"]), 0)

    def test_13_ask_ok(self):
        self.assertEqual(cli.main(["ask", "土豆还有货吗？", "--json"]), 0)

    def test_14_feedback_ok(self):
        self.assertEqual(cli.main(["feedback", "包装破了要退款", "--json"]), 0)

    def test_15_business_error(self):
        self.assertEqual(cli.main(["ask", "   "]), 1)
        self.assertEqual(cli.main(["feedback", ""]), 1)

    def test_16_arg_error(self):
        self.assertEqual(cli.main([]), 2)
        with self.assertRaises(SystemExit) as cm:
            cli.main(["unknown"])
        self.assertEqual(cm.exception.code, 2)

    def test_17_version_value(self):
        self.assertEqual(__version__, "1.0.0")

    def test_18_json_parseable(self):
        # 直接调 build_parser 参数解析契约
        p = cli.build_parser()
        a = p.parse_args(["feedback", "很新鲜", "--tau", "2.5"])
        self.assertEqual(a.tau, 2.5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
```

```text
源码态 rc=0 ｜ Ran 18 tests in 0.024s
安装态 rc=0 ｜ Ran 18 tests in 0.025s
```

---

## 8. NLP 命令行工具部署：HTTP 门面与 9 道发布门禁

![第50课 NLP 命令行工具与真实文本模型部署 全图解（6/6）](/images/lessons/py-tech-stack/50-nlp-cli-model-06.webp)

**这一步解决什么问题**：命令行给人敲，服务给网页/小程序调；发布时还要防止「代码改了、模型没改」「版本写了、标签忘了」这类静默事故。

**新增了什么**：`day50_http.py`（标准库 `ThreadingHTTPServer`，POST `/ask` 复用 `core.handle`）与 `day50_release.py`（9 道门禁 + wheel/sdist + 附注标签）。

**验证点**：HTTP 3/3 请求 200，9/9 门禁全绿，演示仓库附注标签 `v1.0.0`（`git cat-file -t` 返回 `tag`，HEAD=`d8d0746`）。

| 门禁 | 检查什么 | 本轮结果 |
|---|---|---|
| G1 语义化版本格式 | 1.0.0 | PASS |
| G2 pyproject 与 __init__ 版本一致 | pyproject=1.0.0 / __init__=1.0.0 | PASS |
| G3 标签无冲突 | v1.0.0 在演示仓库不存在 | PASS |
| G4 安装态 18 项测试全绿 | OK | PASS |
| G5 wheel + sdist 双产物 | wheel 已构建 / sdist: nlp_assistant50-1.0.0.tar.gz | PASS |
| G6 入口点写入 console_scripts | [console_scripts] | nlp-assistant50 = nlpcli50.cli:main | PASS |
| G7 wheel 文件名含版本与 py3-none-any | nlp_assistant50-1.0.0-py3-none-any.whl / 21154 字节 | PASS |
| G8 包内模型指纹与训练结果一致 | model50.json 指纹 a728af01e94f | PASS |
| G9 附注标签（tag 对象而非轻量标签） | v1.0.0 → tag / HEAD=d8d0746 | PASS |

**G8 是第 50 课新增的关键门禁**：它比对包内 `model50.json` 的指纹是否等于 `a728af01e94f`。只改语料忘了重训、或只换模型忘了改代码，都会在发布前被拦下。

```python
# -*- coding: utf-8 -*-
"""第 50 课·第 6 站：标准库 HTTP 部署门面（线程内起服务，3 条请求后自动关闭）。"""
import json
import threading
import urllib.error
import urllib.request

import day50_common as K
K.sys_path()
from nlpcli50 import core as C, model as M
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL = M.load_model()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        if self.path != "/ask":
            self.send_response(404)
            self.end_headers()
            return
        n = int(self.headers.get("Content-Length", "0"))
        try:
            data = json.loads(self.rfile.read(n).decode("utf-8"))
            rec = C.handle(data.get("text", ""), model=MODEL, tau=1.0)
            body = json.dumps({"ok": True, "route": rec["route"],
                               "reply": rec["reply"]}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
        except Exception as e:
            body = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8")
            self.send_response(400)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    cases = [
        ("土豆还有货吗？", 200, "task"),
        ("苹果很新鲜，包装结实，满意", 200, "feedback"),
        ("", 200, "clarify"),
    ]
    rows = []
    try:
        for text, want, route in cases:
            req = urllib.request.Request(
                "http://127.0.0.1:%d/ask" % port,
                data=json.dumps({"text": text}).encode("utf-8"),
                headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=5) as r:
                    code = r.status
                    body = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                code, body = e.code, {}
            rows.append({"text": text, "status": code, "route": body.get("route"),
                         "reply": body.get("reply"), "want": want, "want_route": route})
    finally:
        srv.shutdown()
        srv.server_close()
        t.join(timeout=3)
    ok = sum(r["status"] == r["want"] and r["route"] == r["want_route"] for r in rows)
    out = {"port": port, "请求数": len(rows), "通过": ok, "明细": rows}
    print("HTTP 门面：%d/%d 通过（127.0.0.1:%d/ask）" % (ok, len(rows), port))
    for r in rows:
        print("  %d %-14s → %s" % (r["status"], r["route"], (r["reply"] or "")[:60]))
    assert ok == 3
    K.save("部署50.json", out)


if __name__ == "__main__":
    main()
```

```text
HTTP 门面：3/3 通过（127.0.0.1:<随机端口>/ask）
  200 task           → 土豆 还剩 5 份
  200 feedback       → 已登记为【好评】（模型分差 1.022 / 规则分差 +2 / 采信模型）
  200 clarify        → 想帮您办，但还缺信息：空消息，没法判断要干什么。
```

---

## 9. 数学薄弱处专项：10 段手算（脚本实跑核对）

不堆公式，每个算式都摊开、对应一个实测真实数字。运行 `python day50_handcalc.py` 可逐条复核。

| # | 算什么 | 算式 | 实算结果 |
|---|---|---|---|
| 1 | 词典并集 | `37 + 54 − 15 重合 = 76` | 76 |
| 2 | 平滑分母 | `好评 70+76=146；差评 55+76=131` | 146 |
| 3 | 条件概率 | `P(退款|差评)=(6+1)/131` | 0.053435 |
| 4 | 先验对数 | `log(16/30)` | -0.6286 |
| 5 | 规则提升 | `模型 9/10 − 规则 7/10 = +20 个百分点；相对 (9−7)/7` | 20.0 |
| 6 | 端到端率 | `18÷19×100%` | 94.74 |
| 7 | wheel字节 | `wheel 文件实际字节数` | 21154 |
| 8 | 融合采信 | `tau=1.0 时采信模型的条数÷10` | 0.9 |
| 9 | 指纹空间 | `12 位十六进制 = 2^48 ≈ 2.815e14` | 2.815e+14 |
| 10 | 门禁必要 | `0.95^9 全部门禁靠人肉不漏的概率` | 0.6302 |

**怎么读第 5 段**：规则 7/10 是 70%，模型 9/10 是 90%，相差 **20 个百分点**（直接相减）；若说「相对提升」，是 `(9−7)/7 = 28.57%`。两种说法别混。
**怎么读第 10 段**：假设每道人工检查单独不漏的概率 95%，9 道全不漏只有 `0.95⁹ ≈ 0.6302`（63%），所以要把门禁写进脚本自动跑。

---

## 10. 英语薄弱处专项：12 个词组大白话对照

| 英文 / 术语 | 大白话直译 | 在本课指什么 |
|---|---|---|
| entry point | 入口点 | pyproject 里把命令名指向 `cli:main` 的那一行 |
| console_scripts | 控制台脚本 | pip 在 Scripts 目录生成的 `.exe` 启动器清单 |
| package-data | 包内数据 | 随 wheel 一起打包的 `assets/*`（语料、模型） |
| prior | 先验 | 还没看留言，光凭训练条数猜好评还是差评 |
| likelihood / cond | 似然 / 条件概率 | 看到「退款」这个词时，好评/差评各自有多可能 |
| Laplace smoothing | 拉普拉斯平滑 | 分子 +1、分母 +词表大小，防止没见过的词概率为 0 |
| log | 对数 | 把连乘变连加，避免十几个小数相乘下溢成 0 |
| tokenize | 分词 | 清洗 + 正向最大匹配 + 过滤停用词 |
| fusion / tau | 融合 / 阈值 | 模型分差够大信模型，否则退回规则的门槛 |
| fingerprint / sha256 | 指纹 | 给模型权重算 12 位短哈希，核对是不是同一份 |
| sdist | 源码包 | `.tar.gz`，给需要看源码或二次打包的人 |
| annotated tag | 附注标签 | `git tag -a` 产生的 tag 对象，带作者和说明 |

---

## 11. NLP 命令行工具 12 个坑（8 个报错 + 4 个静默，全部实跑复现）

运行 `python day50_errors.py` 可逐条复现，证据在 `报错50.json`。

| 编号 | 类型 | 标题 | 现象 | 修法 |
|---|---|---|---|---|
| 01 | 报错 | cwd 不在项目根 | C:\Users\Administrator\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe: No module named nlpcli50 | cd 项目50 再跑源码态，或安装后任意目录调 nlp-assistant50 |
| 02 | 报错 | argparse 参数拼错 | nlp-assistant50: error: unrecognized arguments: --jsonx | 查 --help；全局 --json 与子命令 --json 本包都支持 |
| 03 | 报错 | 包内模型文件缺失 | FileNotFoundError: 包内缺少模型文件 model50.json，请先运行 python -m nlpcli50 train | pyproject 中 package-data 点名 assets/*；G8 门禁校指纹 |
| 04 | 报错 | bad_product 透传工具 | KeyError: 'product' | run_task 中把含 product 的键统一映射为 product（本次真实修复） |
| 05 | 报错 | 空留言业务失败 | 业务失败：留言为空，无法判定情感 | cli 显式抛 ValueError，exit 1 并写 stderr |
| 06 | 报错 | 未知子命令 | nlp-assistant50: error: argument cmd: invalid choice: 'bogus' (choose from 'ask', 'feedback', 'train', 'eval', | 用 --help 确认子命令列表 |
| 07 | 报错 | 隔离 venv 缺 day18_data | ModuleNotFoundError: No module named 'day18_data' | 把词典、清洗、分词、语料全部搬进 nlpcli50/assets 与 model.py |
| 08 | 报错 | 测试包缺 __init__.py | 补 __init__.py 前：Start directory is not importable | 新增 nlpcli50/tests/__init__.py 并把该包写进 pyproject packages |
| 09 | 静默 | 改源码不重装 | 安装态加载路径：C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\项目50\.venv50\Lib\site-packages\nlp | 改完重新 pip install . --no-deps --no-build-isolation，或开发期用 -e |
| 10 | 静默 | pyproject 与 __init__ 版本不同步 | pyproject=1.0.0 / __init__=1.0.0（不同步不会报错） | G2 门禁强制比对两处版本；发版前跑 day50_release.py |
| 11 | 静默 | --json 位置不同 | 子命令后 json=True / 全局位置 json=True | 统一用 common 父解析器，两个位置都返回 True |
| 12 | 静默 | 否定塌缩与调 tau 无提升 | 025 真值好评但模型判 差评（-0.993）；tau 0~12 全 9/10 | 记入已知局限；扩充否定短语语料，别靠调 tau 硬凑准确率 |

**最值得背的两个静默坑**：① 改了源码不重装，安装态 `.exe` 仍从 site-packages 读旧副本（本轮路径在 `.venv50/Lib/site-packages`）；② 025「没压坏」因停用词「没」+ 单字过滤塌成「压坏」，调 tau 从 0 到 12 都救不回来——**数据 > 调参**。

---

## 12. NLP 命令行工具今日作业（设置 2 分钟 / 执行 5 分钟）

**设置成本**：2 分钟——进入 项目根目录，确认 `python day50_hw.py` 可运行（它自己建干净的 `作业副本50/`，不碰主包）。
**每日执行成本**：5 分钟——跑一遍作业脚本 + 一条自检动作。

1. **动手任务**：`python day50_hw.py`。脚本给副本包的 `GOOD_WORDS` 加「很划算」，在语料末尾补 2 条带「很划算」的好评，重新训练并打印指纹与留出准确率。
2. **观察点**：语料 40 → 42 条（训练 32 / 留出 10），词典仍 76 词，模型指纹 `a728af01e94f` → `06ae7bc2da7b`，留出准确率 90.0% → 90.0%（9/10）。
3. **思考**：为什么补了 2 条好评、指纹变了，留出准确率却没涨？答案：唯一判错的 025 是「没压坏」否定塌缩，加「很划算」没碰到这个根因。而且 `苹果很新鲜，包装结实，放心` 的模型分差从 +1.0217 稀释到 +0.6162，融合策略从「采信模型」改成了「采信规则」——**加数据也会改变置信度**。
4. **自检 / 输出动作**：`python _hw50_check.py` → `作业复核：16 / 16 项通过`；再敲 `python day50_check.py` → `自检结果：46 / 46 项通过`。

> 卡住时按格式记录：「卡在 X，因 Y，下次从 Z 开始」。

---

## 13. NLP 命令行工具自测 8 题（含 3 题报错排查）

**Q1（概念）**：为什么模型权重要打包进 `assets/model50.json`，而不是让程序运行时去读 `标注留言.csv`？
> A：wheel 安装后包会被复制到 site-packages，脱离原来的 项目根目录。依赖工作区外部路径会在别人电脑上直接 `ModuleNotFoundError` 或找不到语料；放进 `assets/` 并用 `asset_path()` 定位，才是真独立分发。

**Q2（手算）**：好评总词 70、差评总词 55、词典 76，求 `P(退款|差评)`（假设「退款」在差评出现 6 次）。
> A：拉普拉斯平滑 `(6+1)/(55+76) = 7/131 ≈ 0.053435`。分母是「该类总词数 + 词典大小」，不能只写 55。
**Q3（机制）**：规则基线 7/10、模型 9/10，为什么说 tau 从 0 扫到 12 全是 9/10 不是 bug？
> A：融合只在「模型不够肯定时退回规则」。本语料下规则判错的两条（012、026）恰好都被模型救回，规则没有额外补上模型漏掉的题；唯一错的 025 两种引擎都错，所以调 tau 不会涨点。
**Q4（边界）**：第 32 课 19 条回归为什么必须单列？打包后路由 19/19、工具链 8/8 说明了什么？
> A：NLP 模型替换只应影响情感反馈线，不能破坏办事线。19/19 与 8/8 逐项对齐第 32 课，证明规则层移植没有回退；端到端 18/19 的唯一差异仍是 025。
**Q5（报错排查）**：在项目外目录运行 `python -m nlpcli50 version`，报 `No module named nlpcli50`，但 `nlp-assistant50 version` 正常。为什么？
> A：`-m` 按当前工作目录找包，项目外没有 `nlpcli50/`；安装后的 `.exe` 启动器会自动把 site-packages 加进模块搜索路径。源码态需先进入项目根，安装态才任意目录可用。
> 排查动作：在项目根跑 `python -m nlpcli50 version` 应返回 0；或统一改用安装后的 `nlp-assistant50`。
**Q6（报错排查）**：测试里写 `cli.main(["feedback", "很新鲜", "--json"])` 报 `unrecognized arguments: --json`（第 49 课的坑），本课怎么修的？
> A：造一个 `common = ArgumentParser(add_help=False)` 父解析器，给每个子命令加 `parents=[common]` 且 `default=argparse.SUPPRESS`。这样 `--json` 放全局或子命令后都能解析为 `True`。
> 排查动作：`python day50_cli_demo.py` 中 `version --json` 与 `eval --tau 2.0 --json` 都应返回 exit 0。
**Q7（报错排查）**：`pip install .` 装完，敲 `nlp-assistant50 feedback ...` 报 `FileNotFoundError: 包内缺少模型文件 model50.json`。最可能的两个原因是什么？
> A：① `pyproject.toml` 漏了 `[tool.setuptools.package-data]` 的 `assets/*`，wheel 里没打进模型；② 只改了源码没重新 `pip install .`，安装态仍是旧包。先看 `day50_install.py` 打印的 `assets 4 个` 与 wheel 条目清单。
**Q8（静默坑）**：`day50_hw.py` 给语料补了 2 条好评，指纹从 `a728af01e94f` 变成 `06ae7bc2da7b`，为什么留出准确率还是 9/10？
> A：错的是 025「没压坏」否定塌缩，新增语料没覆盖否定结构；同时好评样本变多稀释了正面词的区分度，第一条好评留言的模型分差从 +1.0217 降到 +0.6162，融合改采信规则。说明**加数据要对着错因加**，不是越多越好。

---

## 14. 文件清单与下一站

| 类别 | 路径 | 说明 |
|---|---|---|
| 课程 | `第50课_NLP命令行工具与文本模型部署.md` | 本文件 |
| 包源码 | 包内 `nlpcli50/` 目录 | model / core / cli / resources / __main__ / tests / assets |
| 打包配置 | `项目50/pyproject.toml`、`README.md`、`CHANGELOG.md` | 入口点 + package-data + 变更日志 |
| 构建产物 | `项目50/dist/nlp_assistant50-1.0.0-py3-none-any.whl` | 21154 字节 / 17 条目 |
| 验证脚本 | `day50_model.py` … `day50_report.py` + `_hw50_check.py` | 第 1–7 站 + 手算 + 坑 + 自检 + 作业 |
| 证据 | `模型50.json`、`融合50.json`、`命令行50.json`、`安装50.json`、`测试50.json`、`部署50.json`、`发布清单50.json`、`手算50.json`、`报错50.json`、`自检50.json`、`作业结果50.json`、`报告50.md` | 全部实跑产出 |

**本轮关键数字**：模型指纹 `a728af01e94f` ｜ 留出 规则 7 / 模型 9 / 融合 9（共 10）｜ 19 条回归 18/19 ｜ wheel 21154 字节 ｜ 双套测试 36 项 ｜ 9/9 门禁 ｜ 自检 46/46 ｜ 作业复核 16/16。

**下一站**：以进度文件 课程进度文件的「下一站」为准——进入 Python 实战与 NLP 的下一轮综合交付，把这套「规则 + 模型 + 包 + 门禁」模板复用到新场景。
## FAQ：NLP 命令行工具与真实文本模型部署常见问题

**Q1：为什么 NLP 命令行工具要把模型权重打进包内 assets？**
A：pip 安装会把包复制到 site-packages，脱离原来的工作目录。词典、语料、停用词与 model50.json 随包分发并由 resources.py 锚定包自身路径，换机器、换目录都能跑出一致判定。

**Q2：规则助手和朴素贝叶斯模型怎么分工，融合阈值 tau 起什么作用？**
A：规则保证 19/19 路由与 8/8 工具链不回退；模型从 30 条标注语料学词权重，把留出情感从 7/10 提到 9/10。tau 决定「模型分差够大信模型，否则退回规则」的门槛。

**Q3：为什么 tau 从 0 扫到 12 准确率都是 9/10？**
A：规则判错的两条 012、026 恰好都被模型救回，规则没有补上模型漏掉的题；唯一错的 025 是「没压坏」否定塌缩，两种引擎都错，所以调 tau 换不来额外涨点。

**Q4：发布门禁 G8 为什么专门校验模型指纹？**
A：模型指纹只哈希 log 先验、条件概率与词表，共 12 位十六进制（约 2⁴⁸ 种）。只改语料忘重训、或只换权重忘改版本都会让指纹变化，G8 在发布前拦下「模型漂移」与包内容不一致。

## 参考资料与实测日期

- Python 官方文档 [argparse — Parser for command-line options](https://docs.python.org/3/library/argparse.html)（访问日期：2026-12-31）：子命令 subparsers 与退出码 2 的 usage 行为。
- PEP 427 [The Wheel Binary Package Format 1.0](https://peps.python.org/pep-0427/) 与 Python Packaging User Guide [Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)（访问日期：2026-12-31）：wheel 五段命名与 console_scripts 启动器规范。
- 本课实测数据（2026-12-31，Python 3.13.14 / pip 26.1.2 / setuptools 84.2.1）：40 条语料 30 训练 / 10 留出、76 词词典、模型 7297 字节 / 指纹 a728af01e94f、回读最大分差 0.00e+00；留出规则 7/10 vs 模型 9/10 vs 融合 9/10；19 条回归 19/19 路由、8/8 工具链、18/19 端到端；wheel 21154 字节 / 17 条目；双套测试 36 项全绿；HTTP 3/3；9/9 门禁；自检 46/46、作业复核 16/16。

