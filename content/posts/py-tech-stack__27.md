---
title: "第27课｜让它自己写字：文本生成与采样策略"
url: "/py-tech-stack/27/"
slug: "27"
date: 2026-12-15T00:00:07+08:00
description: "本课定位：NLP 入门⑪。第 26 课我们把 4937 个零件里的 3186 个训了起来，模型学会了「看一句话 → 判好评/差评」。这一课只改最后一层，把 2 个出口换成 105 个出口，模型就学会了「看前几个词 → 猜…"
categories:
  - Python技术栈
tags:
  - 文本生成
  - 采样策略
  - Python技术栈
lesson: 27
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `语言模型27.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> 本课定位：[NLP](/py-tech-stack/32-nlp/) 入门⑪。[第 26 课](/py-tech-stack/26-transformer/)我们把 4937 个零件里的 3186 个训了起来，模型学会了「看一句话 → 判好评/差评」。这一课只改最后一层，把 2 个出口换成 105 个出口，模型就学会了「看前几个词 → 猜下一个词」；再把猜出来的词接回去，它就能一个词一个词地往外写。
> 一句话记住：**语言模型不是「想好一整句再写」，而是「每步猜一个词、接回去、再猜下一个」；猜法有四种（贪心 / 温度 / top-k / top-p），打分用困惑度（PPL）。**

---

## 一、生活化引入：输入法联想、接龙、点单推荐

你每天都在用今天要学的东西，只是没注意。

**场景 1：手机输入法。**
你打「今天」，输入法下面跳出「天气」「晚上」「下午」。你点「天气」，它又跳出「很好」「不错」「有点冷」。
它怎么知道该跳什么？不是查[字典](/py-tech-stack/05-dict/)，是**统计过大量句子之后，算「今天」后面接哪个词的概率最大**。
你点了一个词，它就把它接到「今天」后面，再算下一个 —— 这就是**自回归**（autoregressive）。

**场景 2：微信群接龙。**
群主发「今晚团购：1. 苹果 2. 香蕉 3. ____」。你看到前三个，脑子里会自动补「橙子」「梨」。
你补的词，取决于前面已经写了什么。写上去之后，下一个人又根据前四个继续补。
「前面已经写的」在课里叫**前缀**（prefix），要补的那个词叫**目标词**（target）。

**场景 3：奶茶店点单。**
你只说「一杯」，店员心里有好几个候选：奶茶、果茶、咖啡……如果他特别有把握（比如你天天点同一杯），他就直接给你做（**贪心**）；如果今天你换了口味，他就多问一句「要奶茶还是果茶？」（**多留几个候选**）。
「留几个候选、怎么挑」就是**采样策略**（sampling）。

**三个词先翻译成大白话：**

| 术语 | 英文 | 读音提示 | 大白话 |
|---|---|---|---|
| 自回归 | autoregressive | 奥托-瑞格瑞西夫 | 把刚写出的词接回输入，再算下一个；一步一步往前推 |
| 采样 | sampling | 三普林 | 手里有一把概率，按概率抽签决定下一个词 |
| 困惑度 | perplexity（PPL） | 婆普莱克西提 | 模型「有多犹豫」的分数；越低越有把握 |

> 记住本课的主线：**拆题（366 道填空题）→ 换头（105 个出口）→ 训起来（30 轮）→ 采样（四种挑法）→ 打分（困惑度）。**

---

## 二、上一课留下的缺口：只会判卷，不会写作文

第 26 课结束时，我们手里有一个「全参数训练过」的模型：

- 输入：一句话（若干词的 16 维向量）
- 经过：[Transformer](/py-tech-stack/25-transformer/) block（位置编码 → 自注意力 → 残差 + 归一化 → 前馈 → 残差 + 归一化）
- 收口：把所有词的输出**平均**成 1 个 16 维向量
- 出口：分类头 `Wc`（2×16）+ `bc`（2）→ 2 个分数 → softmax → 好评 / 差评

它能回答「这句话是好评还是差评」，但你让它「写一条团长留言」，它写不出来 —— 因为它的出口只有 2 个，而且它从来没见过「下一个词是谁」这种题。

**本课的改动只有一处：把最后的分类头换成词表头。**

| 项目 | 第 26 课（分类） | 第 27 课（生成） |
|---|---|---|
| 任务 | 整句话 → 好评 / 差评 | 前几个词 → 下一个词是什么 |
| 出口数 | 2 | 105（103 个真词 + `<BOS>` + `<EOS>`） |
| 收口方式 | 平均收口（所有词平均） | 末位收口（只取最后一个词） |
| 最后一层参数 | `Wc` 2×16 + `bc` 2 = 34 个 | `Wg` 105×16 + `bg` 105 = 1785 个 |
| 总参数 | 3186 个 | 4937 个（block 3152 + 词表头 1785） |
| 训练题目 | 40 条标注语料（30 训练 / 10 测试） | 81 条留言拆成 366 道填空题 |
| 评价指标 | 准确率（判对几条） | 困惑度 PPL（平均每步有多犹豫） |

> 记住这个对照：**同一个 Transformer block，换个头就换了任务。** 这也是真实大模型的路子：底座（block）学语言规律，头（head）决定干什么活 —— 判情感、猜下一个词、做翻译，都是换头 + 微调。

### 为什么要「末位收口」而不是「平均收口」？

第 25 课讲过一个反直觉的结论：**平均会把位置编码的成果精确抵消**（`平均(v+PE) = 平均(v) + 平均(PE)`，后半截跟「谁坐哪」无关）。
分类任务里，句子里有哪些词比词的顺序更重要，平均还凑合；
但生成任务里，「最后一个词是什么」恰恰最关键 —— 「退款 团长」和「团长 退款」后面该接的词完全不同。平均一摊，顺序信息就没了。
所以本课默认**末位收口**：只拿前缀最后一个位置的输出当「当前状态」。
第 11 节的调参实验会实测：末位收口 PPL 3.8898，平均收口 4.4068（差 13.3%）。

---

## 三、最小可验证闭环 + 构建顺序路线表

本课的最小可验证闭环只有一句话：

> **给一个前缀（比如「退款」），模型输出 105 个概率；按某种方式挑一个词接上去；重复到 `<EOS>` 停笔。**

先跑通这条线，再谈困惑度和调参。整条路 8 步，每步只加一个新东西：

| 步 | 解决什么问题 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 1 | 训练题从哪来 | `day27_data.py`：105 个出口、366 道填空题、三条基线 | 打印 366 道题 + 基线 PPL 105 / 58.29 / 42.58 | 5 分钟 |
| 2 | 模型长什么样 | `day27_lm.py`：词表头前向（105 个概率）+ 采样[函数](/py-tech-stack/08-def/)骨架 | 随机权重下 105 个概率加起来 = 1 | 8 分钟 |
| 3 | 新零件怎么学 | `day27_grad.py`：`dlogits = p − y` 接回第 26 课的 block 反向 | 中心差分最大相对误差 1.54e-10 | 8 分钟 |
| 4 | 真训一遍 | `day27_train.py`：30 轮 SGD + 存 `语言模型27.json` | 损失 5.6495 → 1.5233，PPL 3.8898 | 8 分钟 |
| 5 | 怎么挑下一个词 | `day27_sample.py`：贪心 / 温度 / top-k / top-p + 自回归 | 贪心「退款」→「什么时候到账」 | 10 分钟 |
| 6 | 怎么打分 | `day27_ppl.py` + `day27_handcalc.py`：PPL 公式、手算、留出集 | 手算 [0.5,0.25,0.125] → PPL = 4 | 10 分钟 |
| 7 | 哪个旋钮有用 | `day27_tune.py`：收口方式 / 冻结 block / 温度 / top-k / top-p | 末位 3.89 < 平均 4.41；全参 3.89 < 冻结 10.63 | 6 分钟 |
| 8 | 哪些坑会静默出错 | `day27_errors.py` + `day27_check.py` | 7 个坑；54 项自检全通过 | 5 分钟 |

> 记住：本课所有脚本都在 `code/` 目录，**先跑 `python day27_data.py` 看数据，再跑 `python day27_train.py` 生成存档**，其余脚本直接读存档，不用重复训练。

---

## 四、本课新增的「数学与英语小抄」

在进入代码前，先把本课反复用到的 6 个词和 3 个公式摆出来，后面遇到就回来查。

### 4.1 六个英语词

| 英文 | 读音 | 中文 | 在本课指什么 |
|---|---|---|---|
| token | 偷肯 | 词元 | 分词后的一个单位，本课就是「一个词」 |
| vocab | 沃卡布 | 词表 | 模型认识的所有词，本课 105 个出口 |
| logits | 劳吉茨 | 原始分数 | 还没经过 softmax 的分数，可正可负 |
| prefix | 普瑞菲克斯 | 前缀 | 已经写出来的开头 |
| greedy | 格瑞迪 | 贪心 | 每次只挑分数最高的那一个 |
| checkpoint | 切克破因特 | 存档 | 训练好的参数存成文件，随时读回来用 |

### 4.2 三个公式（后面都有手算）

**公式 1：softmax（把 105 个分数变成 105 个概率）**

`p_i = exp(s_i) / Σ exp(s_j)`

- `exp(x)` 就是 e 的 x 次方（e ≈ 2.71828），把任意分数变成正数；
- 分母是全部 105 个 exp 加起来，所以 105 个概率加起来一定等于 1；
- 分数差 1，概率大约差 e ≈ 2.718 倍。

**公式 2：温度（把分布拧得更尖或更平）**

`p_i(T) = exp(s_i / T) / Σ exp(s_j / T)`

- T < 1：分数差距被放大 → 第一名更吃香 → 分布更「尖」；
- T > 1：分数差距被缩小 → 大家更平均 → 分布更「平」；
- T 不会改变排名（分子分母都随分数单调），只改变「第一名占多少」。

**公式 3：困惑度（PPL）**

`PPL = exp( 平均(−ln p) ) = 1 / 几何平均(p)`

- `ln` 是自然对数（以 e 为底），`−ln p` 叫「惊讶度」：模型给正确词的概率越低，越惊讶；
- 平均之后再 exp 回来，单位就变回「候选个数」；
- PPL = 10 的白话：模型每猜一个词，像在 10 个词里犹豫。

> 记住：**这一课的计算全是「加、乘、exp、ln」四则运算级别**，不需要高数。真正难的不是算，是搞清楚「每个数代表什么」。

---

## 五、第一步：把 81 条留言拆成 366 道填空题

### 5.1 原料是什么

从第 16 课到第 26 课，我们一直在用同一批语料：`code/团长留言80.csv` 里的 81 条团长留言（虽然文件名叫 80，实际 81 条）。
分词用第 21 课的 `tokenize21`（词表外的新词会被静默丢掉），词表 103 个词，总共 285 个词，平均每条 3.52 个词。

这批语料长这样：

| 编号 | 分词后的留言 |
|---|---|
| 001 | 番茄 新鲜 价格 便宜 下次 还买 |
| 002 | 番茄 有点 很甜 |
| 003 | 番茄 一斤 三块五 菜市场 便宜 |
| 004 | 西红柿 新鲜 价格 便宜 下次 还买 |
| … | … |

你会发现它是「模板换词」写的：番茄 / 西红柿 / 土豆 / 马铃薯 换来换去。这一点到第 10 节讲留出集时会变成一个重要的坑。

### 5.2 给词表加两个特殊符号：`<BOS>` 和 `<EOS>`

模型要「从头开始写」，就得知道「现在还没写任何词」是什么状态；要「知道什么时候停笔」，就得有一个「结束」的出口。

- `<BOS>`（begin of sentence，句子开头）：只在「出口编号」里占一个位置，不参与输入。空前缀时我们塞一个 16 维全 0 向量代表它。
- `<EOS>`（end of sentence，句子结尾）：只当目标词。模型学会「一句话写完该输出 `<EOS>`」，生成时一抽到它就停笔。

于是出口从 103 变成 **105**：

`0..102` = 103 个真词（按拼音排序），`103` = `<BOS>`，`104` = `<EOS>`。

> 记住：**出口编号就是 softmax 的格子编号**。第 c 个概率对应第 c 个出口，105 个概率加起来必须等于 1。

### 5.3 一条留言怎么拆成填空题

以「番茄 新鲜 价格 便宜 下次 还买」为例，拆成 7 道题：

| 第几道 | 前缀（输入） | 目标（要猜的词） |
|---|---|---|
| 1 | （空） | 番茄 |
| 2 | 番茄 | 新鲜 |
| 3 | 番茄 新鲜 | 价格 |
| 4 | 番茄 新鲜 价格 | 便宜 |
| 5 | 番茄 新鲜 价格 便宜 | 下次 |
| 6 | 番茄 新鲜 价格 便宜 下次 | 还买 |
| 7 | 番茄 新鲜 价格 便宜 下次 还买 | `<EOS>` |

81 条留言一共拆出 `285 + 81 = 366` 道题：285 个词各对应一道，81 条各有一个 `<EOS>`。

**为什么不直接拿「整句 → 整句」训练？**
因为生成时模型一次只能猜一个词。训练时必须让它练「只看到前一半」的状态，否则真到写的时候，它从来没见过「只写了一半」的输入，就不知道怎么办。

### 5.4 完整可运行代码：`code/day27_data.py`

```python
# -*- coding: utf-8 -*-
"""
day27_data.py —— 第 27 课的公共底座（「让它自己写字」的原料仓）

第 26 课我们把 3186 个参数全训了一遍，模型学会了一件事：
    看一整句话 → 判「好评 / 差评」（2 个出口）

本课要让它学会另一件事：
    看前几个词 → 猜「下一个词是什么」（105 个出口）

为什么出口从 2 个变成 105 个，模型就能「写字」了？
  因为写字就是「猜下一个词」猜出来的：
    给「退款」→ 猜「退款」后面最可能是「团长」→ 把「团长」接上去
    → 再猜「退款 团长」后面最可能是「已经」→ 再接上去……
  一个词一个词往外接，就叫「自回归」（autoregressive）。

本文件只做原料和尺子，不碰模型：
  ① 语料：81 条团长留言（285 个词，103 个词表）
  ② 词表加两个特殊符号：<BOS> 开头、<EOS> 结尾 → 共 105 个「出口」
  ③ 训练样本：每条留言拆成「前缀 → 下一个词」的若干道填空题（共 366 道）
  ④ 三条基线：瞎猜（均匀）/ 只看词频（一元）/ 只看前一个词（二元）
  ⑤ 困惑度 perplexity：不用人工标注也能打分的尺子

运行：python day27_data.py   （体检打印，不写文件）
"""
import math
from collections import Counter, defaultdict

import day23_data as D23          # 第 23 课：81 条留言 + 103 词表

BOS = "<BOS>"                     # 句子开头（begin of sentence）
EOS = "<EOS>"                     # 句子结尾（end of sentence）

_CACHE = {}


# ============================================================
# ① 语料与词表
# ============================================================
def load_lm():
    """
    返回 (sents, words, idx, inv)
      sents : [(编号, [词...]), ...]   81 条留言
      words : [词...]                  105 个出口 = 103 个真词 + <BOS> + <EOS>
      idx   : {词: 编号}               编号 0..104，就是「第几个出口」
      inv   : [词...]                  编号 → 词（和 words 一样，取个对称的名字）

    注意：<BOS> 只当「出口编号」用，不会出现在输入里；
          输入里遇到空前缀时，我们塞一个全 0 的向量代表「还没开始说话」。
    """
    if "lm" in _CACHE:
        return _CACHE["lm"]
    sents, vocab, cnt = D23.load()           # 81 条 / 103 词
    words = list(vocab) + [BOS, EOS]         # 103 + 2 = 105
    idx = {w: i for i, w in enumerate(words)}
    _CACHE["lm"] = (sents, words, idx, words)
    return _CACHE["lm"]


def stats():
    """体检用：语料规模、词表规模、词频"""
    sents, words, idx, inv = load_lm()
    toks = [w for _, t in sents for w in t]
    return dict(n_sent=len(sents), n_tok=len(toks), n_vocab=len(words),
                n_word=len(words) - 2, avg_len=len(toks) / len(sents))


# ============================================================
# ② 训练样本：把 81 条留言拆成填空题
# ============================================================
def samples(sents=None, with_eos=True):
    """
    返回 [(前缀词列表, 目标词编号), ...]

    一条留言「包装 结实 苹果」会拆成 4 道题（with_eos=True）：
        前缀 []                 → 猜「包装」    （第一口：从 <BOS> 开始）
        前缀 [包装]             → 猜「结实」
        前缀 [包装, 结实]       → 猜「苹果」
        前缀 [包装, 结实, 苹果] → 猜 <EOS>     （学会「该停了」）

    为什么不拆成「整句 → 整句」？
      因为生成时模型一次只能猜一个词。训练时必须让它练「只看到前一半」，
      否则考试时看到一半就不知道怎么办了（这叫「暴露偏差」的伏笔）。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    out = []
    for _, toks in sents:
        for t in range(len(toks)):
            out.append((toks[:t], idx[toks[t]]))
        if with_eos:
            out.append((list(toks), idx[EOS]))
    return out


def prefix_vecs(prefix, space, dim=16):
    """
    前缀词列表 → 一串 16 维向量（喂给 block 的输入）。
    空前缀 → 一个全 0 向量（代表「还没开始说话」）。
    不在词表里的词 → 跳过（老规矩：词表外的词模型看不见）。
    """
    if not prefix:
        return [[0.0] * dim]
    vs = [space[w] for w in prefix if w in space]
    return vs if vs else [[0.0] * dim]


# ============================================================
# ③ 困惑度 perplexity：本课的尺子
# ============================================================
def ppl_from_logprobs(logps):
    """
    给一串「模型给正确词打的对数概率」ln p，算困惑度：

        PPL = exp( 平均(−ln p) ) = exp(交叉熵)

    大白话：PPL = 10 的意思不是「准确率 10%」，
            而是「模型每次猜词时，像在 10 个词里犹豫」。
            PPL = 1 是神仙（每次 100% 确定且全对）；
            PPL = 105 是闭着眼瞎猜（105 个出口均分）。
    """
    n = len(logps)
    ce = -sum(logps) / n
    return math.exp(ce), ce


def uniform_ppl(v=105):
    """瞎猜基线：每个出口概率都是 1/105 → 交叉熵 ln 105 → PPL = 105"""
    return float(v), math.log(v)


def unigram_probs(sents=None, alpha=1.0):
    """
    一元模型（只看词频，不看上下文）：
        P(词) = (这个词出现次数 + alpha) / (总次数 + alpha × 出口数)

    加 alpha 叫「拉普拉斯平滑」：没见过的组合也给一点点概率，
    否则一旦遇到 0 概率，log(0) 会让困惑度变成无穷大。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    cnt = Counter()
    for _, toks in sents:
        for w in toks:
            cnt[idx[w]] += 1
        cnt[idx[EOS]] += 1
    total = sum(cnt.values())
    V = len(words)
    return [(cnt[c] + alpha) / (total + alpha * V) for c in range(V)], total


def unigram_ppl(sents=None, alpha=1.0):
    """一元基线在语料上的困惑度"""
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    p, total = unigram_probs(sents, alpha)
    logps = []
    for _, toks in sents:
        for w in toks:
            logps.append(math.log(p[idx[w]]))
        logps.append(math.log(p[idx[EOS]]))
    return ppl_from_logprobs(logps)


def bigram_probs(sents=None, alpha=1.0):
    """
    二元模型（只看前一个词）：
        P(词 | 前一个词) = (这对词一起出现的次数 + alpha) / (前一个词出现次数 + alpha × 出口数)

    它比一元强，但只会「背两词搭配」：
    见过「退款 团长」，就只会接「团长」；没见过「团长 态度」，就完全抓瞎。
    """
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    pair = defaultdict(Counter)
    prev_cnt = Counter()
    V = len(words)
    for _, toks in sents:
        prev = idx[BOS]
        for w in toks:
            cur = idx[w]
            pair[prev][cur] += 1
            prev_cnt[prev] += 1
            prev = cur
        pair[prev][idx[EOS]] += 1
        prev_cnt[prev] += 1
    # 返回一个查表函数，不给 105×105 的大表（省得看花眼）
    def prob(prev, cur):
        return (pair[prev][cur] + alpha) / (prev_cnt[prev] + alpha * V)
    return prob, len(pair), sum(prev_cnt.values())


def bigram_ppl(sents=None, alpha=1.0):
    """二元基线在语料上的困惑度"""
    sents, words, idx, inv = load_lm()
    if sents is None:
        sents = load_lm()[0]
    prob, _, _ = bigram_probs(sents, alpha)
    logps = []
    for _, toks in sents:
        prev = idx[BOS]
        for w in toks:
            cur = idx[w]
            logps.append(math.log(prob(prev, cur)))
            prev = cur
        logps.append(math.log(prob(prev, idx[EOS])))
    return ppl_from_logprobs(logps)


# ============================================================
# ④ 体检
# ============================================================
if __name__ == "__main__":
    sents, words, idx, inv = load_lm()
    st = stats()
    smp = samples()
    print("语料：%d 条留言，%d 个词，平均每条 %.2f 个词"
          % (st["n_sent"], st["n_tok"], st["avg_len"]))
    print("出口：%d 个真词 + <BOS> + <EOS> = %d 个" % (st["n_word"], st["n_vocab"]))
    print("填空题：%d 道（%d 个词 + %d 个 <EOS>）"
          % (len(smp), st["n_tok"], st["n_sent"]))
    print()
    print("前 6 道题长这样：")
    for pref, tgt in smp[:6]:
        print("    前缀 %-22s → 猜「%s」" % (" ".join(pref) if pref else "（空）", inv[tgt]))
    print()
    u, uce = uniform_ppl()
    up, _ = unigram_ppl()
    bp, _ = bigram_ppl()
    print("三条基线的困惑度（越低越好）：")
    print("    瞎猜（105 个出口均分）  PPL = %.4f" % u)
    print("    一元（只看词频）        PPL = %.4f" % up)
    print("    二元（只看前一个词）    PPL = %.4f" % bp)
    print()
    print("记住这个尺子：PPL 越低，模型越「不犹豫」。")
    print("接下来要看的是：Transformer 语言模型能不能比二元更低。")
```

### 5.5 真实运行输出

```text
语料：81 条留言，285 个词，平均每条 3.52 个词
出口：103 个真词 + <BOS> + <EOS> = 105 个
填空题：366 道（285 个词 + 81 个 <EOS>）

前 6 道题长这样：
    前缀 （空）                    → 猜「番茄」
    前缀 番茄                     → 猜「新鲜」
    前缀 番茄 新鲜                  → 猜「价格」
    前缀 番茄 新鲜 价格               → 猜「便宜」
    前缀 番茄 新鲜 价格 便宜            → 猜「下次」
    前缀 番茄 新鲜 价格 便宜 下次         → 猜「还买」

三条基线的困惑度（越低越好）：
    瞎猜（105 个出口均分）  PPL = 105.0000
    一元（只看词频）        PPL = 58.2874
    二元（只看前一个词）    PPL = 42.5831

记住这个尺子：PPL 越低，模型越「不犹豫」。
接下来要看的是：Transformer 语言模型能不能比二元更低。
```

### 5.6 代码拆解

**① `load_lm()`：词表 + 编号表**

- 直接复用第 23 课的 `day23_data.load()`，拿到 81 条分词结果和 103 个词；
- `words = list(vocab) + [BOS, EOS]` → 105 个出口；
- `idx = {词: 编号}`：后面所有「第几个出口」都靠它查。例如「退款」是 94 号，「`<EOS>`」是 104 号。

**② `samples()`：拆题**

- 对每条留言 `toks`，循环 `t` 从 0 到 `len(toks)-1`，产出 `(toks[:t], idx[toks[t]])`；
- 最后再补一道 `(toks, idx[EOS])`；
- 注意前缀是**新列表** `toks[:t]`，不是原列表的引用 —— 否则后面接词时会把原语料改掉。

**③ `prefix_vecs()`：前缀变向量**

- 空前缀 → 返回 1 个全 0 向量（`<BOS>` 的替身）；
- 有词 → 查 `space[w]` 拿 16 维[词向量](/py-tech-stack/22/)；
- 如果前缀里的词全都不在词表里 → 返回的 `vs` 是空列表，兜底成 1 个全 0 向量。**这就是第 12 节「OOV 静默变空开头」坑的源头**：不报错，但你的开头被当成「什么都没说」。

**④ 三条基线：给后面的 Transformer 当参照物**

| 基线 | 怎么猜 | 公式 | PPL |
|---|---|---|---|
| 瞎猜 | 105 个出口平均分 | 每个概率 1/105 | 105.0000 |
| 一元 unigram | 只看词频，不看上下文 | `P(词) = (次数 + α) / (总次数 + α×105)` | 58.2874 |
| 二元 bigram | 只看前一个词 | `P(当前词 给定 前一个词) = (这对词次数 + α) / (前一个词次数 + α×105)` | 42.5831 |

这里 `α`（alpha）叫**拉普拉斯平滑**（Laplace smoothing，拉普拉斯 = 法国数学家）：给每个没见过的组合也加一点点假计数，防止某道题概率为 0，一取 `log` 就变成负无穷。
本课 `α` 默认是 1 —— 注意：这个 1 对 105 个出口来说**罚得很重**，第 10 节会把 α 调到 0.01，二元模型 PPL 会从 42.58 直接掉到 4.51，这是本课最重要的「对齐尺子」教训。

**⑤ `ppl_from_logprobs()`：把一串对数概率变成 PPL**

- `logps` 是每道题「模型给正确词的对数概率」；
- 先取平均惊讶度 `ce = -sum(logps)/n`（交叉熵）；
- 再 `exp(ce)` 变回候选个数。

### 5.7 小自测（做完再看答案）

**题 1**：81 条留言 285 个词，为什么填空题是 366 道而不是 285 道？
**答**：每条留言多一道「猜 `<EOS>`」的题，285 + 81 = 366。

**题 2**：为什么要把 `<BOS>` 也放进出口（105 个），但生成时却几乎不会抽到它？
**答**：`<BOS>` 理论上可以当「下一个词」的出口（比如模型可以学「句首之后接句首」），但语料里 `<BOS>` 从来没当过目标词，训练后它的概率极低；它真正的作用是占住编号 103，让词表和特殊符号统一编号。本课实现里空前缀直接喂全 0 向量，更简单。

**题 3**：一元模型 PPL 是 58.29，瞎猜是 105，说明什么？
**答**：只靠「哪个词常见」就能把犹豫范围从 105 个缩到约 58 个 —— 因为语料里「退款」「团长」「价格」出现得多，瞎猜均匀分布太蠢了。

---

## 六、第二步：换个头 —— 分类器变语言模型

### 6.1 模型长什么样（一张文字流程图）

```
前缀（比如 ["退款"]）
   │  查词向量（16 维），加位置编码
   ▼
Transformer block（3152 个参数，直接复用第 26 课的 _block_forward / _block_backward）
   │  每个位置输出一个 16 维向量
   ▼
末位收口：只取最后一个位置的 16 维向量（记作 sent）
   │
   ▼
词表头：logits[c] = Wg[c] · sent + bg[c]     （c = 0..104，共 105 个分数）
   │  softmax
   ▼
105 个概率 → 交给采样策略挑一个词 → 如果是 <EOS> 就停，否则接回前缀，再来一轮
```

和第 26 课对比，只动了两处：

1. **收口**：`sent = 平均(Z)` 改成 `sent = Z[-1]`；
2. **头**：`Wc`（2×16）+ `bc`（2）改成 `Wg`（105×16）+ `bg`（105）。

### 6.2 参数账本

| 部件 | 形状 | 个数 |
|---|---|---|
| `Wq` `Wk` `Wv` `Wo`（注意力四个矩阵） | 16×16 ×4 | 1024 |
| `W1`（前馈第一层） | 64×16 | 1024 |
| `b1` | 64 | 64 |
| `W2`（前馈第二层） | 16×64 | 1024 |
| `b2` | 16 | 16 |
| block 小计 | | **3152** |
| `Wg`（词表头） | 105×16 | 1680 |
| `bg`（词表头偏置） | 105 | 105 |
| 词表头小计 | | **1785** |
| **总计** | | **4937** |

> 记住：**4937 = 3152 + 1785**。[第 26 课](/py-tech-stack/26-transformer/)的分类头 34 个参数（`Wc`/`bc`）本课用不上了，`make_params` 里直接 `del` 掉，所以不是 4971。

### 6.3 完整可运行代码：`code/day27_lm.py`

这个文件比较长，但它就是本课的「发动机」。读的时候分三段看：**参数（①）→ 前向 + 反向（②③）→ 采样 + 生成 + 训练（④⑤⑥）**。

```python
# -*- coding: utf-8 -*-
"""
day27_lm.py —— 第 27 课的正题：把第 26 课的 Transformer 改造成「语言模型」

第 26 课的模型结构：
    [Transformer block 3152 个参数] → 平均收口(16 维) → 分类头(2 个出口) → 好评/差评

本课只改最后一步，把「分类头」换成「词表头」：
    [Transformer block 3152 个参数] → 末位收口(16 维) → 词表头(105 个出口) → 下一个词

    末位收口：取前缀最后一个词的输出当「当前状态」
              （第 25 课讲过：平均会把位置信息抵消掉，生成任务里位置很要紧）
    词表头  ：Wg 是 105×16 的矩阵，第 c 行就是「第 c 个词的得分模板」
              logits = Wg · sent + bg     → 105 个得分
              probs  = softmax(logits)    → 105 个概率，加起来等于 1

参数：block 3152 + 词表头 (105×16 + 105 = 1785) = 4937 个。

本文件六件事：
  ① make_params / count_params    造参数、数参数
  ② forward_lm                     前缀 → 105 个概率（可选算损失）
  ③ backward_lm                    反向传播（和分类头几乎一样，只是出口多了）
  ④ sample_next                    从概率里挑一个词：贪心 / 温度 / top-k / top-p
  ⑤ generate                       自回归：挑一个词 → 接回前缀 → 再挑下一个
  ⑥ train_lm / ppl_lm              训练、算困惑度

复用第 26 课的零件：
  M._block_forward / M._block_backward / M.zero_grads / M.clip_by_norm / M.grad_norm

运行：python day27_lm.py   （体检：参数量 + 一次前向反向的梯度长度）
"""
import json
import math
import random

import day24_data as A            # 词向量、softmax、分词
import day25_data as T            # 第 25 课：数参数
import day26_data as M            # 第 26 课的 block 前向/反向
import day27_data as D            # 第 27 课的语料、词表、填空题、困惑度

DIM = M.DIM                       # 16
V = 105                           # 出口数：103 个真词 + <BOS> + <EOS>
SEED = 20261215                   # 第 27 课的新种子（和第 26 课错开）
BLOCK_KEYS = ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2")
LM_KEYS = ("Wg", "bg")


# ============================================================
# ① 参数
# ============================================================
def make_params(seed=SEED):
    """
    block 的 3152 个参数直接复用第 25/26 课的 T.make_params，
    再补一个「词表头」：
        Wg  105×16   每个出口一行「得分模板」
        bg  105      每个出口一个底分（先验）
    105×16 + 105 = 1785 → 总共 3152 + 1785 = 4937 个。
    """
    P = M.make_params(seed)
    del P["Wc"], P["bc"]            # 第 26 课的分类头用不上了，拆掉
    rng = random.Random(seed + 1)
    P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
    P["bg"] = [0.0] * V
    return P


def count_params(P):
    """数一数总共多少个可训练参数"""
    return T.count_params(P) + len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])


def zero_grads(P):
    """第 26 课的梯度包 + 词表头的梯度格（全 0，等着累加）"""
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["Wg"] = [[0.0] * len(P["Wg"][0]) for _ in range(len(P["Wg"]))]
    G["bg"] = [0.0] * len(P["bg"])
    return G


# ============================================================
# 存档 / 读档：训练一次 33 秒，没必要每个脚本都重训
# ============================================================
def save_params(P, path):
    """把 4937 个参数原样存成 JSON（就是大模型说的 checkpoint 存档）"""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(P, f)
    return path


def load_params(path):
    """读回存档，直接拿去生成 / 算困惑度"""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ============================================================
# ② 前向：前缀 → 105 个概率
# ============================================================
def forward_lm(prefix, space, P, target=None, pool="last"):
    """
    输入：prefix 是一串词（比如 ["退款", "团长"]）
    流程：
        前缀词向量 → 加位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
        → 收口：取最后一个位置（pool="last"）或全部平均（pool="mean"）→ 16 维 sent
        → 词表头：logits = Wg · sent + bg → softmax → 105 个概率

    target 传了目标词编号（0..104）就顺带算交叉熵损失 −ln p[target]。
    返回 (probs, loss, cache)。
    """
    X = D.prefix_vecs(prefix, space, DIM)
    Z, bc = M._block_forward(X, P, use_pe=True, alpha=1.0, temp=1.0,
                             use_res=True, use_ln=True)
    n = len(Z)
    if pool == "last":
        sent = list(Z[-1])                      # 末位收口：只取最后一个词
    else:
        sent = [sum(z[k] for z in Z) / n for k in range(DIM)]   # 平均收口

    logits = [A.dot(P["Wg"][c], sent) + P["bg"][c] for c in range(V)]
    probs = A.softmax(logits, 1.0)

    loss = None
    if target is not None:
        loss = -math.log(max(probs[target], 1e-12))

    return probs, loss, dict(n=n, X=X, bc=bc, Z=Z, sent=sent,
                             logits=logits, probs=probs, target=target, pool=pool)


# ============================================================
# ③ 反向：词表头的求导（和分类头一个套路，只是 105 个出口）
# ============================================================
def backward_lm(cache, P):
    """
    给「105 个概率该怎么变」，倒推每个参数该怎么改。

    第 1 步：softmax + 交叉熵 → dlogits = p − y（第 26 课推导过，出口变多也一样）
              p 是 105 个预测概率，y 是目标词的 one-hot（正确那个位置为 1）
    第 2 步：词表头（线性层三件套）
              dWg[c][k] += dlogits[c] × sent[k]
              dbg[c]    += dlogits[c]
              dsent[k]   = Σ_c Wg[c][k] × dlogits[c]
    第 3 步：收口的反向
              末位收口：只有最后一个位置拿到 dsent，其余位置是 0
              平均收口：每个位置各拿 dsent / n
    第 4 步：穿过 block（直接调用第 26 课的 M._block_backward）
    """
    G = zero_grads(P)
    p, target, sent, n = cache["probs"], cache["target"], cache["sent"], cache["n"]

    # ---- 第 1 步：dlogits = p − y ----
    dlogits = [p[c] - (1.0 if c == target else 0.0) for c in range(V)]

    # ---- 第 2 步：词表头 ----
    for c in range(V):
        G["bg"][c] += dlogits[c]
        for k in range(DIM):
            G["Wg"][c][k] += dlogits[c] * sent[k]
    dsent = [sum(P["Wg"][c][k] * dlogits[c] for c in range(V)) for k in range(DIM)]

    # ---- 第 3 步：收口的反向 ----
    if cache["pool"] == "last":
        dZ = [[0.0] * DIM for _ in range(n)]
        dZ[-1] = dsent
    else:
        dZ = [[dsent[k] / n for k in range(DIM)] for _ in range(n)]

    # ---- 第 4 步：穿过 Transformer block ----
    M._block_backward(cache["bc"], P, dZ, G)
    return G


# ============================================================
# ④ 采样：从 105 个概率里挑一个词
# ============================================================
def pick_next(probs, strategy="greedy", temp=1.0, k=None, top_p=None, rng=None):
    """
    返回 (挑中的编号, 实际用的概率列表)。

    四种策略（从「最保守」到「最放开」）：
      greedy   贪心：直接拿概率最大的那个。永远选同一个 → 最稳，但容易原地打转
      temp     温度：把 logits 除以 T 再 softmax（注意：这里传进来的是 probs，
               所以用 p^(1/T) 再归一化，和 logits/T 数学上完全等价）
                 T<1 → 更尖（更保守）；T>1 → 更平（更敢冒险）
      top_k    只留概率最高的 k 个，其余清零，再归一化
      top_p    从高到低累加，累加到 ≥ p 就停，只留这几个（核采样 nucleus）
                好处：候选个数随模型把握自动伸缩 —— 有把握时只留 1 个，没把握时留 10 个

    如果同时给了 k 和 top_p，先做 top_k 再做 top_p（可以叠加）。
    """
    if strategy == "greedy":
        best = max(range(len(probs)), key=lambda c: probs[c])
        used = [1.0 if c == best else 0.0 for c in range(len(probs))]
        return best, used

    q = list(probs)

    # ---- 温度：p^(1/T) 再归一化 ----
    if temp != 1.0:
        q = [max(v, 1e-300) ** (1.0 / temp) for v in q]
        s = sum(q)
        q = [v / s for v in q]

    # ---- top-k：只留前 k 名 ----
    if k is not None and k < len(q):
        order = sorted(range(len(q)), key=lambda c: -q[c])
        keep = set(order[:max(1, k)])
        q = [v if c in keep else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]

    # ---- top-p：累加到 p 就停（至少留 1 个）----
    if top_p is not None and top_p < 1.0:
        order = sorted(range(len(q)), key=lambda c: -q[c])
        keep, acc = [], 0.0
        for c in order:
            keep.append(c)
            acc += q[c]
            if acc >= top_p:
                break
        ks = set(keep)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]

    # ---- 按概率抽签 ----
    rng = rng or random
    x = rng.random() * sum(q)
    acc = 0.0
    chosen = len(q) - 1
    for c, v in enumerate(q):
        acc += v
        if x <= acc and v > 0:
            chosen = c
            break
    return chosen, q


# ============================================================
# ⑤ 自回归生成：一个词一个词往外接
# ============================================================
def generate(prefix, space, P, max_new=12, strategy="greedy", temp=1.0,
             k=None, top_p=None, seed=42, pool="last", trace=None,
             forbid_repeat=False, stop_eos=True):
    """
    输入开头几个词（可以是空列表），循环：
        ① 把当前前缀喂给模型 → 105 个概率
        ② 按策略挑一个词
        ③ 如果是 <EOS> 就停；否则接到前缀末尾，回到 ①

    trace 传一个列表进去，会把每一步的「前 5 名候选 + 概率」记下来，方便讲课。
    forbid_repeat=True 时，已经写过的词不再选（最简单的「防复读」土办法）。
    返回写出来的词列表（不含开头给的前缀，也不含 <EOS>）。
    """
    _, words, idx, inv = D.load_lm()
    rng = random.Random(seed)
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, cache = forward_lm(seq, space, P, None, pool=pool)
        cand = list(probs)
        if not stop_eos:
            cand[idx[D.EOS]] = 0.0          # 「不许停」模式：把 EOS 的概率清零
        if forbid_repeat:
            for w in out:
                cand[idx[w]] = 0.0
        if sum(cand) == 0.0:                # 全被禁了，只能停下
            break
        if not stop_eos or forbid_repeat:
            s = sum(cand)
            cand = [v / s for v in cand]
        if trace is not None:
            top5 = sorted(range(V), key=lambda c: -cand[c])[:5]
            trace.append([(inv[c], cand[c]) for c in top5])
        chosen, _ = pick_next(cand, strategy, temp, k, top_p, rng)
        w = inv[chosen]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
# ⑥ 困惑度 + 训练
# ============================================================
def ppl_lm(sents, space, P, pool="last"):
    """在给定语料上算语言模型的困惑度（每道填空题的平均交叉熵再取 exp）"""
    logps = []
    for _, toks in sents:
        for t in range(len(toks)):
            p, _, _ = forward_lm(toks[:t], space, P, None, pool=pool)
            logps.append(math.log(max(p[D.load_lm()[2][toks[t]]], 1e-12)))
        p, _, _ = forward_lm(toks, space, P, None, pool=pool)
        logps.append(math.log(max(p[D.load_lm()[2][D.EOS]], 1e-12)))
    return D.ppl_from_logprobs(logps)


def train_lm(rows, space, epochs=25, lr=0.05, seed=SEED, pool="last",
             trainable="all", max_norm=5.0, verbose=False, shuffle=True):
    """
    训练语言模型：一道填空题 → 前向 → 反向 → 挪一步（SGD）。
      trainable="all"   4937 个参数全训
      trainable="block" 冻结 block，只训词表头 1785 个（对照用）
      trainable="head"  同 "block"（名字沿用第 26 课的习惯）
    返回 (P, 每轮平均损失列表)。
    """
    P = make_params(seed)
    keys = None if trainable == "all" else LM_KEYS
    rng = random.Random(seed + 7)
    order = list(range(len(rows)))
    hist = []
    for ep in range(epochs):
        if shuffle:
            rng.shuffle(order)
        tot = 0.0
        for i in order:
            prefix, target = rows[i]
            _, loss, cache = forward_lm(prefix, space, P, target, pool=pool)
            G = backward_lm(cache, P)
            M.clip_by_norm(G, max_norm)
            M.sgd_step(P, G, lr, keys)
            tot += loss
        hist.append(tot / len(rows))
        if verbose and (ep % 5 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f  困惑度 %.2f"
                  % (ep + 1, hist[-1], math.exp(hist[-1])))
    return P, hist


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    sents, words, idx, inv = D.load_lm()
    space, vocab, cnt = A.load_space()
    P = make_params()
    print("参数：block %d + 词表头 %d（105×16 + 105）= %d 个"
          % (T.count_params(P), V * DIM + V, count_params(P)))
    print("出口：%d 个（103 词 + <BOS> + <EOS>）" % V)
    print()
    pref = ["退款"]
    p, loss, cache = forward_lm(pref, space, P, idx["团长"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("随机权重下，前缀「%s」的下一个词前 5 名：" % " ".join(pref))
    for c in top5:
        print("    %-6s %.4f" % (inv[c], p[c]))
    print("    （随机权重就是瞎猜，105 个词概率都在 0.01 附近）")
    print()
    G = backward_lm(cache, P)
    print("一次反向：梯度总长度 %.6f" % M.grad_norm(G))
    print("词表头 bg 的梯度（前 3 个）：%s" % ["%+.6f" % x for x in G["bg"][:3]])
```

### 6.4 真实运行输出

```text
参数：block 3152 + 词表头 1785（105×16 + 105）= 4937 个
出口：105 个（103 词 + <BOS> + <EOS>）

随机权重下，前缀「退款」的下一个词前 5 名：
    东西     0.0978
    取货点    0.0478
    下次     0.0410
    很乱     0.0403
    一斤     0.0395
    （随机权重就是瞎猜，105 个词概率都在 0.01 附近）

一次反向：梯度总长度 10.671472
词表头 bg 的梯度（前 3 个）：['+0.039530', '+0.001801', '+0.006676']
```

### 6.5 代码拆解

**① `make_params()`：复用第 26 课的 block，换掉头**

```python
P = M.make_params(seed)
del P["Wc"], P["bc"]
P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
P["bg"] = [0.0] * V
```

- `M.make_params` 是第 26 课的 `day26_data.make_params`，它会造出 `Wq/Wk/Wv/Wo/W1/b1/W2/b2` 再加分类头 `Wc/bc`；
- 我们把 `Wc/bc` 删掉，补上 `Wg`（105 行 × 16 列）和 `bg`（105 个 0）；
- 随机初始化用 `gauss(0, 0.3)`：均值为 0、标准差 0.3 的正态分布，和第 25/26 课一样，保证每次跑出来的数可复现（种子固定 20261215）。

**② `forward_lm()`：一次前向算出 105 个概率**

- `X = D.prefix_vecs(prefix, space, DIM)`：前缀变向量；空前缀自动得到 1 个全 0 向量；
- `Z, bc = M._block_forward(X, P, ...)`：直接调用第 26 课的 block 前向，`Z` 是每个位置的 16 维输出，`bc` 是反向要用的中间结果包；
- 收口：
  - `pool="last"` → `sent = list(Z[-1])`（默认，末位）；
  - `pool="mean"` → 每个维度求平均（第 25/26 课做法，用来做对照）；
- 词表头：`logits = [A.dot(P["Wg"][c], sent) + P["bg"][c] for c in range(105)]`；
- `probs = A.softmax(logits, 1.0)`：第 24 课写好的 softmax（内部先减最大值防溢出）；
- 传了 `target` 就顺便算损失 `-ln p[target]`。

**③ `backward_lm()`：反向传播四步走**

第 1 步：`dlogits = p − y`。`p` 是 105 个预测概率，`y` 是目标词的 one-hot（正确位置为 1，其余 0）。这个结论第 26 课推导过，出口从 2 个变 105 个，形式完全一样。

第 2 步：词表头线性层三件套（和第 26 课一模一样）：

- `dWg[c][k] += dlogits[c] × sent[k]`（外积）
- `dbg[c] += dlogits[c]`
- `dsent[k] = Σ_c Wg[c][k] × dlogits[c]`（转置相乘）

第 3 步：收口的反向：

- 末位收口：`dZ` 是 `n×16` 的全 0，只有最后一行 `dZ[-1] = dsent`；
- 平均收口：每一行都等于 `dsent / n`。

第 4 步：`M._block_backward(cache["bc"], P, dZ, G)` —— 把梯度穿回第 26 课的 block，block 的 8 个参数梯度自动累加进 `G`。

> 记住：**反向传播就是「正向的倒放」**。正向是「前缀 → block → 末位 → 词表头 → 概率」，反向就按相反顺序一站一站退回去，每站做正向那步的「逆运算」。

**④ `pick_next()`：从 105 个概率里挑一个词**

这是本课核心之一，函数支持四种策略：

| 策略 | 传什么参数 | 怎么挑 |
|---|---|---|
| 贪心 | `strategy="greedy"` | 直接 `max`，概率最大的那个 |
| 温度 | `strategy="temp", temp=T` | 把概率开 1/T 次方再归一化，然后按概率抽签 |
| top-k | `strategy="temp", temp=1.0, k=K` | 只留概率前 K 名，其余清零，再归一化，再抽签 |
| top-p | `strategy="temp", temp=1.0, top_p=P` | 从高到低累加，累到 ≥ P 就停，只留这几个，归一化再抽签 |

注意两个细节：

- <mark class="term-hl">温度</mark>用 `p^(1/T)` 而不是重新算 `softmax(logits/T)`，因为函数只拿到了概率。第 9 节手算会证明两者数学上完全相等（差距 1.11e-16，就是浮点误差）；
- `k` 和 `top_p` 可以叠加（先 top-k 再 top-p），但一般只用一个。

**⑤ `generate()`：自回归循环**

```python
seq = list(prefix)
out = []
for _ in range(max_new):
    probs, _, _ = forward_lm(seq, space, P, None, pool=pool)
    ...
    chosen, _ = pick_next(cand, strategy, temp, k, top_p, rng)
    w = inv[chosen]
    if w == D.EOS:
        break
    out.append(w)
    seq.append(w)          # ← 这一行就是「自回归」：刚写的词接回前缀
```

三个可选参数：

- `trace=[]`：把每一步前 5 名候选和概率记下来，第 8 节「一步一看」要用；
- `stop_eos=False`：把 `<EOS>` 概率清零，强制它一直写（用来看贪心复读）；
- `forbid_repeat=True`：已经写过的词不再选（土办法治复读）。

**⑥ `ppl_lm()` 与 `train_lm()`**

- `ppl_lm`：把语料拆成 366 道题，每题算 `ln p(正确词)`，全部平均后取 `exp`；
- `train_lm`：每道题「前向 → 反向 → 梯度裁剪 → SGD 挪一步」；`trainable="all"` 训 4937 个，`trainable="block"` 冻结 block 只训 1785 个词表头；
- `save_params` / `load_params`：把参数字典原样存成 JSON，这就是大模型说的 checkpoint。

### 6.6 随机权重下的输出怎么读

```
参数：block 3152 + 词表头 1785（105×16 + 105）= 4937 个
出口：105 个（103 词 + <BOS> + <EOS>）

随机权重下，前缀「退款」的下一个词前 5 名：
    东西     0.0978
    取货点    0.0478
    下次     0.0410
    很乱     0.0403
    一斤     0.0395
    （随机权重就是瞎猜，105 个词概率都在 0.01 附近）

一次反向：梯度总长度 10.671472
词表头 bg 的梯度（前 3 个）：['+0.039530', '+0.001801', '+0.006676']
```

- 105 个出口平均是 0.0095，随机权重下最高的「东西」也才 0.0978，前五名毫无道理 —— 这就是还没训练的样子；
- 反向一次梯度总长度 10.67，说明梯度通路是通的，可以开始训了。

### 6.7 小自测

**题 1**：为什么词表头 `Wg` 是 105 行而不是 103 行？
**答**：多了 `<BOS>` 和 `<EOS>` 两个特殊出口，它们也要有各自的得分模板和底分。

**题 2**：`forward_lm` 里 `sent = Z[-1]` 和 `sent = 平均(Z)` 哪个保留了「最后一个词是什么」的信息？
**答**：`Z[-1]`。平均会把每个位置的信息混在一起，而且第 25 课证明平均会把位置编码的贡献精确抵消。

**题 3**：如果 `backward_lm` 第 3 步写成「每个位置都分 `dsent/n`」，但正向用的是末位收口，梯度校验会通过吗？
**答**：不会。第 3 节 `day27_grad.py` 的「手滑②」实测 Wq 的相对误差是 6.62 倍；而且如果只拿 1 个词的前缀去验，两者碰巧一样，错误会被藏住 —— 所以验梯度要挑多词前缀。

---

## 七、第三步：新零件的反向传播 —— 先对答案，再训练

### 7.1 为什么加了头还要验梯度

第 26 课定过一条铁律：**写完反向传播，必须用中心差分对一遍**。
本课新加了词表头（`Wg` 105×16、`bg` 105），它接在第 26 课的 block 后面。只要有一处写错（比如忘了减 one-hot、收口反向写错），程序不会报错，只会悄悄把参数带偏，训练完 PPL 变差你还以为是模型不行。

中心差分公式（第 26 课学过，这里再用一次）：

`数值导数 = [ L(w + ε) − L(w − ε) ] / (2ε)`，本课取 `ε = 1e-5`

- `L(w + ε)`：把某个参数加一点点，重新算一次损失；
- `L(w − ε)`：减一点点，再算一次；
- 两个损失相减再除以 `2ε`，就是「损失对这个参数的敏感度」；
- 和手写的解析梯度比，相对误差小于 `1e-6` 才算通过。

**为什么取 2ε 而不是 ε？** 因为「加一点」和「减一点」取平均，能消掉大部分截断误差，精度从 O(ε) 提到 O(ε²)，这是数值微分的标准做法。

### 7.2 两个细节：为什么用 2 个词的前缀

本脚本用前缀「番茄 新鲜」猜「价格」（语料里真实存在的一道题）。为什么不拿「退款」这种单词前缀？

- 只有 1 个词时，层归一化的输入只有 1 个向量：减去均值后变成全 0，梯度恒为 0（第 26 课讲过的两条恒等式 `Σdx=0`、`dx·y=0`，n=1 时直接把梯度封死）；
- 只有 1 个词时，注意力只有一个位置，softmax 权重恒为 1，`Wq`、`Wk` 的梯度也是 0；
- 用 0 梯度去对答案，永远「通过」，验了个寂寞。

所以本脚本用 2 词前缀，并且**每个参数都挑「梯度绝对值最大」的那一格来验**，保证不是 0。

### 7.3 完整可运行代码：`code/day27_grad.py`

```python
# -*- coding: utf-8 -*-
"""
day27_grad.py —— 新零件的「铁律校验」：词表头的反向传播对不对？

第 26 课定下的规矩：写完反向传播，必须用「中心差分」对一遍。
本课新加的是一个 105 个出口的词表头（Wg 105×16、bg 105），
它接在第 26 课的 block 后面，所以要一起验：
    ① 词表头自己的两个参数：Wg、bg
    ② 穿过词表头、收口、一路传回 block 的参数：Wq、Wv、Wo、W1、W2、b1、b2

中心差分：想知道 ∂L/∂w，就把 w 加一点点 eps 算一次损失、减一点点 eps 再算一次，
    (L(w+eps) − L(w−eps)) / (2·eps)
和手写的梯度比，相对误差小于 1e-6 才算过。

顺带验两个「手滑版」：
    手滑①  dlogits 写成 p（忘了减 one-hot 的 1）→ bg 的梯度每个都多 1
    手滑②  末位收口反向写成「每个位置都分一份」（把 last 当 mean）→ block 梯度全错

运行：python day27_grad.py
"""
import copy
import math

import day24_data as A
import day27_data as D
import day27_lm as L


def line(ch="=", n=76):
    print(ch * n)


def loss_of(P, prefix, target, space):
    """给定参数，算一道填空题的损失"""
    _, loss, _ = L.forward_lm(prefix, space, P, target)
    return loss


def numeric_grad(P, key, i, j, prefix, target, space, eps=1e-5):
    """中心差分：对 P[key][i][j]（或 P[key][i]）求数值导数"""
    P1 = copy.deepcopy(P)
    P2 = copy.deepcopy(P)
    if j is None:
        P1[key][i] += eps
        P2[key][i] -= eps
    else:
        P1[key][i][j] += eps
        P2[key][i][j] -= eps
    return (loss_of(P1, prefix, target, space) - loss_of(P2, prefix, target, space)) / (2 * eps)


# ============================================================
sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.make_params()
prefix = ["番茄", "新鲜"]            # 用 2 个词的前缀：1 个词时层归一化梯度恒为 0
target = idx["价格"]

probs, loss, cache = L.forward_lm(prefix, space, P, target)
G = L.backward_lm(cache, P)

line()
print("一、一次前向：前缀「番茄 新鲜」→ 猜「价格」")
line()
print()
print("  损失 −ln p(价格) = %.6f" % loss)
print("  dlogits = p − y 里，目标词那一位 = %.6f，其余 104 位之和 = %.6f"
      % (G["bg"][target], sum(G["bg"]) - G["bg"][target]))
print("  注意：105 个 dlogits 加起来正好等于 0（概率总和恒为 1，这是必然的）")
print("        实际 Σ(p−y) = %.2e" % sum(probs[c] - (1.0 if c == target else 0.0) for c in range(L.V)))
print()

line()
print("二、十个参数逐个对答案：手写梯度 vs 中心差分")
line()
print()
# 每个参数挑「梯度绝对值最大」的那一格来验（保证不是 0，验得出真假）
picks = []
for key in ("Wg", "bg", "Wq", "Wk", "Wv", "Wo", "W1", "W2", "b1", "b2"):
    if isinstance(G[key][0], list):
        best, bi, bj = -1.0, 0, 0
        for i in range(len(G[key])):
            for j in range(len(G[key][i])):
                if abs(G[key][i][j]) > best:
                    best, bi, bj = abs(G[key][i][j]), i, j
        picks.append((key, bi, bj))
    else:
        best, bi = -1.0, 0
        for i in range(len(G[key])):
            if abs(G[key][i]) > best:
                best, bi = abs(G[key][i]), i
        picks.append((key, bi, None))
print("  %-6s %-10s %-16s %-16s %-12s" % ("参数", "位置", "手写梯度", "数值梯度", "相对误差"))
print("  " + "-" * 68)
worst = 0.0
for key, i, j in picks:
    ana = G[key][i] if j is None else G[key][i][j]
    num = numeric_grad(P, key, i, j, prefix, target, space)
    rel = abs(ana - num) / max(1e-12, abs(ana) + abs(num))
    worst = max(worst, rel)
    print("  %-6s %-10s %-16.8f %-16.8f %-12.2e"
          % (key, ("[%d]" % i) if j is None else ("[%d][%d]" % (i, j)), ana, num, rel))
print()
print("  最大相对误差：%.2e  → %s" % (worst, "通过（< 1e-6）" if worst < 1e-6 else "不通过！"))
print()
print("  顺带一个发现：Wq、Wk 的梯度比 Wv、Wo 小得多 —— 和第 26 课「梯度去哪了」一致。")
print()

line()
print("三、两个「手滑版」：不报错，但梯度是错的")
line()
print()
# 手滑①：dlogits 忘减 y
slip1 = copy.deepcopy(G)
for c in range(L.V):
    slip1["bg"][c] = probs[c]            # 忘了减 one-hot
print("  手滑① dlogits 写成 p（忘减 y）：")
print("    正确 bg[价格] = %+.8f，手滑版 = %+.8f，差 %+.8f（正好是 1）"
      % (G["bg"][target], slip1["bg"][target], slip1["bg"][target] - G["bg"][target]))
print("    正确 Σbg = %+.2e，手滑版 Σbg = %+.8f（不归零，说明概率总和没守住）"
      % (sum(G["bg"]), sum(slip1["bg"])))
print()

# 手滑②：末位收口反向写成平均（每个位置都分 dsent）
cache2 = dict(cache)
cache2["pool"] = "mean"
G2 = L.backward_lm(cache2, P)
best, bi, bj = -1.0, 0, 0
for i in range(len(G["Wq"])):
    for j in range(len(G["Wq"][i])):
        a, b = G["Wq"][i][j], G2["Wq"][i][j]
        rel = abs(a - b) / max(1e-12, abs(a))
        if abs(a) > 1e-4 and rel > best:
            best, bi, bj = rel, i, j
print("  手滑② 末位收口反向写成平均（每个位置都分 dsent）：")
print("    Wq[%d][%d]：正确 %+.8f，手滑版 %+.8f，相对差 %.2f 倍"
      % (bi, bj, G["Wq"][bi][bj], G2["Wq"][bi][bj], best))
print("    为什么错：末位收口只该给最后一个位置，平均收口却给每个位置各分 1/n（这里 2 个词就是各 1/2）。")
print("    如果只拿 1 个词的前缀来验，两条路碰巧一样，错误就藏住了 —— 验梯度要挑「多词前缀」。")
print()
print("  结论：反向传播只要有一处漏了、错了，数字不会报错，只会悄悄算歪。")
print("        所以每加一个新零件，都要拿中心差分对一遍。")
```

### 7.4 真实运行输出

```text
============================================================================
一、一次前向：前缀「番茄 新鲜」→ 猜「价格」
============================================================================

  损失 −ln p(价格) = 6.230896
  dlogits = p − y 里，目标词那一位 = -0.998032，其余 104 位之和 = 0.998032
  注意：105 个 dlogits 加起来正好等于 0（概率总和恒为 1，这是必然的）
        实际 Σ(p−y) = 1.33e-16

============================================================================
二、十个参数逐个对答案：手写梯度 vs 中心差分
============================================================================

  参数     位置         手写梯度             数值梯度             相对误差        
  --------------------------------------------------------------------
  Wg     [12][13]   -1.92394464      -1.92394464      5.99e-12    
  bg     [12]       -0.99803231      -0.99803231      9.83e-12    
  Wq     [8][15]    -0.24186864      -0.24186864      1.54e-10    
  Wk     [12][0]    -0.23654681      -0.23654681      3.87e-11    
  Wv     [1][15]    -1.66731252      -1.66731252      2.25e-12    
  Wo     [2][4]     2.13742493       2.13742493       1.06e-11    
  W1     [38][13]   0.92625713       0.92625713       1.09e-11    
  W2     [1][11]    1.73942923       1.73942923       7.68e-12    
  b1     [38]       0.49481823       0.49481823       1.52e-11    
  b2     [1]        0.73853694       0.73853694       1.60e-11    

  最大相对误差：1.54e-10  → 通过（< 1e-6）

  顺带一个发现：Wq、Wk 的梯度比 Wv、Wo 小得多 —— 和第 26 课「梯度去哪了」一致。

============================================================================
三、两个「手滑版」：不报错，但梯度是错的
============================================================================

  手滑① dlogits 写成 p（忘减 y）：
    正确 bg[价格] = -0.99803231，手滑版 = +0.00196769，差 +1.00000000（正好是 1）
    正确 Σbg = +1.33e-16，手滑版 Σbg = +1.00000000（不归零，说明概率总和没守住）

  手滑② 末位收口反向写成平均（每个位置都分 dsent）：
    Wq[11][5]：正确 -0.00016784，手滑版 +0.00094246，相对差 6.62 倍
    为什么错：末位收口只该给最后一个位置，平均收口却给每个位置各分 1/n（这里 2 个词就是各 1/2）。
    如果只拿 1 个词的前缀来验，两条路碰巧一样，错误就藏住了 —— 验梯度要挑「多词前缀」。

  结论：反向传播只要有一处漏了、错了，数字不会报错，只会悄悄算歪。
        所以每加一个新零件，都要拿中心差分对一遍。
```

### 7.5 代码拆解

**① `numeric_grad()`：中心差分**

```python
P1 = copy.deepcopy(P); P2 = copy.deepcopy(P)
P1[key][i][j] += eps; P2[key][i][j] -= eps
return (loss_of(P1) - loss_of(P2)) / (2 * eps)
```

- 必须 `deepcopy`！如果直接改原 `P`，第二次计算时参数已经被改过了（第 26 课也强调过）；
- `j is None` 时说明是偏置（一维列表 `bg` / `b1` / `b2`），直接 `P1[key][i] += eps`。

**② 为什么挑「梯度最大」的那一格**

脚本对每个参数扫一遍，找 `abs(G[key][...])` 最大的位置。这样：

- 不会是 0（不会出现 0 vs 0 的假通过）；
- 相对误差的计算有意义（分母不会太小）。

**③ 十个参数全部通过**

| 参数 | 位置 | 手写梯度 | 数值梯度 | 相对误差 |
|---|---|---|---|---|
| Wg | [12][13] | -1.92394464 | -1.92394464 | 5.99e-12 |
| bg | [12] | -0.99803231 | -0.99803231 | 9.83e-12 |
| Wq | [8][15] | -0.24186864 | -0.24186864 | 1.54e-10 |
| Wk | [12][0] | -0.23654681 | -0.23654681 | 3.87e-11 |
| Wv | [1][15] | -1.66731252 | -1.66731252 | 2.25e-12 |
| Wo | [2][4] | 2.13742493 | 2.13742493 | 1.06e-11 |
| W1 | [38][13] | 0.92625713 | 0.92625713 | 1.09e-11 |
| W2 | [1][11] | 1.73942923 | 1.73942923 | 7.68e-12 |
| b1 | [38] | 0.49481823 | 0.49481823 | 1.52e-11 |
| b2 | [1] | 0.73853694 | 0.73853694 | 1.60e-11 |

最大相对误差 **1.54e-10**，远小于 1e-6。这条链路——从词表头穿过末位收口、残差、归一化、注意力、前馈，一路回到 `Wq`——整条通了。

**④ 一个顺带的发现：`Wq`、`Wk` 的梯度比 `Wv`、`Wo` 小得多**

看表：`Wq` 0.24、`Wk` 0.24，而 `Wv` 1.67、`Wo` 2.14。这不是 bug，第 26 课「梯度去哪了」也量过：`Wq`、`Wk` 只占梯度总量的 0.1%，它们决定「看谁」，而损失对「看谁」没那么敏感。

**⑤ 两个手滑版（不报错，但梯度错）**

| 手滑 | 错在哪 | 实测后果 |
|---|---|---|
| 手滑① | `dlogits` 写成 `p`，忘了减 one-hot 的 1 | `bg[价格]` 从 -0.998 变成 +0.002，正好差 1；Σbg 从 0 变成 1 |
| 手滑② | 末位收口反向写成「每个位置都分 dsent/n」 | `Wq[11][5]` 从 -0.000168 变成 +0.000942，相对差 6.62 倍 |

- 手滑① 为什么差 1？因为 `dlogits = p − y`，目标词那一位 `y = 1`，忘了减就多出 1；其余 104 位 `y = 0` 不受影响。Σ(p−y) = 1−1 = 0 是必然的（概率和恒为 1），手滑版 Σbg = 1，一眼就能看出不对。
- 手滑② 为什么难发现？前缀只有 1 个词时，末位收口和平均收口碰巧一样（都是那一个位置），梯度校验照样过；一旦前缀有 2 个词以上，错误才暴露。

### 7.6 小自测

**题 1**：为什么梯度校验要挑「梯度最大」的参数，而不是随便抽一个？
**答**：很多参数的梯度可能是 0（比如死掉的 ReLU、1 词前缀下的归一化），0 对 0 永远「误差 0」，等于没验。

**题 2**：手滑① 里 `Σbg` 正确值是 1.33e-16，手滑版是 1.00000000，为什么正确值应该是 0？
**答**：因为 softmax 的 105 个概率和恒为 1，目标 one-hot 的和也恒为 1，所以 `Σ(p − y) = 1 − 1 = 0`。这是检查 softmax + 交叉熵梯度写得对不对的一个免费抓手。

**题 3**：中心差分里为什么要用 `deepcopy`？
**答**：避免改到原参数字典。如果 `P1` 和 `P2` 指向同一个对象，加完 `eps` 再减 `eps` 就互相覆盖，算出来的导数是错的。

---

## 八、第四步：训起来 —— 30 轮、10980 次前向反向

### 8.1 训练在干什么

一句话：**366 道填空题，每道题「前向算概率 → 反向算梯度 → 参数往反方向挪一小步」，重复 30 轮。**

- 1 轮 = 把 366 道题各过一遍（SGD，每道题更新一次参数）；
- 30 轮 = 366 × 30 = **10980 次更新**；
- 学习率 0.05，梯度裁剪阈值 5.0，随机种子 20261215；
- 本机实测耗时约 32 秒（每次跑略有浮动，看机器忙不忙）。

### 8.2 完整可运行代码：`code/day27_train.py`

```python
# -*- coding: utf-8 -*-
"""
day27_train.py —— 正题：把「猜下一个词」的语言模型训出来

第 26 课的模型只会判「好评 / 差评」；
本课换了词表头（105 个出口），用 81 条留言拆出的 366 道填空题训练 30 轮。

这一节看五件事：
  一、训练过程：损失和困惑度怎么降
  二、参数真的变了吗（重点看新加的词表头 Wg）
  三、训练完之后，模型怎么猜「下一个词」（看真实概率分布）
  四、困惑度横向对比：瞎猜 / 一元 / 二元 / Transformer
  五、把 4937 个参数存成存档（checkpoint），后面的脚本直接读档

注意：训练一次约 33 秒（366 道题 × 30 轮 = 10980 次前向 + 反向）。
      所以本脚本跑完会把参数写进 code/语言模型27.json，其它脚本不再重训。

运行：python day27_train.py
"""
import math
import os
import time

import day24_data as A
import day25_data as T
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")


def line(ch="=", n=76):
    print(ch * n)


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
rows = D.samples()
st = D.stats()

# ============================================================
line()
print("一、训练：366 道填空题，每道题「前向 → 反向 → 挪一步」")
line()
print()
print("  语料：%d 条留言 / %d 个词 / 平均每条 %.2f 词" % (st["n_sent"], st["n_tok"], st["avg_len"]))
print("  出口：105 个（103 个真词 + <BOS> + <EOS>）")
print("  填空题：%d 道 = %d 个词 + %d 个 <EOS>" % (len(rows), st["n_tok"], st["n_sent"]))
print("  参数：block %d + 词表头 %d（105×16 + 105）= %d 个"
      % (T.count_params(L.make_params()), L.V * L.DIM + L.V, L.count_params(L.make_params())))
print("  超参：学习率 0.05，30 轮，梯度裁剪 5.0，种子 %d" % L.SEED)
print()
t0 = time.time()
P0 = L.make_params()
init_loss = sum(L.forward_lm(pref, space, P0, tgt)[1] for pref, tgt in rows) / len(rows)
print("  训练前（随机权重）366 道题平均损失 %.4f，困惑度 %.2f" % (init_loss, math.exp(init_loss)))
print("  对照：闭眼瞎猜的损失是 ln(105)=%.4f（困惑度 105）；随机权重比瞎猜还差，" % math.log(105))
print("        因为它的概率乱偏，正确答案经常被分到很小的概率上。")
print()
P, hist = L.train_lm(rows, space, epochs=30, lr=0.05, verbose=True)
print()
print("  损失从 %.4f 降到 %.4f，降了 %.1f%%（本次耗时 %.1f 秒）"
      % (hist[0], hist[-1], 100.0 * (1 - hist[-1] / hist[0]), time.time() - t0))
print("  困惑度从 %.2f 降到 %.2f（exp(损失)）" % (math.exp(hist[0]), math.exp(hist[-1])))
print()
print("  损失曲线（每 3 轮一个点）：")
for i in range(0, len(hist), 3):
    bar = "#" * int(round(hist[i] * 8))
    print("    第 %2d 轮  %.4f  PPL %6.2f  %s" % (i + 1, hist[i], math.exp(hist[i]), bar))
print()
print("  注意：第 1 轮的 4.3980 是「边训边记」的平均，已经比初始的 %.4f 低了不少；" % init_loss)
print("  30 轮后降到 1.5233 —— 但这是**训练集**，它已经把 81 条留言背下来了。")
print()

# ============================================================
line()
print("二、参数真的变了：拿新加的词表头 Wg 和第 26 课的 block 对比")
line()
print()
P0 = L.make_params()
print("  Wg 是 105×16 的矩阵，看「退款」那一行前 6 个数（词表里 退款 的编号是 %d）：" % idx["退款"])
r = idx["退款"]
print("    训练前：%s" % ["%+.6f" % v for v in P0["Wg"][r][:6]])
print("    训练后：%s" % ["%+.6f" % v for v in P["Wg"][r][:6]])
print()
print("  %-6s %-14s %-14s %s" % ("参数", "变化量（长度）", "原始长度", "相对变化"))
print("  " + "-" * 58)
for k in ("Wg", "Wq", "Wk", "Wv", "Wo", "W1", "W2"):
    d = math.sqrt(sum((P[k][i][j] - P0[k][i][j]) ** 2
                      for i in range(len(P[k])) for j in range(len(P[k][0]))))
    base = math.sqrt(sum(v * v for row in P0[k] for v in row))
    print("  %-6s %-14.6f %-14.6f %.1f%%" % (k, d, base, 100.0 * d / base))
print()
bgd = math.sqrt(sum((P["bg"][i] - P0["bg"][i]) ** 2 for i in range(L.V)))
print("  bg（105 个底分）变化量 %.6f —— 它学到的就是「每个词有多常见」" % bgd)
top_bg = sorted(range(L.V), key=lambda c: -P["bg"][c])[:6]
print("  底分最高的 6 个出口：%s" % " / ".join("%s(%+.3f)" % (inv[c], P["bg"][c]) for c in top_bg))
print()

# ============================================================
line()
print("三、训练完之后，模型怎么猜「下一个词」")
line()
print()
for pref in (["退款"], ["团长"], ["价格"], ["番茄"]):
    p, _, _ = L.forward_lm(pref, space, P)
    order = sorted(range(L.V), key=lambda c: -p[c])
    h = entropy(p)
    acc = 0.0
    n90 = 0
    for c in order:
        acc += p[c]
        n90 += 1
        if acc >= 0.90:
            break
    print("  前缀「%s」：熵 %.4f，困惑度 %.2f，累加到 90%% 需要 %d 个词" % (" ".join(pref), h, math.exp(h), n90))
    print("    前 5 名：%s" % "  ".join("%s %.4f" % (inv[c], p[c]) for c in order[:5]))
print()
print("  读法：给「退款」，模型有 51.5% 的把握接「什么时候」、20.5% 接「没动静」；")
print("        给「价格」，它只在「实惠 50.7% / 便宜 39.5%」两个词之间摇摆。")
print("        这些概率不是查表查出来的，是 4937 个参数算出来的。")
print()

# ============================================================
line()
print("四、困惑度横向对比：瞎猜 / 一元 / 二元 / Transformer")
line()
print()
ppl_lm, ce_lm = L.ppl_lm(sents, space, P)
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp, _ = D.bigram_ppl()
print("  %-28s %-12s %s" % ("模型", "困惑度 PPL", "说明"))
print("  " + "-" * 70)
print("  %-28s %-12.4f %s" % ("瞎猜（105 个出口均分）", u, "什么都不会"))
print("  %-28s %-12.4f %s" % ("一元（只看词频）", up, "只知道「退款」很常见"))
print("  %-28s %-12.4f %s" % ("二元（只看前一个词）", bp, "只会背两词搭配"))
print("  %-28s %-12.4f %s" % ("Transformer 语言模型（本课）", ppl_lm, "4937 个参数，全参数训练"))
print()
print("  比二元降低 %.1f%%，比一元降低 %.1f%%，比瞎猜降低 %.1f%%"
      % (100 * (1 - ppl_lm / bp), 100 * (1 - ppl_lm / up), 100 * (1 - ppl_lm / u)))
print()
print("  但别高兴太早：这是**训练集**上的分数。模型 4937 个参数对 366 道题，")
print("  参数 / 题目 = %.1f 倍，它把 81 条留言几乎背下来了（下一页专门讲这个坑）。"
      % (L.count_params(P) / len(rows)))
print()

# ============================================================
line()
print("五、存档：训练一次，到处使用")
line()
print()
L.save_params(P, CKPT)
size = os.path.getsize(CKPT)
print("  参数已写入：%s（%d 字节）" % (os.path.basename(CKPT), size))
print("  读回来校验：%d 个键，Wg 形状 %d×%d，和训练完的完全一致：%s"
      % (len(P), len(P["Wg"]), len(P["Wg"][0]),
         all(P[k] == L.load_params(CKPT)[k] for k in P)))
print()
print("  后面 day27_sample.py / day27_ppl.py / day27_tune.py 都直接 load_params，")
print("  不再重新训练 —— 真实项目里这也是标准做法：训练和推理分开。")
```

### 8.3 真实运行输出

```text
============================================================================
一、训练：366 道填空题，每道题「前向 → 反向 → 挪一步」
============================================================================

  语料：81 条留言 / 285 个词 / 平均每条 3.52 词
  出口：105 个（103 个真词 + <BOS> + <EOS>）
  填空题：366 道 = 285 个词 + 81 个 <EOS>
  参数：block 3152 + 词表头 1785（105×16 + 105）= 4937 个
  超参：学习率 0.05，30 轮，梯度裁剪 5.0，种子 20261215

  训练前（随机权重）366 道题平均损失 5.6495，困惑度 284.14
  对照：闭眼瞎猜的损失是 ln(105)=4.6540（困惑度 105）；随机权重比瞎猜还差，
        因为它的概率乱偏，正确答案经常被分到很小的概率上。

    第   1 轮  平均损失 4.3980  困惑度 81.29
    第   6 轮  平均损失 2.7528  困惑度 15.69
    第  11 轮  平均损失 2.2458  困惑度 9.45
    第  16 轮  平均损失 1.9696  困惑度 7.17
    第  21 轮  平均损失 1.7253  困惑度 5.61
    第  26 轮  平均损失 1.6463  困惑度 5.19
    第  30 轮  平均损失 1.5233  困惑度 4.59

  损失从 4.3980 降到 1.5233，降了 65.4%（本次耗时 33.4 秒）
  困惑度从 81.29 降到 4.59（exp(损失)）

  损失曲线（每 3 轮一个点）：
    第  1 轮  4.3980  PPL  81.29  ###################################
    第  4 轮  3.1545  PPL  23.44  #########################
    第  7 轮  2.6113  PPL  13.62  #####################
    第 10 轮  2.3207  PPL  10.18  ###################
    第 13 轮  2.0960  PPL   8.13  #################
    第 16 轮  1.9696  PPL   7.17  ################
    第 19 轮  1.8086  PPL   6.10  ##############
    第 22 轮  1.7243  PPL   5.61  ##############
    第 25 轮  1.6352  PPL   5.13  #############
    第 28 轮  1.5737  PPL   4.82  #############

  注意：第 1 轮的 4.3980 是「边训边记」的平均，已经比初始的 5.6495 低了不少；
  30 轮后降到 1.5233 —— 但这是**训练集**，它已经把 81 条留言背下来了。

============================================================================
二、参数真的变了：拿新加的词表头 Wg 和第 26 课的 block 对比
============================================================================

  Wg 是 105×16 的矩阵，看「退款」那一行前 6 个数（词表里 退款 的编号是 94）：
    训练前：['+0.344858', '+0.511621', '+0.145052', '-0.185459', '-0.602165', '+0.472459']
    训练后：['-0.013270', '+0.973318', '-0.181544', '-0.783470', '-0.404781', '+0.225039']

  参数     变化量（长度）        原始长度           相对变化
  ----------------------------------------------------------
  Wg     18.719527      12.419205      150.7%
  Wq     2.807255       3.919002       71.6%
  Wk     2.956615       3.994491       74.0%
  Wv     4.884642       3.954935       123.5%
  Wo     3.041914       3.742691       81.3%
  W1     7.104712       7.791195       91.2%
  W2     7.930948       3.966424       200.0%

  bg（105 个底分）变化量 1.980785 —— 它学到的就是「每个词有多常见」
  底分最高的 6 个出口：价格(+0.901) / <EOS>(+0.532) / 配送(+0.515) / 便宜(+0.463) / 意思(+0.437) / 到货(+0.426)

============================================================================
三、训练完之后，模型怎么猜「下一个词」
============================================================================

  前缀「退款」：熵 1.7270，困惑度 5.62，累加到 90% 需要 6 个词
    前 5 名：什么时候 0.5154  没动静 0.2045  有点 0.0875  新鲜 0.0421  一斤 0.0354
  前缀「团长」：熵 1.6203，困惑度 5.05，累加到 90% 需要 4 个词
    前 5 名：辛苦 0.4654  回复 0.2745  帮忙 0.1307  服务 0.0402  群里 0.0177
  前缀「价格」：熵 1.2122，困惑度 3.36，累加到 90% 需要 2 个词
    前 5 名：实惠 0.5067  便宜 0.3952  质量 0.0292  值得 0.0164  果子 0.0122
  前缀「番茄」：熵 1.9631，困惑度 7.12，累加到 90% 需要 5 个词
    前 5 名：有点 0.3253  一斤 0.2443  炒蛋 0.1471  什么时候 0.1054  新鲜 0.0886

  读法：给「退款」，模型有 51.5% 的把握接「什么时候」、20.5% 接「没动静」；
        给「价格」，它只在「实惠 50.7% / 便宜 39.5%」两个词之间摇摆。
        这些概率不是查表查出来的，是 4937 个参数算出来的。

============================================================================
四、困惑度横向对比：瞎猜 / 一元 / 二元 / Transformer
============================================================================

  模型                           困惑度 PPL      说明
  ----------------------------------------------------------------------
  瞎猜（105 个出口均分）                105.0000     什么都不会
  一元（只看词频）                     58.2874      只知道「退款」很常见
  二元（只看前一个词）                   42.5831      只会背两词搭配
  Transformer 语言模型（本课）         3.8898       4937 个参数，全参数训练

  比二元降低 90.9%，比一元降低 93.3%，比瞎猜降低 96.3%

  但别高兴太早：这是**训练集**上的分数。模型 4937 个参数对 366 道题，
  参数 / 题目 = 13.5 倍，它把 81 条留言几乎背下来了（下一页专门讲这个坑）。

============================================================================
五、存档：训练一次，到处使用
============================================================================

  参数已写入：语言模型27.json（104720 字节）
  读回来校验：12 个键，Wg 形状 105×16，和训练完的完全一致：True

  后面 day27_sample.py / day27_ppl.py / day27_tune.py 都直接 load_params，
  不再重新训练 —— 真实项目里这也是标准做法：训练和推理分开。
```

### 8.4 代码拆解：五个数字看懂这次训练

**① 训练前（随机权重）：平均损失 5.6495，PPL 284.14**

你可能会问：瞎猜的损失不是 `ln(105) = 4.6540`（PPL 105）吗，怎么随机权重反而更差（5.65）？
因为随机权重给出的 105 个概率**不均匀**：它会给某些词 0.05、另一些词 0.001。如果正确答案恰好落在 0.001 那格，`−ln(0.001) = 6.9`，比瞎猜的 4.65 还惨。平均下来 5.65 比 4.65 差 —— 这是「乱猜比均匀猜更糟」的实证。

**② 第 1 轮结束：损失 4.3980，PPL 81.29**

第 1 轮的 4.3980 是「边训边记」的平均：这一轮里前 300 道题的更新已经让参数变好，后面的题占便宜，所以它比初始 5.6495 低了一大截。到第 30 轮，损失降到 **1.5233**，PPL **4.59**。

| 轮次 | 平均损失 | PPL |
|---|---|---|
| 训练前（随机） | 5.6495 | 284.14 |
| 第 1 轮 | 4.3980 | 81.29 |
| 第 4 轮 | 3.1545 | 23.44 |
| 第 10 轮 | 2.3207 | 10.18 |
| 第 16 轮 | 1.9696 | 7.17 |
| 第 22 轮 | 1.7243 | 5.61 |
| 第 28 轮 | 1.5737 | 4.82 |
| 第 30 轮 | 1.5233 | 4.59 |

注意：训练最后打印的「4.59」是**这一轮的平均损失取 exp**；后面 `ppl_lm` 用训好的最终参数重新过一遍全部 366 道题，得到 **3.8898**。两个数不一样很正常：前者是「边训边记」的平均，后者是「训完固定参数再考一遍」。

**③ 参数真的变了：词表头 Wg 变化 150.7%**

| 参数 | 变化量（长度） | 原始长度 | 相对变化 |
|---|---|---|---|
| Wg | 18.719527 | 12.419205 | **150.7%** |
| Wq | 2.807255 | 3.919002 | 71.6% |
| Wk | 2.956615 | 3.994491 | 74.0% |
| Wv | 4.884642 | 3.954935 | 123.5% |
| Wo | 3.041914 | 3.742691 | 81.3% |
| W1 | 7.104712 | 7.791195 | 91.2% |
| W2 | 7.930948 | 3.966424 | 200.0% |

- 新加的词表头变化最大（150.7%），因为「每个词该在什么上下文出现」这件事原来完全不会，要从零学；
- block 的七个矩阵也全动了（71%~200%），说明语言建模的梯度确实一路传回了底座；
- `bg`（105 个底分）变化量 1.980785，底分最高的 6 个出口：`价格(+0.901) / <EOS>(+0.532) / 配送(+0.515) / 便宜(+0.463) / 意思(+0.437) / 到货(+0.426)`。**`bg` 学到的就是「这个词有多常见」**：不管前缀是什么，这些词先加一点分。

**④ 训练完的模型怎么猜下一个词**

| 前缀 | 熵 H | 困惑度 e^H | 累加到 90% 需几个词 | 前 5 名（词 概率） |
|---|---|---|---|---|
| 退款 | 1.7270 | 5.62 | 6 | 什么时候 0.5154 / 没动静 0.2045 / 有点 0.0875 / 新鲜 0.0421 / 一斤 0.0354 |
| 团长 | 1.6203 | 5.05 | 4 | 辛苦 0.4654 / 回复 0.2745 / 帮忙 0.1307 / 服务 0.0402 / 群里 0.0177 |
| 价格 | 1.2122 | 3.36 | 2 | 实惠 0.5067 / 便宜 0.3952 / 质量 0.0292 / 值得 0.0164 / 果子 0.0122 |
| 番茄 | 1.9631 | 7.12 | 5 | 有点 0.3253 / 一斤 0.2443 / 炒蛋 0.1471 / 什么时候 0.1054 / 新鲜 0.0886 |

读法：

- 给「退款」，模型 51.5% 的把握接「什么时候」（语料里「退款 什么时候 到账」这类句子多），20.5% 接「没动静」（「退款 没动静」）；
- 给「价格」，它只在「实惠 50.7% / 便宜 39.5%」两个词之间摇摆 —— 这就是第 8 节 top-p 在 p=0.5 时只留 1 个、p=0.9 也只留 2 个的原因；
- 给「番茄」，候选很分散（熵 1.96，最大才 32.5%），因为番茄后面能接「有点 / 一斤 / 炒蛋 / 什么时候 / 新鲜」好几种模板。

**⑤ 横向对比：PPL 3.8898 是什么水平**

| 模型 | 困惑度 PPL | 说明 |
|---|---|---|
| 瞎猜（105 个出口均分） | 105.0000 | 零知识 |
| 一元（只看词频，alpha=1） | 58.2874 | 只背词频 |
| 二元（只看前一个词，alpha=1） | 42.5831 | 被平滑罚惨了，不公平 |
| 二元（只看前一个词，alpha=0.01） | 4.5062 | 调好平滑后的公平对手 |
| **Transformer 语言模型（本课）** | **3.8898** | 4937 参数全参数训练 |

- 比 alpha=1 的二元降低 90.9% —— 但这是假象，因为二元被 alpha=1 罚惨了；
- 把二元的 alpha 调到 0.01，它的 PPL 是 4.5062，Transformer 只低 **13.7%**；
- 这告诉我们两件事：① 81 条模板语料上，一个数数的二元模型其实很强；② **比对手之前，先把对手调到最好**，否则你赢的只是「没调参的对手」。

**⑥ 别高兴太早：13.5 倍过拟合**

4937 个参数对 366 道填空题，参数 / 题目 = **13.5 倍**。模型把 81 条留言几乎背下来了 —— 所以训练集 PPL 3.89 好看，不代表它真会写新句子。第 10 节会看到：换到 16 条没训过的留言，二元模型从 4.39 掉到 22.99，那才是「没见过」的真实样子。

**⑦ 存档：训练和推理分开**

训练一次 32 秒，没必要每个脚本都重训。`day27_train.py` 把 4937 个参数写进 `code/语言模型27.json`（104720 字节），后面的 `day27_sample.py` / `day27_ppl.py` / `day27_tune.py` 都直接 `load_params` 读档。

> 记住：**训练（train）和推理（inference）分开** 是真实项目的标准做法。你用的 ChatGPT 也是一个存档（几百 GB 的权重），不会每次提问都重训一遍。

### 8.5 小自测

**题 1**：为什么训练前随机权重的损失 5.6495 会比「瞎猜」的 4.6540 还差？
**答**：瞎猜是 105 个出口均匀分概率；随机权重的概率有高有低，正确答案常常被分到很小的概率上，`−ln p` 被放大，平均下来更差。

**题 2**：训练日志最后打印「困惑度 4.59」，但 `ppl_lm` 算出 3.8898，是 bug 吗？
**答**：不是。4.59 是第 30 轮「边训边记」的平均损失取 exp；3.8898 是训练结束后用固定参数重新过一遍 366 道题的结果。后者才是模型最终的训练集 PPL。

**题 3**：`bg` 底分最高的词是「价格」，这说明什么？
**答**：说明「价格」在语料里出现得多、且经常是某个前缀之后的高概率选择；`bg` 学的是「不看上下文时的词频先验」，和第 18 课朴素贝叶斯的先验概率是一个角色。

---

## 九、第五步：四种采样策略 —— 同一个模型，四种挑法

模型每步都给你 105 个概率。怎么从里面挑一个词？这就是**采样策略**（sampling strategy）。
本课讲四种：贪心、温度、top-k、top-p。它们的区别只有一句话：

> **贪心是「只信第一名」；温度是「把概率拧尖/拧平再抽签」；top-k 是「先砍到前 k 名再抽」；top-p 是「先砍到累计概率 p 再抽」。**

### 9.1 贪心（greedy）：永远挑概率最大的那个

**做法**：`argmax(probs)`，不需要随机数。

**实测输出**（前缀空，换 3 个随机种子）：

| 种子 | 生成结果 |
|---|---|
| 1 | 价格实惠质量不错 |
| 2 | 价格实惠质量不错 |
| 3 | 价格实惠质量不错 |

前缀「退款」：3 个种子都是「什么时候到账」。

**两个特点：**

1. **完全确定**：种子根本用不上，跑 100 次都一样。好处是可复现，坏处是「一个开头只有一种结局」；
2. **容易复读**：如果强制它不许停笔（`stop_eos=False`，把 `<EOS>` 概率清零），写 24 个词会变成：

```
价格实惠质量不错理赔理赔通知到货提前理赔理赔理赔理赔果子理赔理赔便宜便宜便宜便宜便宜便宜便宜便宜
```

看出来了没？「理赔」连续 8 次、「便宜」连续 8 次。为什么？因为贪心每次都选当下最稳的词，一旦走进某个循环（「理赔 → 理赔」概率最高），就永远出不来。

**土办法治复读**：`forbid_repeat=True`，已经写过的词概率清零。

```
价格实惠质量不错理赔通知到货提前果子补发便宜还买太薄团长提早拍照很乱门口没人几点货堆分量下次菜市场
```

24 个词全不重复了，但句子开始乱 —— 因为「不许重复」是硬规则，不是模型学会了通顺。真正治复读要靠训练数据 + `repetition penalty`（把已出现词的概率按比例压低，不是一刀切清零）。

### 9.2 温度（temperature）：不改排名，只改「第一名占多少」

**做法**：把概率开 `1/T` 次方，再归一化：

`q_i = p_i^(1/T) / Σ p_j^(1/T)`

（等价的写法是 `softmax(logits / T)`，第 9 节手算会证明两条路一模一样。）

**实测：前缀「退款」的 Top5 在不同温度下怎么变**

| 温度 T | 什么时候 | 没动静 | 有点 | 新鲜 | 一斤 | 熵 H |
|---|---|---|---|---|---|---|
| 0.3 | **0.9532** | 0.0438 | 0.0026 | 0.0002 | 0.0001 | 0.2021 |
| 0.5 | 0.8310 | 0.1309 | 0.0240 | 0.0055 | 0.0039 | 0.5899 |
| 1.0 | 0.5154 | 0.2045 | 0.0875 | 0.0421 | 0.0354 | 1.7270 |
| 1.5 | 0.2972 | 0.1605 | 0.0911 | 0.0559 | 0.0499 | 2.8529 |
| 2.0 | 0.1786 | 0.1125 | 0.0736 | 0.0510 | 0.0468 | 3.5765 |

**三句话记住温度：**

1. **排名从头到尾没变**：什么时候 > 没动静 > 有点 > 新鲜 > 一斤，温度再高也不会让第五名变第一；
2. **只改集中度**：T=0.3 时第一名占 95.3%（几乎等于贪心），T=2.0 时只剩 17.9%（开始敢乱接）；
3. **熵跟着变**：T 越小熵越小（越确定），T 越大熵越大（越犹豫）。

**温度对生成结果的影响**（前缀空，种子 1/2/3）：

| 温度 | 种子 1 | 种子 2 | 种子 3 |
|---|---|---|---|
| 0.3 | 价格实惠质量不错 | 鸡蛋挤坏心疼 | 价格实惠质量推荐 |
| 0.7 | 价格实惠质量不错 | 鸡蛋没货拍照方便 | 压坏果子拍照补发 |
| 1.0 | 价格实惠质量不错 | 鸡蛋缺货坏果 | 取货点太远 |
| 1.5 | 几点货堆找了帮忙态度 | 鸡蛋退钱到账 | 取货点师傅催一下 |

### 9.3 top-k：只留概率最高的 k 个，砍完重新归一化

**做法**：按概率从高到低排序，只保留前 k 个，其余概率清零，然后除以新的总和（重新归一化），再抽签。

**为什么必须重新归一化？** 砍掉尾巴后剩下的概率加起来不到 1（比如前 3 名加起来 0.8075），不归一化的话抽签范围对不上。

**实测：前缀「退款」**

| k | 留下个数 | 第一名概率 | 原前 5 名合计 | 前 5 名是谁 |
|---|---|---|---|---|
| 1 | 1 | 1.0000 | 0.8850 | 什么时候 |
| 2 | 2 | 0.7159 | 0.8850 | 什么时候 没动静 |
| 3 | 3 | 0.6383 | 0.8850 | 什么时候 没动静 有点 |
| 5 | 5 | 0.5824 | 0.8850 | 什么时候 没动静 有点 新鲜 一斤 |
| 10 | 10 | 0.5449 | 0.8850 | 什么时候 没动静 有点 新鲜 一斤 |
| 20 | 20 | 0.5272 | 0.8850 | 什么时候 没动静 有点 新鲜 一斤 |

- **k=1 就是贪心**：第一名被归一化成 1.0000；
- k 越大，第一名概率越接近原始值 0.5154，长尾的词也有机会被抽到；
- 实测生成（前缀「退款」，种子 1/2/3）：
  - k=3 → 什么时候到账 ｜ 没动静 ｜ 什么时候到账
  - k=5 → 什么时候到账 ｜ 没动静 ｜ 什么时候到账
  - k=20 → 什么时候到货 ｜ 炒蛋服务很好 ｜ 什么时候到账

**top-k 的缺点**：k 是**死数字**。模型很有把握时（第一名 0.95），k=50 会把一堆 0.001 的垃圾词也放进来；模型很没把握时（第一名 0.1），k=5 又把可能的好词砍掉了。

### 9.4 top-p：累加到 p 就停（核采样 nucleus sampling）

**做法**：概率从高到低累加，累加到 ≥ p 就停，只留这几个词，重新归一化，再抽签。

**实测：前缀「退款」的概率累加表**

| 名次 | 词 | 概率 | 累计 |
|---|---|---|---|
| 1 | 什么时候 | 0.5154 | 0.5154 |
| 2 | 没动静 | 0.2045 | 0.7200 |
| 3 | 有点 | 0.0875 | 0.8075 |
| 4 | 新鲜 | 0.0421 | 0.8495 |
| 5 | 一斤 | 0.0354 | 0.8850 |
| 6 | 退钱 | 0.0338 | 0.9188 |
| 7 | 炒蛋 | 0.0126 | 0.9313 |
| 8 | 价格 | 0.0052 | 0.9365 |
| 9 | 挤坏 | 0.0047 | 0.9413 |
| 10 | 包装 | 0.0046 | 0.9459 |

**不同阈值留下几个：**

| 阈值 p | 留下个数 | 留下的词 |
|---|---|---|
| 0.50 | 1 | 什么时候 |
| 0.70 | 2 | 什么时候 没动静 |
| 0.80 | 3 | 什么时候 没动静 有点 |
| 0.90 | 6 | 什么时候 没动静 有点 新鲜 一斤 退钱 |
| 0.95 | 12 | 前 6 个 + 炒蛋 价格 挤坏 包装 … |
| 0.99 | 32 | …（长尾全进来了） |

- p=0.50 只留 1 个，因为「什么时候」自己就占 51.5%；
- p=0.90 要留 6 个，因为前 5 名累计才 0.8850，还差一点；
- **候选个数跟着「模型的把握」自动伸缩**：模型有把握时少留，没把握时多留 —— 这就是 top-p 比 top-k 聪明的地方。

### 9.5 同台对比 + 一步一看：把自回归摊开

同一个前缀「退款」、同一个种子 2，四种策略各写一条：

| 策略 | 输出 |
|---|---|
| 贪心 | 什么时候到账 |
| 温度 T=1.0 | 直接直接 |
| top-k = 5 | 没动静 |
| top-p = 0.9 | 没动静 |

**种子 2 的 top-p=0.9 这条是怎么长出来的：**

| 步 | 当前前缀 | 前 3 名候选（概率） | 抽中 |
|---|---|---|---|
| 1 | 退款 | 什么时候 0.515 / 没动静 0.205 / 有点 0.088 | 没动静 → 接回前缀 |
| 2 | 退款 没动静 | `<EOS>` 0.696 / 到账 0.096 / 到货 0.090 | `<EOS>` → 停笔 |

最终写出：**没动静**。

- 第 1 步抽到「没动静」后，它变成前缀的一部分；
- 第 2 步模型看到「退款 没动静」，69.6% 的把握认为这句话该结束了，于是抽到 `<EOS>` 停笔；
- 如果第 2 步没抽到 `<EOS>`，而是抽到「到账」，就会继续写「退款 没动静 到账」……

> 记住：**自回归 = 把每一步的输出接回输入**。少了这一下，就不是句子，只是一堆「同一个开头的下一个词」（第 12 节坑 5 会演示）。

### 9.6 完整可运行代码：`code/day27_sample.py`

```python
# -*- coding: utf-8 -*-
"""
day27_sample.py —— 让它自己写字：四种采样策略同台对比

模型只有 4937 个参数、语料只有 81 条留言，所以它写不出什么好文章；
但它把「怎么挑下一个词」这件事演示得清清楚楚。

本文件五节：
  一、贪心 greedy：永远挑第一名 → 每次输出一模一样，还会原地打转
  二、温度 temperature：同一个模型，T 一拧，概率分布整个变形
  三、top-k：只留前 k 名，砍完重新归一化
  四、top-p：累加到 p 就停，候选个数随把握自动伸缩
  五、同台对比 + 一步一看：把「自回归」的每一步摊开

运行：python day27_sample.py   （读取 day27_train.py 存下的 语言模型27.json，不重训）
"""
import math
import os

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=76):
    print(ch * n)


def show(pref, **kw):
    """生成一条并拼成字符串（不含前缀）"""
    return "".join(L.generate(pref, space, P, max_new=12, **kw))


# ============================================================
line()
print("一、贪心 greedy：永远挑概率最大的那个")
line()
print()
print("  前缀「（空）」、换 3 个随机种子，各生成 3 次：")
for s in (1, 2, 3):
    print("    种子 %d → %s" % (s, show([], strategy="greedy", seed=s)))
print()
print("  前缀「退款」、换 3 个随机种子：")
for s in (1, 2, 3):
    print("    种子 %d → %s" % (s, show(["退款"], strategy="greedy", seed=s)))
print()
print("  贪心的特点：种子根本用不上（没有随机抽签这一步），所以 3 次完全一样。")
print("  它写的都是语料里真实出现过的句子 —— 因为它是「背书式」地挑最熟的那条路。")
print()
print("  如果不许它停（把 <EOS> 概率清零），贪心会怎样？")
loop = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False))
print("    %s" % loop)
print("  → 掉进循环了：同一串词反复出现。这就是「贪心复读」。")
print("  土办法治复读：禁止选已经写过的词（forbid_repeat=True）：")
fixed = "".join(L.generate([], space, P, max_new=24, strategy="greedy",
                          stop_eos=False, forbid_repeat=True))
print("    %s" % fixed)
print("  不复读了，但句子开始乱 —— 因为「不许重复」是硬规则，不是模型学会了通顺。")
print()

# ============================================================
line()
print("二、温度 temperature：不改排名，只改「第一名占多少」")
line()
print()
p_ref, _, _ = L.forward_lm(["退款"], space, P)
order = sorted(range(L.V), key=lambda c: -p_ref[c])[:5]
print("  前缀「退款」的原始概率前 5 名，在不同温度下的变化：")
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %-8s" % ("温度T", inv[order[0]], inv[order[1]],
                                                inv[order[2]], inv[order[3]], inv[order[4]], "熵H"))
print("  " + "-" * 78)
for T in (0.3, 0.5, 1.0, 1.5, 2.0):
    q = [v ** (1.0 / T) for v in p_ref]
    s = sum(q)
    q = [v / s for v in q]
    h = -sum(v * math.log(v) for v in q if v > 0)
    print("  %-8.1f %-10.4f %-10.4f %-10.4f %-10.4f %-10.4f %-8.4f"
          % (T, q[order[0]], q[order[1]], q[order[2]], q[order[3]], q[order[4]], h))
print()
print("  排名从头到尾没变（什么时候 > 没动静 > 有点 > 新鲜 > 一斤）；")
print("  T=0.3 时第一名占 95.3%（几乎等于贪心），T=2.0 时只剩 17.9%（开始敢乱接）。")
print()
print("  温度对生成结果的影响（前缀空，种子 1/2/3）：")
for T in (0.3, 0.7, 1.0, 1.5):
    outs = [show([], strategy="temp", temp=T, seed=s) for s in (1, 2, 3)]
    print("    T=%.1f → %s" % (T, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("三、top-k：只留前 k 名，砍完重新归一化")
line()
print()
print("  前缀「退款」：k 一变，留下几个、第一名占多少、还剩多少概率质量")
print("  %-8s %-10s %-12s %-14s %s" % ("k", "留下个数", "第一名概率", "原前5名合计", "前 5 名是谁"))
print("  " + "-" * 74)
for k in (1, 2, 3, 5, 10, 20):
    o = sorted(range(L.V), key=lambda c: -p_ref[c])[:k]
    keep = set(o)
    q = [p_ref[c] if c in keep else 0.0 for c in range(L.V)]
    s = sum(q)
    q = [v / s for v in q]
    names = " ".join(inv[c] for c in o[:5])
    print("  %-8d %-10d %-12.4f %-14.4f %s"
          % (k, k, q[order[0]], sum(p_ref[c] for c in order[:5]), names))
print()
print("  k=1 就是贪心（第一名概率被归一化成 1.0000）；k 越大越接近原始分布。")
print()
print("  top-k 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：")
for k in (3, 5, 20):
    outs = [show(["退款"], strategy="temp", temp=1.0, k=k, seed=s) for s in (1, 2, 3)]
    print("    k=%-3d → %s" % (k, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("四、top-p：累加到 p 就停（核采样）")
line()
print()
print("  前缀「退款」，把概率从高到低累加：")
acc = 0.0
for rank, c in enumerate(sorted(range(L.V), key=lambda c: -p_ref[c])[:10], 1):
    acc += p_ref[c]
    print("    第 %2d 名 %-6s 概率 %.4f   累计 %.4f" % (rank, inv[c], p_ref[c], acc))
print()
print("  %-8s %-8s %s" % ("阈值p", "留下个数", "留下的词"))
print("  " + "-" * 70)
for tp in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    o = sorted(range(L.V), key=lambda c: -p_ref[c])
    keep, cum = [], 0.0
    for c in o:
        keep.append(c)
        cum += p_ref[c]
        if cum >= tp:
            break
    print("  %-8.2f %-8d %s" % (tp, len(keep), " ".join(inv[c] for c in keep[:8]) +
                                (" ..." if len(keep) > 8 else "")))
print()
print("  看 p=0.50 只留 1 个词（「什么时候」自己就占 51.5%），p=0.90 要留 6 个。")
print("  这就是 top-p 比 top-k 聪明的地方：候选个数跟着「模型的把握」自动变。")
print()
print("  top-p 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：")
for tp in (0.7, 0.9):
    outs = [show(["退款"], strategy="temp", temp=1.0, top_p=tp, seed=s) for s in (1, 2, 3)]
    print("    p=%.1f → %s" % (tp, " ｜ ".join(outs)))
print()

# ============================================================
line()
print("五、同台对比 + 一步一看：把自回归摊开")
line()
print()
print("  同一个前缀「退款」、同一个种子 2，四种策略各写一条：")
print("    贪心          → %s" % show(["退款"], strategy="greedy", seed=2))
print("    温度 T=1.0    → %s" % show(["退款"], strategy="temp", temp=1.0, seed=2))
print("    top-k = 5     → %s" % show(["退款"], strategy="temp", temp=1.0, k=5, seed=2))
print("    top-p = 0.9   → %s" % show(["退款"], strategy="temp", temp=1.0, top_p=0.9, seed=2))
print()
print("  种子 2 的 top-p=0.9 这条是怎么一个词一个词长出来的（每步看前 3 名）：")
trace = []
out = L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0,
                 top_p=0.9, seed=2, trace=trace)
seq = ["退款"] + out
for step, cand in enumerate(trace):
    top3 = "  ".join("%s %.3f" % (w, p) for w, p in cand[:3])
    print("    第 %d 步  前缀「%s」" % (step + 1, " ".join(seq[:step + 1])))
    print("            前 3 名：%s" % top3)
    if step + 1 < len(seq):
        print("            抽中「%s」→ 接回前缀" % seq[step + 1])
    else:
        print("            抽中「<EOS>」→ 停笔")
print()
print("  最终写出来：%s" % " ".join(out))
print("  每一步的输出都变成下一步的输入 —— 这就是「自回归」（autoregressive）。")
```

### 9.7 真实运行输出

```text
============================================================================
一、贪心 greedy：永远挑概率最大的那个
============================================================================

  前缀「（空）」、换 3 个随机种子，各生成 3 次：
    种子 1 → 价格实惠质量不错
    种子 2 → 价格实惠质量不错
    种子 3 → 价格实惠质量不错

  前缀「退款」、换 3 个随机种子：
    种子 1 → 什么时候到账
    种子 2 → 什么时候到账
    种子 3 → 什么时候到账

  贪心的特点：种子根本用不上（没有随机抽签这一步），所以 3 次完全一样。
  它写的都是语料里真实出现过的句子 —— 因为它是「背书式」地挑最熟的那条路。

  如果不许它停（把 <EOS> 概率清零），贪心会怎样？
    价格实惠质量不错理赔理赔通知到货提前理赔理赔理赔理赔果子理赔理赔便宜便宜便宜便宜便宜便宜便宜便宜
  → 掉进循环了：同一串词反复出现。这就是「贪心复读」。
  土办法治复读：禁止选已经写过的词（forbid_repeat=True）：
    价格实惠质量不错理赔通知到货提前果子补发便宜还买太薄团长提早拍照很乱门口没人几点货堆分量下次菜市场
  不复读了，但句子开始乱 —— 因为「不许重复」是硬规则，不是模型学会了通顺。

============================================================================
二、温度 temperature：不改排名，只改「第一名占多少」
============================================================================

  前缀「退款」的原始概率前 5 名，在不同温度下的变化：

  温度T      什么时候       没动静        有点         新鲜         一斤         熵H      
  ------------------------------------------------------------------------------
  0.3      0.9532     0.0438     0.0026     0.0002     0.0001     0.2021  
  0.5      0.8310     0.1309     0.0240     0.0055     0.0039     0.5899  
  1.0      0.5154     0.2045     0.0875     0.0421     0.0354     1.7270  
  1.5      0.2972     0.1605     0.0911     0.0559     0.0499     2.8529  
  2.0      0.1786     0.1125     0.0736     0.0510     0.0468     3.5765  

  排名从头到尾没变（什么时候 > 没动静 > 有点 > 新鲜 > 一斤）；
  T=0.3 时第一名占 95.3%（几乎等于贪心），T=2.0 时只剩 17.9%（开始敢乱接）。

  温度对生成结果的影响（前缀空，种子 1/2/3）：
    T=0.3 → 价格实惠质量不错 ｜ 鸡蛋挤坏心疼 ｜ 价格实惠质量推荐
    T=0.7 → 价格实惠质量不错 ｜ 鸡蛋没货拍照方便 ｜ 压坏果子拍照补发
    T=1.0 → 价格实惠质量不错 ｜ 鸡蛋缺货坏果 ｜ 取货点太远
    T=1.5 → 几点货堆找了帮忙态度 ｜ 鸡蛋退钱到账 ｜ 取货点师傅催一下

============================================================================
三、top-k：只留前 k 名，砍完重新归一化
============================================================================

  前缀「退款」：k 一变，留下几个、第一名占多少、还剩多少概率质量
  k        留下个数       第一名概率        原前5名合计         前 5 名是谁
  --------------------------------------------------------------------------
  1        1          1.0000       0.8850         什么时候
  2        2          0.7159       0.8850         什么时候 没动静
  3        3          0.6383       0.8850         什么时候 没动静 有点
  5        5          0.5824       0.8850         什么时候 没动静 有点 新鲜 一斤
  10       10         0.5449       0.8850         什么时候 没动静 有点 新鲜 一斤
  20       20         0.5272       0.8850         什么时候 没动静 有点 新鲜 一斤

  k=1 就是贪心（第一名概率被归一化成 1.0000）；k 越大越接近原始分布。

  top-k 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：
    k=3   → 什么时候到账 ｜ 没动静 ｜ 什么时候到账
    k=5   → 什么时候到账 ｜ 没动静 ｜ 什么时候到账
    k=20  → 什么时候到货 ｜ 炒蛋服务很好 ｜ 什么时候到账

============================================================================
四、top-p：累加到 p 就停（核采样）
============================================================================

  前缀「退款」，把概率从高到低累加：
    第  1 名 什么时候   概率 0.5154   累计 0.5154
    第  2 名 没动静    概率 0.2045   累计 0.7200
    第  3 名 有点     概率 0.0875   累计 0.8075
    第  4 名 新鲜     概率 0.0421   累计 0.8495
    第  5 名 一斤     概率 0.0354   累计 0.8850
    第  6 名 退钱     概率 0.0338   累计 0.9188
    第  7 名 炒蛋     概率 0.0126   累计 0.9313
    第  8 名 价格     概率 0.0052   累计 0.9365
    第  9 名 挤坏     概率 0.0047   累计 0.9413
    第 10 名 包装     概率 0.0046   累计 0.9459

  阈值p      留下个数     留下的词
  ----------------------------------------------------------------------
  0.50     1        什么时候
  0.70     2        什么时候 没动静
  0.80     3        什么时候 没动静 有点
  0.90     6        什么时候 没动静 有点 新鲜 一斤 退钱
  0.95     12       什么时候 没动静 有点 新鲜 一斤 退钱 炒蛋 价格 ...
  0.99     32       什么时候 没动静 有点 新鲜 一斤 退钱 炒蛋 价格 ...

  看 p=0.50 只留 1 个词（「什么时候」自己就占 51.5%），p=0.90 要留 6 个。
  这就是 top-p 比 top-k 聪明的地方：候选个数跟着「模型的把握」自动变。

  top-p 生成结果（前缀「退款」，种子 1/2/3，T=1.0）：
    p=0.7 → 什么时候到账 ｜ 没动静 ｜ 什么时候到账
    p=0.9 → 什么时候到账 ｜ 没动静 ｜ 什么时候到账

============================================================================
五、同台对比 + 一步一看：把自回归摊开
============================================================================

  同一个前缀「退款」、同一个种子 2，四种策略各写一条：
    贪心          → 什么时候到账
    温度 T=1.0    → 直接直接
    top-k = 5     → 没动静
    top-p = 0.9   → 没动静

  种子 2 的 top-p=0.9 这条是怎么一个词一个词长出来的（每步看前 3 名）：
    第 1 步  前缀「退款」
            前 3 名：什么时候 0.515  没动静 0.205  有点 0.088
            抽中「没动静」→ 接回前缀
    第 2 步  前缀「退款 没动静」
            前 3 名：<EOS> 0.696  到账 0.096  到货 0.090
            抽中「<EOS>」→ 停笔

  最终写出来：没动静
  每一步的输出都变成下一步的输入 —— 这就是「自回归」（autoregressive）。
```

### 9.8 代码拆解

**① `show(pref, **kw)`：一行代码生成**

`"".join(L.generate(pref, space, P, max_new=12, **kw))`，把词列表拼成字符串方便看。

**② 为什么贪心换种子不变？**

`pick_next` 的 greedy 分支直接 `max(range(105), key=...)`，**从头到尾没调用 `rng`**，所以种子参数不起作用。而温度/top-k/top-p 最后都有一步「按概率抽签」：`x = rng.random()`，种子决定抽签序列，所以同种子可复现、不同种子不同。

**③ top-p 的边界：为什么是「≥」而不是「>」**

手算例子（第 9 节）：概率 `[0.6439, 0.2369, 0.0871, 0.0321]`，p=0.85 时：
累计 0.6439 < 0.85 → 继续；加上 0.2369 得 0.8808 ≥ 0.85 → 停。留下 2 个。
如果写成 `>` 也停（0.8808 > 0.85）；但 p=0.5 时，若第一名概率正好 0.5，用 `>` 会多留一个，用 `≥` 刚好只留 1 个。实现里用 `>=` 更符合「至少覆盖 p 的质量」。

**④ `trace` 怎么用**

`generate(..., trace=[])` 会在每一步把前 5 名 `(词, 概率)` 追加进列表。脚本最后打印「第 1 步 / 第 2 步」，就是靠它。

**⑤ `stop_eos=False` 与 `forbid_repeat=True` 的顺序**

先把 `<EOS>` 清零，再把已写过的词清零，最后统一判断「如果全被清零了就停」并重新归一化。注意 `forbid_repeat` 对贪心也有效：贪心会在剩下的词里挑概率最大的，于是「不复读但乱」。

### 9.9 四种策略怎么选（实战建议）

| 场景 | 推荐策略 | 理由 |
|---|---|---|
| 要可复现、要标准答案 | 贪心（T=0 / k=1） | 每次一样，方便测试 |
| 写文案、要多样性 | 温度 0.7~1.0 + top-p 0.9 | GPT 类模型的常见默认组合 |
| 只想砍掉离谱长尾 | top-p 0.9~0.95 | 候选数自动伸缩，比固定 k 省心 |
| 想要「差不多但有变化」 | top-k 3~20 | 实现最简单，但 k 要按语料调 |
| 做数学题 / 写代码 | 低温度（0.1~0.3）或贪心 | 要稳、要准，不要发散 |

### 9.10 小自测

**题 1**：温度从 1.0 调到 0.5，Top1 从 0.5154 变成 0.8310，Top1 还是「什么时候」吗？为什么？
**答**：还是。温度对每个概率做单调变换（开 1/T 次方），不改变大小顺序，只改变差距；0.5154^(2) 与 0.2045^(2) 的比值比原来更大，所以第一名更突出。

**题 2**：top-k=5 和 top-p=0.9 在「退款」上，哪个留的候选多？各自留了几个？
**答**：top-k=5 留 5 个；top-p=0.9 留 6 个（前 5 名累计 0.8850 < 0.9，要加上第 6 名「退钱」才到 0.9188）。

**题 3**：贪心 + `stop_eos=False` 为什么会复读？`forbid_repeat=True` 为什么不算真正解决？
**答**：贪心每步都选当下概率最高的词，进入「理赔 → 理赔」这种循环后出不来；`forbid_repeat` 只是用硬规则禁止重复，模型并没有学会通顺，结果变成「不重复的随机游走」。

---

## 十、数学补课：把温度、top-k、top-p、困惑度全部手算一遍

这一节不碰模型，只拿 4 个候选的小例子把公式摊开。数学薄弱的同学请按顺序读，每一步都只有加减乘除和 exp/ln。

### 10.1 先补三个基础：exp、ln、几何平均

**① exp(x) 是什么？**
`exp(x) = e 的 x 次方`，e ≈ 2.71828。它的作用是**把任意实数（包括负数）变成正数**：

| x | -2 | -1 | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|---|
| exp(x) | 0.1353 | 0.3679 | 1.0000 | 2.7183 | 7.3891 | 20.0855 |

**② ln(x) 是什么？**
`ln` 是 exp 的反函数：`ln(exp(x)) = x`。它只对正数有定义（所以概率不能为 0）：

| x | 0.1 | 0.25 | 0.5 | 1 | 2 | 4 | 105 |
|---|---|---|---|---|---|---|---|
| ln(x) | -2.3026 | -1.3863 | -0.6931 | 0 | 0.6931 | 1.3863 | 4.6540 |

注意 `ln(0.5) = -0.6931`，所以 `−ln(0.5) = +0.6931`（惊讶度是正的：概率越低越惊讶）。

**③ 几何平均是什么？**
n 个数相乘再开 n 次方。比如 0.5、0.25、0.125：

- 几何平均 = `(0.5 × 0.25 × 0.125)^(1/3) = 0.015625^(1/3) = 0.25`
- 它的倒数 = `1 / 0.25 = 4`

为什么困惑度要绕到几何平均？因为 `平均(−ln p) = −ln(几何平均(p))`（对数的性质：加法对应乘法），再取 exp 就变回 `1 / 几何平均(p)`。两条路算出来都是 4。

### 10.2 完整可运行代码：`code/day27_handcalc.py`

```python
# -*- coding: utf-8 -*-
"""
day27_handcalc.py —— 第 27 课的「数学补课」：全部用 4 个候选的小例子手算

本课有四个公式看着唬人，其实都是小学算术 + exp/log：
  一、温度：为什么「logits 除以 T」和「概率开 1/T 次方」是一回事
  二、top-k 与 top-p：两种「砍尾巴」的方法，砍完必须重新归一化
  三、困惑度：三个概率 0.5 / 0.25 / 0.125，为什么 PPL 正好等于 4
  四、熵与困惑度：PPL = exp(熵)，一个分布「有多犹豫」的两种说法

运行：python day27_handcalc.py
"""
import math


def softmax(xs, temp=1.0):
    """标准 softmax：先减最大值防溢出，再 exp，再除以总和"""
    ys = [x / temp for x in xs]
    m = max(ys)
    es = [math.exp(y - m) for y in ys]
    s = sum(es)
    return [e / s for e in es]


def entropy(ps):
    """熵 H = −Σ p·ln p（只算 p>0 的项）"""
    return -sum(p * math.log(p) for p in ps if p > 0)


def line(ch="=", n=74):
    print(ch * n)


# ============================================================
# 一、温度
# ============================================================
line()
print("一、温度：同一个分数表，T 一换，概率全变")
line()
print()
logits = [2.0, 1.0, 0.0, -1.0]
print("  玩具词表 4 个候选，模型打出的原始分数（logits）：%s" % logits)
print()
print("  %-6s %-28s %-8s %-8s" % ("温度T", "换算后的分数 = logits/T", "熵H", "PPL=e^H"))
print("  " + "-" * 66)
for T in (0.1, 0.5, 1.0, 2.0, 10.0):
    ps = softmax(logits, T)
    h = entropy(ps)
    print("  %-6.1f %-28s %-8.4f %-8.4f"
          % (T, str(["%.2f" % (x / T) for x in logits]), h, math.exp(h)))
print()
print("  把 T=1.0 的每一步摊开看（exp 表）：")
exps = [math.exp(x) for x in logits]
for i, (x, e) in enumerate(zip(logits, exps)):
    print("    候选%d：分数 %+.1f → exp(%+.1f) = %.4f" % (i, x, x, e))
print("    exp 总和 = %.4f" % sum(exps))
p1 = softmax(logits, 1.0)
for i, (e, p) in enumerate(zip(exps, p1)):
    print("    候选%d 概率 = %.4f / %.4f = %.4f" % (i, e, sum(exps), p))
print()
print("  验证「logits/T 再 softmax」= 「概率开 1/T 次方再归一化」：")
print("    T=0.5  logits 路线：%s" % ["%.6f" % v for v in softmax(logits, 0.5)])
q = [p ** (1.0 / 0.5) for p in p1]
q = [v / sum(q) for v in q]
print("    T=0.5  概率幂路线：%s" % ["%.6f" % v for v in q])
print("    两条路线最大差距：%.2e（就是同一件事）" % max(abs(a - b) for a, b in zip(softmax(logits, 0.5), q)))
print()
print("  温度不改「谁排第一」：候选0 一直是第一名；温度只改「第一名占多少」：")
print("    T=0.1 第一名 %.4f ｜ T=1.0 第一名 %.4f ｜ T=10.0 第一名 %.4f（接近均分 0.25）"
      % (softmax(logits, 0.1)[0], p1[0], softmax(logits, 10.0)[0]))
print()

# ============================================================
# 二、top-k 与 top-p
# ============================================================
line()
print("二、top-k 与 top-p：砍掉尾巴，再重新归一化")
line()
print()
ps = softmax(logits, 1.0)
print("  用 T=1.0 的概率：%s" % ["%.4f" % v for v in ps])
print("  累加概率：      %s" % ["%.4f" % v for v in [sum(ps[:i + 1]) for i in range(4)]])
print()
# top-k = 2
k = 2
kept = sorted(range(4), key=lambda i: -ps[i])[:k]
q = [ps[i] if i in kept else 0.0 for i in range(4)]
s = sum(q)
q = [v / s for v in q]
print("  top-k = 2：留前 2 名，原来合计 %.4f，除以 %.4f 重新归一化 →" % (s, s))
print("             %s" % ["%.4f" % v for v in q])
print()
# top-p = 0.85 / 0.90
for tp in (0.85, 0.90):
    acc = 0.0
    kept = []
    for i in sorted(range(4), key=lambda i: -ps[i]):
        kept.append(i)
        acc += ps[i]
        if acc >= tp:
            break
    q = [ps[i] if i in kept else 0.0 for i in range(4)]
    s = sum(q)
    q = [v / s for v in q]
    print("  top-p = %.2f：累加到 %.4f ≥ %.2f 就停，留下 %d 个（候选 %s），重归一化 →"
          % (tp, acc, tp, len(kept), kept))
    print("             %s" % ["%.4f" % v for v in q])
print()
print("  区别一句话：top-k 留几个是「死数字」；top-p 留几个看「累加到 p 为止」，")
print("  模型有把握（第一名就占 0.9）时只留 1 个，没把握时自动多留几个。")
print()

# ============================================================
# 三、困惑度
# ============================================================
line()
print("三、困惑度：三个概率 0.5 / 0.25 / 0.125，为什么 PPL 正好是 4")
line()
print()
probs = [0.5, 0.25, 0.125]
print("  模型给正确词的三个概率：%s" % probs)
for i, p in enumerate(probs):
    print("    第 %d 步：−ln(%.4f) = %.6f" % (i + 1, p, -math.log(p)))
ce = -sum(math.log(p) for p in probs) / 3
print("    交叉熵 = 三步之和 ÷ 3 = %.6f" % ce)
print("    困惑度 PPL = exp(%.6f) = %.6f" % (ce, math.exp(ce)))
print()
print("  换一条更好懂的路：PPL = 1 / 几何平均(概率)")
gm = (probs[0] * probs[1] * probs[2]) ** (1.0 / 3.0)
print("    三个概率相乘 = %.6f，开立方根 = %.6f，倒数 = %.6f" % (0.5 * 0.25 * 0.125, gm, 1.0 / gm))
print("  两条路答案都是 4 —— 大白话：模型像在 4 个词里犹豫。")
print()
print("  再看几个参照物：")
print("    每一步概率都是 1.0  → PPL = %.4f（神仙，从不犹豫）" % math.exp(-math.log(1.0)))
print("    每一步概率都是 0.5  → PPL = %.4f（二选一）" % math.exp(-math.log(0.5)))
print("    105 个词均分 1/105  → PPL = %.4f（瞎猜，−ln(1/105) = %.6f）"
      % (math.exp(-math.log(1.0 / 105.0)), -math.log(1.0 / 105.0)))
print()

# ============================================================
# 四、熵与困惑度
# ============================================================
line()
print("四、熵与困惑度：一个分布「有多犹豫」的两种说法")
line()
print()
print("  对同一个分布，PPL = exp(H)（因为 H = −Σ p·ln p，而交叉熵在「预测=真实」时就等于 H）")
print("  %-10s %-40s %-10s %-10s" % ("温度T", "概率分布", "熵H", "exp(H)=PPL"))
print("  " + "-" * 74)
for T in (0.1, 0.5, 1.0, 2.0, 10.0):
    q = softmax(logits, T)
    h = entropy(q)
    print("  %-10.1f %-40s %-10.4f %-10.4f"
          % (T, str(["%.3f" % v for v in q]), h, math.exp(h)))
print()
print("  T→0：熵趋近 0，PPL 趋近 1（只认一个词）；")
print("  T→∞：熵趋近 ln4 = %.4f，PPL 趋近 4（四个词均分）。" % math.log(4))
print("  这就是「温度旋钮」的全部秘密：它在熵和困惑度之间来回拧。")
print()
print("  自检：拿 T=1.0 的分布自己当「真实答案」算交叉熵 −Σp·ln p = %.6f，" % entropy(p1))
print("        再取 exp = %.6f，与上面的 PPL 完全一致（差 %.2e）。"
      % (math.exp(entropy(p1)), abs(math.exp(entropy(p1)) - math.exp(-sum(p * math.log(p) for p in p1)))))
```

### 10.3 真实运行输出

```text
==========================================================================
一、温度：同一个分数表，T 一换，概率全变
==========================================================================

  玩具词表 4 个候选，模型打出的原始分数（logits）：[2.0, 1.0, 0.0, -1.0]

  温度T    换算后的分数 = logits/T            熵H       PPL=e^H 
  ------------------------------------------------------------------
  0.1    ['20.00', '10.00', '0.00', '-10.00'] 0.0005   1.0005  
  0.5    ['4.00', '2.00', '0.00', '-2.00'] 0.4554   1.5768  
  1.0    ['2.00', '1.00', '0.00', '-1.00'] 0.9475   2.5793  
  2.0    ['1.00', '0.50', '0.00', '-0.50'] 1.2451   3.4731  
  10.0   ['0.20', '0.10', '0.00', '-0.10'] 1.3801   3.9752  

  把 T=1.0 的每一步摊开看（exp 表）：
    候选0：分数 +2.0 → exp(+2.0) = 7.3891
    候选1：分数 +1.0 → exp(+1.0) = 2.7183
    候选2：分数 +0.0 → exp(+0.0) = 1.0000
    候选3：分数 -1.0 → exp(-1.0) = 0.3679
    exp 总和 = 11.4752
    候选0 概率 = 7.3891 / 11.4752 = 0.6439
    候选1 概率 = 2.7183 / 11.4752 = 0.2369
    候选2 概率 = 1.0000 / 11.4752 = 0.0871
    候选3 概率 = 0.3679 / 11.4752 = 0.0321

  验证「logits/T 再 softmax」= 「概率开 1/T 次方再归一化」：
    T=0.5  logits 路线：['0.864955', '0.117059', '0.015842', '0.002144']
    T=0.5  概率幂路线：['0.864955', '0.117059', '0.015842', '0.002144']
    两条路线最大差距：1.11e-16（就是同一件事）

  温度不改「谁排第一」：候选0 一直是第一名；温度只改「第一名占多少」：
    T=0.1 第一名 1.0000 ｜ T=1.0 第一名 0.6439 ｜ T=10.0 第一名 0.2887（接近均分 0.25）

==========================================================================
二、top-k 与 top-p：砍掉尾巴，再重新归一化
==========================================================================

  用 T=1.0 的概率：['0.6439', '0.2369', '0.0871', '0.0321']
  累加概率：      ['0.6439', '0.8808', '0.9679', '1.0000']

  top-k = 2：留前 2 名，原来合计 0.8808，除以 0.8808 重新归一化 →
             ['0.7311', '0.2689', '0.0000', '0.0000']

  top-p = 0.85：累加到 0.8808 ≥ 0.85 就停，留下 2 个（候选 [0, 1]），重归一化 →
             ['0.7311', '0.2689', '0.0000', '0.0000']
  top-p = 0.90：累加到 0.9679 ≥ 0.90 就停，留下 3 个（候选 [0, 1, 2]），重归一化 →
             ['0.6652', '0.2447', '0.0900', '0.0000']

  区别一句话：top-k 留几个是「死数字」；top-p 留几个看「累加到 p 为止」，
  模型有把握（第一名就占 0.9）时只留 1 个，没把握时自动多留几个。

==========================================================================
三、困惑度：三个概率 0.5 / 0.25 / 0.125，为什么 PPL 正好是 4
==========================================================================

  模型给正确词的三个概率：[0.5, 0.25, 0.125]
    第 1 步：−ln(0.5000) = 0.693147
    第 2 步：−ln(0.2500) = 1.386294
    第 3 步：−ln(0.1250) = 2.079442
    交叉熵 = 三步之和 ÷ 3 = 1.386294
    困惑度 PPL = exp(1.386294) = 4.000000

  换一条更好懂的路：PPL = 1 / 几何平均(概率)
    三个概率相乘 = 0.015625，开立方根 = 0.250000，倒数 = 4.000000
  两条路答案都是 4 —— 大白话：模型像在 4 个词里犹豫。

  再看几个参照物：
    每一步概率都是 1.0  → PPL = 1.0000（神仙，从不犹豫）
    每一步概率都是 0.5  → PPL = 2.0000（二选一）
    105 个词均分 1/105  → PPL = 105.0000（瞎猜，−ln(1/105) = 4.653960）

==========================================================================
四、熵与困惑度：一个分布「有多犹豫」的两种说法
==========================================================================

  对同一个分布，PPL = exp(H)（因为 H = −Σ p·ln p，而交叉熵在「预测=真实」时就等于 H）
  温度T        概率分布                                     熵H         exp(H)=PPL
  --------------------------------------------------------------------------
  0.1        ['1.000', '0.000', '0.000', '0.000']     0.0005     1.0005    
  0.5        ['0.865', '0.117', '0.016', '0.002']     0.4554     1.5768    
  1.0        ['0.644', '0.237', '0.087', '0.032']     0.9475     2.5793    
  2.0        ['0.455', '0.276', '0.167', '0.102']     1.2451     3.4731    
  10.0       ['0.289', '0.261', '0.236', '0.214']     1.3801     3.9752    

  T→0：熵趋近 0，PPL 趋近 1（只认一个词）；
  T→∞：熵趋近 ln4 = 1.3863，PPL 趋近 4（四个词均分）。
  这就是「温度旋钮」的全部秘密：它在熵和困惑度之间来回拧。

  自检：拿 T=1.0 的分布自己当「真实答案」算交叉熵 −Σp·ln p = 0.947537，
        再取 exp = 2.579349，与上面的 PPL 完全一致（差 0.00e+00）。
```

### 10.4 逐段拆解

**① 温度：exp 表怎么变成概率**

玩具词表 4 个候选，原始分数（logits）`[2.0, 1.0, 0.0, -1.0]`，T=1.0：

| 候选 | 分数 | exp(分数) | 概率 = exp ÷ 总和 |
|---|---|---|---|
| 0 | +2.0 | 7.3891 | 7.3891 / 11.4752 = **0.6439** |
| 1 | +1.0 | 2.7183 | 2.7183 / 11.4752 = **0.2369** |
| 2 | 0.0 | 1.0000 | 1.0000 / 11.4752 = **0.0871** |
| 3 | -1.0 | 0.3679 | 0.3679 / 11.4752 = **0.0321** |
| 合计 | | 11.4752 | 1.0000 |

T 一换，先做除法 `logits / T`，再走同一张 exp 表：

| T | 换算后分数 | 熵 H | exp(H) = PPL |
|---|---|---|---|
| 0.1 | [20, 10, 0, -10] | 0.0005 | 1.0005 |
| 0.5 | [4, 2, 0, -2] | 0.4554 | 1.5768 |
| 1.0 | [2, 1, 0, -1] | 0.9475 | 2.5793 |
| 2.0 | [1, 0.5, 0, -0.5] | 1.2451 | 3.4731 |
| 10.0 | [0.2, 0.1, 0, -0.1] | 1.3801 | 3.9752 |

- T=0.1 时分数差被放大 10 倍，第一名概率 1.0000，熵接近 0；
- T=10.0 时分数差被缩小 10 倍，四个概率接近均分 0.25，熵接近 ln4 = 1.3863；
- **排名一直是候选 0 第一**，只是「第一名的概率」从 1.0000 一路降到 0.2887。

**② 为什么 `logits / T` 和 `概率开 1/T 次方` 是一回事（一行推导）**

设 `p_i = exp(s_i) / Σ_j exp(s_j)`。那么：

`p_i^(1/T) / Σ_j p_j^(1/T) = [exp(s_i)/Z]^(1/T) / Σ_j [exp(s_j)/Z]^(1/T) = exp(s_i/T) / Σ_j exp(s_j/T)`

分母里的 `Z^(1/T)` 约掉了，剩下的正好是 `softmax(s / T)`。程序实测两条路线最大差距 **1.11e-16**（就是浮点数舍入误差）。

**③ top-k 与 top-p 的手算**

T=1.0 的概率 `[0.6439, 0.2369, 0.0871, 0.0321]`，累计 `[0.6439, 0.8808, 0.9679, 1.0000]`：

| 操作 | 留下谁 | 原来合计 | 重新归一化后 |
|---|---|---|---|
| top-k = 2 | 候选 0、1 | 0.8808 | [0.7311, 0.2689, 0, 0] |
| top-p = 0.85 | 候选 0、1（0.8808 ≥ 0.85 停） | 0.8808 | [0.7311, 0.2689, 0, 0] |
| top-p = 0.90 | 候选 0、1、2（0.9679 ≥ 0.90 停） | 0.9679 | [0.6652, 0.2447, 0.0900, 0] |

注意 `0.6439 / 0.8808 = 0.7311`、`0.2369 / 0.8808 = 0.2689`，加起来正好 1。**砍完不归一化，概率和就不是 1**，抽签会出问题。

**④ 困惑度手算：三个概率 0.5 / 0.25 / 0.125**

| 步 | 概率 p | −ln p |
|---|---|---|
| 1 | 0.5000 | 0.693147 |
| 2 | 0.2500 | 1.386294 |
| 3 | 0.1250 | 2.079442 |
| 合计 | | 4.158883 |

- 平均交叉熵 = 4.158883 ÷ 3 = **1.386294**
- PPL = exp(1.386294) = **4.000000**
- 用几何平均核对：`(0.5 × 0.25 × 0.125)^(1/3) = 0.25`，倒数 = **4.0**

**⑤ 熵与困惑度的关系**

对同一个分布，`H = −Σ p·ln p`，而「拿分布自己当真实答案」时的交叉熵就是 H。所以 **PPL = exp(H)**：

| T | 概率分布（四舍五入） | 熵 H | exp(H) = PPL |
|---|---|---|---|
| 0.1 | [1.000, 0.000, 0.000, 0.000] | 0.0005 | 1.0005 |
| 0.5 | [0.865, 0.117, 0.016, 0.002] | 0.4554 | 1.5768 |
| 1.0 | [0.644, 0.237, 0.087, 0.032] | 0.9475 | 2.5793 |
| 2.0 | [0.455, 0.276, 0.167, 0.102] | 1.2451 | 3.4731 |
| 10.0 | [0.289, 0.261, 0.236, 0.214] | 1.3801 | 3.9752 |

**白话总结**：温度旋钮在「熵」和「困惑度」之间来回拧；T→0 熵趋近 0、PPL 趋近 1（只认一个词）；T→∞ 熵趋近 ln4、PPL 趋近 4（四个词均分）。

### 10.5 英语小词表（本课全部术语）

| 英文 | 读音提示 | 中文直译 | 一句话说明它解决什么问题 |
|---|---|---|---|
| autoregressive | 奥托-瑞格瑞西夫 | 自回归 | 把刚生成的词接回输入，一步一步往前写 |
| greedy decoding | 格瑞迪 迪扣丁 | 贪心解码 | 每步只挑概率最大的词，确定但易复读 |
| temperature | 坦普瑞彻 | 温度 | 拧概率分布的尖/平，不改排名只改集中度 |
| top-k | 拓普-kei | 前 k 采样 | 只留概率最高的 k 个词再抽签 |
| top-p / nucleus | 拓普-pi / 纽克柳斯 | 核采样 | 留到累计概率 p 为止，候选数自动伸缩 |
| perplexity | 婆普莱克西提 | 困惑度 | 模型有多犹豫；PPL = exp(平均交叉熵) |
| logits | 劳吉茨 | 未归一化分数 | softmax 之前的原始得分 |
| entropy | 恩特若皮 | 熵 | 分布有多分散；PPL = exp(熵) |
| checkpoint | 切克破因特 | 存档 | 把训练好的参数存文件，推理时读回 |
| repetition penalty | 瑞皮提神 佩纳提 | 重复惩罚 | 把已出现词的概率压低，治复读 |
| beam search | 比姆 瑟奇 | 束搜索 | 同时保留多条候选路径（本课未实现，知道名字即可） |
| exposure bias | 伊克斯破热 拜厄斯 | 暴露偏差 | 训练时看真前缀、生成时看自己写的前缀，误差会累积 |
| OOV | 欧-欧-维 | 词表外 | out of vocabulary，不在 103 词表里的词会被静默丢掉 |

### 10.6 小自测

**题 1**：`logits = [2, 1, 0, -1]`，T=2.0 时第一名概率是多少？怎么算？
**答**：先除以 2 得 `[1, 0.5, 0, -0.5]`；exp 得 `[2.7183, 1.6487, 1, 0.6065]`，和 5.9735；第一名概率 2.7183 / 5.9735 = 0.4551。

**题 2**：概率 `[0.5, 0.25, 0.125]` 的困惑度为什么正好是 4？用两种算法各说一遍。
**答**：① 交叉熵 = (0.6931+1.3863+2.0794)/3 = 1.3863，exp(1.3863) = 4；② 几何平均 = (0.5×0.25×0.125)^(1/3) = 0.25，倒数 = 4。

**题 3**：top-p = 0.85 和 top-p = 0.90 在 `[0.6439, 0.2369, 0.0871, 0.0321]` 上分别留几个？为什么不同？
**答**：p=0.85 留 2 个（累计 0.8808 已达标）；p=0.90 留 3 个（前 2 个累计 0.8808 不够 0.90，必须加第 3 个到 0.9679）。

---

## 十一、第六步：困惑度 —— 不靠人工标注的打分尺

### 11.1 为什么需要新尺子

前 26 课我们一直用「准确率」：判对几条 ÷ 总条数。分类任务有标准答案（好评/差评），所以能这么量。
生成任务没有唯一标准答案：「退款 什么时候 到账」和「退款 没动静」都是人话，你不能说哪条「错了」。
于是需要一个**不需要人工标注**的尺子：看模型给正确词打了多高的概率。

**困惑度（perplexity，PPL）= exp(平均交叉熵) = 1 / 几何平均(正确词概率)**

它的白话：**模型每猜一个词，像在多少个词里犹豫。**
PPL = 1 是神仙（每次 100% 确定且全对）；PPL = 105 是瞎猜（105 个出口均分）。

### 11.2 完整可运行代码：`code/day27_ppl.py`

注意：第 4 节要在 65 条语料上重新训一遍（约 33 秒），其余直接用存档。

```python
# -*- coding: utf-8 -*-
"""
day27_ppl.py —— 不靠人工标注的打分尺：困惑度 perplexity

前 26 课我们一直用「准确率」（判对几条）当尺子。
但生成任务没有「标准答案」—— 一句话可以有 100 种写法，怎么打分？
困惑度（perplexity，简称 PPL）就是干这个的：
    它问模型「给正确的下一个词打了多高的概率」，概率越高，PPL 越低。

本文件五节：
  一、核对公式：PPL = exp(平均交叉熵)
  二、四个模型横向对比 + 一个诚实的发现（平滑系数会骗人）
  三、逐句困惑度：模型对哪条留言最「犹豫」
  四、训练集 vs 留出集：留出集反而更低？不是好事
  五、PPL 不是准确率：它到底在说什么

注意：第四节要在 65 条语料上重新训一遍（约 33 秒），其余直接用存档。

运行：python day27_ppl.py
"""
import math
import os
import random
import time
from collections import Counter, defaultdict

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=76):
    print(ch * n)


def sentence_ppl(toks, P, pool="last"):
    """一条留言的困惑度：把它拆成若干道填空题，各步 −ln p 取平均再 exp"""
    logps = []
    for t in range(len(toks)):
        p, _, _ = L.forward_lm(toks[:t], space, P, None, pool=pool)
        logps.append(math.log(max(p[idx[toks[t]]], 1e-12)))
    p, _, _ = L.forward_lm(toks, space, P, None, pool=pool)
    logps.append(math.log(max(p[idx[D.EOS]], 1e-12)))
    ce = -sum(logps) / len(logps)
    return math.exp(ce), ce, len(logps)


# ============================================================
line()
print("一、核对公式：PPL = exp(平均交叉熵)")
line()
print()
ppl_all, ce_all = L.ppl_lm(sents, space, P)
print("  全语料 366 道题：平均交叉熵 = %.6f" % ce_all)
print("  exp(%.6f) = %.6f  ← 和 ppl_lm 算出来的 %.6f 一致" % (ce_all, math.exp(ce_all), ppl_all))
print()
print("  手算一条试试（编号 018「送货 时间 晚上 白天 没人」）：")
one = [t for _, t in sents if _ == "018"][0]
logps = []
for t in range(len(one)):
    p, _, _ = L.forward_lm(one[:t], space, P)
    lp = math.log(p[idx[one[t]]])
    logps.append(lp)
    print("    前缀「%-14s」猜「%-4s」 概率 %.4f  −ln p = %.4f"
          % (" ".join(one[:t]) if t else "（空）", one[t], p[idx[one[t]]], -lp))
p, _, _ = L.forward_lm(one, space, P)
lp = math.log(p[idx[D.EOS]])
logps.append(lp)
print("    前缀「%-14s」猜「<EOS>」 概率 %.4f  −ln p = %.4f" % (" ".join(one), p[idx[D.EOS]], -lp))
ce_one = -sum(logps) / len(logps)
print("    平均交叉熵 = %.4f ÷ %d = %.4f → PPL = exp(%.4f) = %.4f"
      % (-sum(logps), len(logps), ce_one, ce_one, math.exp(ce_one)))
print()

# ============================================================
line()
print("二、横向对比：四个模型，同一批 366 道题")
line()
print()
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp1, _ = D.bigram_ppl()
print("  %-30s %-12s %s" % ("模型", "困惑度 PPL", "说明"))
print("  " + "-" * 68)
print("  %-30s %-12.4f %s" % ("瞎猜（105 个出口均分）", u, "零知识"))
print("  %-30s %-12.4f %s" % ("一元（只看词频，alpha=1）", up, "只背词频"))
print("  %-30s %-12.4f %s" % ("二元（只看前一个词，alpha=1）", bp1, "只背两词搭配"))
print("  %-30s %-12.4f %s" % ("Transformer 语言模型（本课）", ppl_all, "4937 参数全参数训练"))
print()
print("  如果只看这张表，会以为 Transformer 比二元强了 %.1f%%。" % (100 * (1 - ppl_all / bp1)))
print("  但慢着 —— 二元模型被 alpha=1 的平滑罚惨了，这不公平。把平滑系数调一调：")
print()
print("  %-10s %-16s %-16s" % ("平滑 alpha", "一元 PPL", "二元 PPL"))
print("  " + "-" * 46)
for a in (0.01, 0.1, 0.5, 1.0, 5.0):
    uu, _ = D.unigram_ppl(sents, a)
    bb, _ = D.bigram_ppl(sents, a)
    print("  %-10.2f %-16.4f %-16.4f" % (a, uu, bb))
print()
bp_best, _ = D.bigram_ppl(sents, 0.01)
print("  二元调到 alpha=0.01 后是 %.4f，和 Transformer 的 %.4f 只差 %.1f%%。"
      % (bp_best, ppl_all, 100 * (1 - ppl_all / bp_best)))
print("  教训：比较两个模型之前，先把对手调到最好 —— 否则赢的是「你没调参的对手」。")
print()

# ============================================================
line()
print("三、逐句困惑度：模型对哪条留言最「犹豫」")
line()
print()
res = []
for num, toks in sents:
    pp, ce, n = sentence_ppl(toks, P)
    res.append((pp, ce, num, toks))
res.sort()
print("  最容易的 5 条（PPL 最低）：")
for pp, ce, num, toks in res[:5]:
    print("    %s  PPL %6.2f  「%s」" % (num, pp, " ".join(toks)))
print()
print("  最难的 5 条（PPL 最高）：")
for pp, ce, num, toks in res[-5:]:
    print("    %s  PPL %6.2f  「%s」" % (num, pp, " ".join(toks)))
print()
print("  看出来了吗？最难的 5 条里有 3 条只有 1 个词（提早 / 提前 / 到货）。")
print("  因为 PPL 是「每一步 −ln p 的平均」，短句只有 2 步（词 + <EOS>），")
print("  只要开头第一词没猜准，−ln p 很大，平均下来直接爆炸。")
print("  而长句有 5~6 步，一步没猜中会被其它几步摊薄。")
print("  → 所以「总 PPL」比「单句 PPL」稳得多，汇报时要说清口径。")
print()

# ============================================================
line()
print("四、训练集 vs 留出集：留出集反而更低？")
line()
print()
idxs = list(range(len(sents)))
random.Random(27).shuffle(idxs)
tr = [sents[i] for i in idxs[:65]]
te = [sents[i] for i in idxs[65:]]
print("  把 81 条随机打乱（种子 27），65 条训练 / 16 条留出当「没见过的题」。")
print("  留出集 16 条：%s" % " ｜ ".join(" ".join(t) for _, t in te[:6]))
print("  ...（共 16 条，共 %d 个预测目标）" % sum(len(t) + 1 for _, t in te))
print()
t0 = time.time()
P2, h2 = L.train_lm(D.samples(tr), space, epochs=30, lr=0.05)
tr_ppl, _ = L.ppl_lm(tr, space, P2)
te_ppl, _ = L.ppl_lm(te, space, P2)
print("  Transformer（65 条训练，30 轮，耗时 %.1f 秒）：" % (time.time() - t0))
print("    训练集 65 条 PPL = %.4f" % tr_ppl)
print("    留出集 16 条 PPL = %.4f  ← 比训练集还低！" % te_ppl)
print()
print("  再看一个「正常」的对照 —— 二元模型（alpha=0.01，在 65 条上数数）：")
pair = defaultdict(Counter)
prev_cnt = Counter()
V = len(words)
for _, toks in tr:
    prev = idx[D.BOS]
    for w in toks:
        cur = idx[w]
        pair[prev][cur] += 1
        prev_cnt[prev] += 1
        prev = cur
    pair[prev][idx[D.EOS]] += 1
    prev_cnt[prev] += 1


def bi_prob(prev, cur):
    return (pair[prev][cur] + 0.01) / (prev_cnt[prev] + 0.01 * V)


def eval_bi(rows):
    lps = []
    for _, toks in rows:
        prev = idx[D.BOS]
        for w in list(toks) + [D.EOS]:
            cur = idx[w]
            lps.append(math.log(bi_prob(prev, cur)))
            prev = cur
    return D.ppl_from_logprobs(lps)[0]


print("    二元 训练集 PPL = %.4f" % eval_bi(tr))
print("    二元 留出集 PPL = %.4f  ← 这才是「没背过就露馅」" % eval_bi(te))
print()
# 留出集和训练集的「两词搭配」重合度
tr_pairs = set()
for _, toks in tr:
    prev = D.BOS
    for w in toks:
        tr_pairs.add((prev, w))
        prev = w
    tr_pairs.add((prev, D.EOS))
tot = seen = 0
for _, toks in te:
    prev = D.BOS
    for w in list(toks) + [D.EOS]:
        tot += 1
        seen += (prev, w) in tr_pairs
        prev = w
print("  为什么 Transformer 的留出集反而更低？查一下这 16 条：")
print("    ① 68 个「两词搭配」里有 %d 个（%.1f%%）在训练集出现过；" % (seen, 100.0 * seen / tot))
print("    ② 语料是模板换词写的：「番茄 有点 很甜」和「西红柿 有点 很甜」只差一个同义词；")
print("       留出集里的「马铃薯 很面 炖肉」≈ 训练集「土豆 很面 炖肉」，")
print("       「价格 实惠 值得 推荐」≈ 训练集「价格 便宜 值得 推荐」，词向量把同义词接住了。")
print("    ③ 留出集恰好抽到好几条简单句（比如「自提点 几点 开门 早上 没人」PPL 只有 2.25），")
print("       而且留出集只有 16 条 / 68 个预测目标，抽到哪几条对平均分影响很大。")
print()
print("  这不是「模型泛化好」，而是「测试集太像训练集 + 样本太少」。")
print("  二元模型在留出集上从 %.2f 掉到 %.2f，才是「没见过就露馅」的真实样子；" % (eval_bi(tr), eval_bi(te)))
print("  Transformer 靠词向量和注意力，对「土豆/马铃薯」这种同义换词更扛得住，")
print("  但 81 条模板语料根本撑不起一场公平的泛化考试 —— 这和第 26 课的结论一致：数据太少。")
print()

# ============================================================
line()
print("五、PPL 不是准确率：它到底在说什么")
line()
print()
rows = D.samples()
ok1 = ok5 = 0
for pref, tgt in rows:
    p, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -p[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]
print("  同一批 366 道题，换两把尺子量：")
print("    下一词 Top-1 命中率：%d / %d = %.1f%%" % (ok1, len(rows), 100.0 * ok1 / len(rows)))
print("    下一词 Top-5 命中率：%d / %d = %.1f%%" % (ok5, len(rows), 100.0 * ok5 / len(rows)))
print("    困惑度 PPL：%.4f" % ppl_all)
print()
print("  三个数说的不是一回事：")
print("    Top-1 命中率 = 「第一名猜对了几次」")
print("    PPL          = 「正确答案被分到多高的概率」——不要求排第一，排第几都行")
print("  所以 PPL 3.89 不是「准确率 3.89%」，也不是「96.11% 正确」，")
print("  它的白话翻译是：模型每猜一个词，像在约 3.9 个词里犹豫。")
print()
print("  另外别忘了：贪心从空开头生成的 81 次里，只有 %d 次整句和语料完全一样。"
      % sum(L.generate([], space, P, max_new=12, strategy="greedy") == toks for _, toks in sents))
print("  下一词猜得准（Top-1 58.5%），不代表整句写得好 —— 每一步错一点，")
print("  整句就会拐到另一条路上。这就是生成任务比分类任务难的地方。")
```

### 11.3 真实运行输出

```text
============================================================================
一、核对公式：PPL = exp(平均交叉熵)
============================================================================

  全语料 366 道题：平均交叉熵 = 1.358369
  exp(1.358369) = 3.889843  ← 和 ppl_lm 算出来的 3.889843 一致

  手算一条试试（编号 018「送货 时间 晚上 白天 没人」）：
    前缀「（空）           」猜「送货  」 概率 0.0309  −ln p = 3.4760
    前缀「送货            」猜「时间  」 概率 0.5209  −ln p = 0.6522
    前缀「送货 时间         」猜「晚上  」 概率 0.8853  −ln p = 0.1219
    前缀「送货 时间 晚上      」猜「白天  」 概率 0.8865  −ln p = 0.1205
    前缀「送货 时间 晚上 白天   」猜「没人  」 概率 0.8955  −ln p = 0.1103
    前缀「送货 时间 晚上 白天 没人」猜「<EOS>」 概率 0.9980  −ln p = 0.0020
    平均交叉熵 = 4.4829 ÷ 6 = 0.7472 → PPL = exp(0.7472) = 2.1110

============================================================================
二、横向对比：四个模型，同一批 366 道题
============================================================================

  模型                             困惑度 PPL      说明
  --------------------------------------------------------------------
  瞎猜（105 个出口均分）                  105.0000     零知识
  一元（只看词频，alpha=1）               58.2874      只背词频
  二元（只看前一个词，alpha=1）             42.5831      只背两词搭配
  Transformer 语言模型（本课）           3.8898       4937 参数全参数训练

  如果只看这张表，会以为 Transformer 比二元强了 90.9%。
  但慢着 —— 二元模型被 alpha=1 的平滑罚惨了，这不公平。把平滑系数调一调：

  平滑 alpha   一元 PPL           二元 PPL          
  ----------------------------------------------
  0.01       57.4186          4.5062          
  0.10       57.4439          11.0292         
  0.50       57.7214          28.9527         
  1.00       58.2874          42.5831         
  5.00       63.8666          78.4066         

  二元调到 alpha=0.01 后是 4.5062，和 Transformer 的 3.8898 只差 13.7%。
  教训：比较两个模型之前，先把对手调到最好 —— 否则赢的是「你没调参的对手」。

============================================================================
三、逐句困惑度：模型对哪条留言最「犹豫」
============================================================================

  最容易的 5 条（PPL 最低）：
    018  PPL   2.11  「送货 时间 晚上 白天 没人」
    004  PPL   2.12  「西红柿 新鲜 价格 便宜 下次 还买」
    019  PPL   2.13  「配送 时间 晚上 白天 没人」
    048  PPL   2.25  「自提点 几点 开门 早上 没人」
    049  PPL   2.39  「自提点 货堆 很乱 找了 半天」

  最难的 5 条（PPL 最高）：
    013  PPL  16.04  「五斤 土豆 个头 均匀」
    070  PPL  16.21  「提早」
    012  PPL  20.22  「土豆 马铃薯 东西 价格」
    067  PPL  28.25  「提前」
    081  PPL  29.14  「到货」

  看出来了吗？最难的 5 条里有 3 条只有 1 个词（提早 / 提前 / 到货）。
  因为 PPL 是「每一步 −ln p 的平均」，短句只有 2 步（词 + <EOS>），
  只要开头第一词没猜准，−ln p 很大，平均下来直接爆炸。
  而长句有 5~6 步，一步没猜中会被其它几步摊薄。
  → 所以「总 PPL」比「单句 PPL」稳得多，汇报时要说清口径。

============================================================================
四、训练集 vs 留出集：留出集反而更低？
============================================================================

  把 81 条随机打乱（种子 27），65 条训练 / 16 条留出当「没见过的题」。
  留出集 16 条：苹果 挤坏 包装 太薄 ｜ 价格 实惠 值得 推荐 ｜ 实惠 实惠 分量 ｜ 烂果 退钱 ｜ 取货点 货堆 很乱 找了 半天 ｜ 自提点 几点 开门 早上 没人
  ...（共 16 条，共 68 个预测目标）

  Transformer（65 条训练，30 轮，耗时 32.6 秒）：
    训练集 65 条 PPL = 3.9247
    留出集 16 条 PPL = 3.7409  ← 比训练集还低！

  再看一个「正常」的对照 —— 二元模型（alpha=0.01，在 65 条上数数）：
    二元 训练集 PPL = 4.3892
    二元 留出集 PPL = 22.9946  ← 这才是「没背过就露馅」

  为什么 Transformer 的留出集反而更低？查一下这 16 条：
    ① 68 个「两词搭配」里有 45 个（66.2%）在训练集出现过；
    ② 语料是模板换词写的：「番茄 有点 很甜」和「西红柿 有点 很甜」只差一个同义词；
       留出集里的「马铃薯 很面 炖肉」≈ 训练集「土豆 很面 炖肉」，
       「价格 实惠 值得 推荐」≈ 训练集「价格 便宜 值得 推荐」，词向量把同义词接住了。
    ③ 留出集恰好抽到好几条简单句（比如「自提点 几点 开门 早上 没人」PPL 只有 2.25），
       而且留出集只有 16 条 / 68 个预测目标，抽到哪几条对平均分影响很大。

  这不是「模型泛化好」，而是「测试集太像训练集 + 样本太少」。
  二元模型在留出集上从 4.39 掉到 22.99，才是「没见过就露馅」的真实样子；
  Transformer 靠词向量和注意力，对「土豆/马铃薯」这种同义换词更扛得住，
  但 81 条模板语料根本撑不起一场公平的泛化考试 —— 这和第 26 课的结论一致：数据太少。

============================================================================
五、PPL 不是准确率：它到底在说什么
============================================================================

  同一批 366 道题，换两把尺子量：
    下一词 Top-1 命中率：214 / 366 = 58.5%
    下一词 Top-5 命中率：299 / 366 = 81.7%
    困惑度 PPL：3.8898

  三个数说的不是一回事：
    Top-1 命中率 = 「第一名猜对了几次」
    PPL          = 「正确答案被分到多高的概率」——不要求排第一，排第几都行
  所以 PPL 3.89 不是「准确率 3.89%」，也不是「96.11% 正确」，
  它的白话翻译是：模型每猜一个词，像在约 3.9 个词里犹豫。

  另外别忘了：贪心从空开头生成的 81 次里，只有 1 次整句和语料完全一样。
  下一词猜得准（Top-1 58.5%），不代表整句写得好 —— 每一步错一点，
  整句就会拐到另一条路上。这就是生成任务比分类任务难的地方。
```

### 11.4 代码拆解：五个结论，一个比一个反直觉

**结论 1：公式核对通过**

- 366 道题平均交叉熵 1.358369，`exp(1.358369) = 3.889843`，和 `ppl_lm` 的输出完全一致；
- 手算编号 018「送货 时间 晚上 白天 没人」：6 步的 `−ln p` 分别是 3.4760、0.6522、0.1219、0.1205、0.1103、0.0020，平均 0.7472，`exp(0.7472) = 2.1110`；
- 注意第一步「空 → 送货」概率只有 0.0309（惊讶度 3.48），但因为后面 5 步都很有把握，平均下来 PPL 只有 2.11。

**结论 2：公平对比 —— 二元模型没你想的那么差**

| 模型 | PPL | 说明 |
|---|---|---|
| 瞎猜 | 105.0000 | 零知识 |
| 一元（alpha=1） | 58.2874 | 只背词频 |
| 二元（alpha=1） | 42.5831 | 被平滑罚惨了 |
| 二元（alpha=0.01） | **4.5062** | 调好平滑的公平对手 |
| Transformer 语言模型 | **3.8898** | 4937 参数全参数训练 |

平滑系数 `alpha` 的影响（同一批 366 道题）：

| alpha | 一元 PPL | 二元 PPL |
|---|---|---|
| 0.01 | 57.4186 | **4.5062** |
| 0.10 | 57.4439 | 11.0292 |
| 0.50 | 57.7214 | 28.9527 |
| 1.00 | 58.2874 | 42.5831 |
| 5.00 | 63.8666 | 78.4066 |

为什么 alpha 影响这么大？二元模型要预测 105 个出口里具体某一个。alpha=1 相当于给每个「没见过」的搭配都加 1 个假计数，分母变成 `前一个词次数 + 105`，把大量概率质量分给了 100 多个几乎不可能的词；alpha=0.01 时假计数只有 0.01，分母 `次数 + 1.05`，概率集中得多。

> 记住：**比对手之前，先把对手调到最好。** 只看 alpha=1 的表，你会以为 Transformer 赢了 90.9%；把 alpha 调到 0.01，Transformer 只赢 **13.7%**。这不是说 Transformer 不行，而是说「赢一个没调参的对手」没有意义。

**结论 3：逐句困惑度 —— 短句最容易爆炸**

| 排名 | 编号 | PPL | 留言 |
|---|---|---|---|
| 最容易 1 | 018 | 2.11 | 送货 时间 晚上 白天 没人 |
| 最容易 2 | 004 | 2.12 | 西红柿 新鲜 价格 便宜 下次 还买 |
| 最容易 3 | 019 | 2.13 | 配送 时间 晚上 白天 没人 |
| 最容易 4 | 048 | 2.25 | 自提点 几点 开门 早上 没人 |
| 最容易 5 | 049 | 2.39 | 自提点 货堆 很乱 找了 半天 |
| 最难 1 | 013 | 16.04 | 五斤 土豆 个头 均匀 |
| 最难 2 | 070 | 16.21 | 提早 |
| 最难 3 | 012 | 20.22 | 土豆 马铃薯 东西 价格 |
| 最难 4 | 067 | 28.25 | 提前 |
| 最难 5 | 081 | 29.14 | 到货 |

最难 5 条里有 3 条只有 1 个词（提早 / 提前 / 到货）。原因：PPL 是**每一步 `−ln p` 的平均**，1 个词的句子只有 2 步（猜这个词 + 猜 `<EOS>`），只要开头没猜准，`−ln p` 很大，平均下来直接爆炸；长句有 5~6 步，一步没猜中会被其它几步摊薄。

所以：**汇报 PPL 时要说清是「总 PPL」还是「单句平均」，单句 PPL 波动很大，不能拿一条说事。**

**结论 4：留出集反而更低？不是好事**

把 81 条按种子 27 打乱，65 条训练 / 16 条留出（68 个预测目标）：

| 模型 | 训练集 65 条 PPL | 留出集 16 条 PPL |
|---|---|---|
| 二元（alpha=0.01，在 65 条上数数） | 4.3892 | **22.9946** |
| Transformer（在 65 条上训 30 轮） | 3.9247 | **3.7409** |

留出集 PPL 3.7409 比训练集 3.9247 还低！第一反应是「模型泛化真好」，但查一下就露馅：

1. 68 个「两词搭配」里有 **45 个（66.2%）** 在训练集出现过；
2. 语料是模板换词：「马铃薯 很面 炖肉」≈ 训练集「土豆 很面 炖肉」；「价格 实惠 值得 推荐」≈「价格 便宜 值得 推荐」；词向量把同义词接住了；
3. 留出集恰好抽到好几条简单句（比如「自提点 几点 开门 早上 没人」PPL 只有 2.25），而且只有 16 条 / 68 个目标，抽到哪几条对平均分影响很大。

对比之下，二元模型在留出集上从 4.39 掉到 22.99，这才是「没见过就露馅」的正常样子：它只认死搭配，遇到「马铃薯 很面」这种没见过的组合就抓瞎；Transformer 靠词向量和注意力，对同义换词更扛得住，但 81 条模板语料根本撑不起一场公平的泛化考试。

**结论 5：PPL 不是准确率**

同一批 366 道题：

| 指标 | 数值 | 含义 |
|---|---|---|
| 下一词 Top-1 命中率 | 214 / 366 = 58.5% | 第一名猜对了几次 |
| 下一词 Top-5 命中率 | 299 / 366 = 81.7% | 正确答案在前 5 名里的比例 |
| 困惑度 PPL | 3.8898 | 正确答案被分到多高的概率（排第几都行） |
| 贪心整句复现 | 1 / 81 | 从空开头贪心生成，整句和语料完全一样的只有 1 条 |

- PPL 3.89 不是「准确率 3.89%」，也不是「96.11% 正确」；它的白话是「像在约 3.9 个词里犹豫」；
- 下一词 Top-1 58.5% 看着还行，但整句生成 81 次只有 1 次完全复现 —— 因为每一步错一点，整句就会拐到另一条路上。**生成比分类难，就难在误差会累积**（这就是英语词表里的 exposure bias）。

### 11.5 小自测

**题 1**：为什么说「把 alpha=1 的二元模型当对手」不公平？公平的对手是多少？
**答**：alpha=1 对 105 个出口罚得太重，把大量概率分给了没见过的组合，PPL 被抬到 42.58；把 alpha 调到 0.01，二元 PPL 是 4.5062，Transformer 3.8898 只低 13.7%。

**题 2**：为什么单句 PPL 里「提早」这种一个词的句子会高达 28.25？
**答**：它只有 2 步预测（词 + `<EOS>`），第一步「空 → 提早」概率很低，`−ln p` 很大，两步平均后仍然很大；长句有多步可以摊薄。

**题 3**：留出集 PPL 比训练集低，能不能说「模型泛化能力强」？
**答**：不能。这份语料是模板换词，留出集 66.2% 的两词搭配在训练集出现过，而且 16 条样本太少、恰好抽到简单句；二元模型在留出集上从 4.39 掉到 22.99，才是正常的「没见过」表现。

---

## 十二、第七步：五个旋钮逐个拧 —— 看哪个真有用

### 12.1 五个旋钮分别是什么

| 旋钮 | 选项 | 属于哪一层 | 一句话 |
|---|---|---|---|
| 收口方式 | 末位收口（默认） / 平均收口 | 模型结构 | 用最后一个词还是全部词代表「当前状态」 |
| block 训练 | 4937 全训（默认） / 冻结 block 只训词表头 | 训练策略 | 底座要不要跟着学 |
| 温度 T | 0.3 / 0.7 / 1.0 / 1.3 / 1.6 | 采样 | 分布拧尖还是拧平 |
| top-k | 1 / 3 / 5 / 10 / 20 / 50 | 采样 | 固定留几个候选 |
| top-p | 0.5 / 0.7 / 0.8 / 0.9 / 0.95 / 0.99 | 采样 | 留到累计概率多少 |

衡量生成多样性的两个便宜指标（每个配置生成 12 条，种子 1..12）：

- **去重句子数**：12 条里有几条不重复；
- **distinct-1**：生成的词里，不同词的个数 ÷ 总词数（越高越不重复）。

### 12.2 完整可运行代码：`code/day27_tune.py`

注意：前两节各要重新训 30 轮（各约 33 秒）；后三节直接用存档，很快。

```python
# -*- coding: utf-8 -*-
"""
day27_tune.py —— 五个旋钮逐个拧一遍：看哪个真有用

本课新加了三个可以调的东西 + 两个第 26 课留下的选择：
  ① 收口方式：末位收口（本课默认） vs 平均收口（第 25/26 课的做法）
  ② 训不训 block：4937 个全训 vs 冻结 block 只训词表头 1785 个
  ③ 温度 T：0.3 / 0.7 / 1.0 / 1.3 / 1.6
  ④ top-k：1 / 3 / 5 / 10 / 20 / 50
  ⑤ top-p：0.5 / 0.7 / 0.8 / 0.9 / 0.95 / 0.99

衡量「生成多样性」用两个便宜指标（各生成 12 条，种子 1..12）：
  去重句子数：12 条里有几条不重复
  distinct-1：生成的词里，不同词的个数 ÷ 总词数（越高越不重复）

注意：①② 各要重新训 30 轮（各约 33 秒）；③④⑤ 直接用存档，很快。

运行：python day27_tune.py
"""
import math
import os
import time

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)
rows = D.samples()


def line(ch="=", n=78):
    print(ch * n)


def entropy(ps):
    h = -sum(p * math.log(p) for p in ps if p > 0)
    return 0.0 if abs(h) < 1e-12 else h


def batch_metrics(strategy="temp", temp=1.0, k=None, top_p=None, n=12, pref=()):
    """用种子 1..n 各生成一条，统计多样性"""
    outs = []
    for s in range(1, n + 1):
        out = L.generate(list(pref), space, P, max_new=12, strategy=strategy,
                         temp=temp, k=k, top_p=top_p, seed=s)
        outs.append(out)
    flat = [w for o in outs for w in o]
    uniq_sent = len({" ".join(o) for o in outs})
    d1 = len(set(flat)) / len(flat) if flat else 0.0
    return dict(uniq=uniq_sent, avg_len=len(flat) / n, d1=d1,
                avg_words=len(flat) / n, outs=outs)


def filtered_stats(probs, temp=1.0, k=None, top_p=None):
    """给定第一步的概率分布，返回 (留下的候选个数, 过滤后的熵, 第一名概率)"""
    q = [max(v, 1e-300) ** (1.0 / temp) for v in probs]
    s = sum(q)
    q = [v / s for v in q]
    if k is not None and k < len(q):
        o = sorted(range(len(q)), key=lambda c: -q[c])[:max(1, k)]
        ks = set(o)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]
    if top_p is not None and top_p < 1.0:
        o = sorted(range(len(q)), key=lambda c: -q[c])
        keep, acc = [], 0.0
        for c in o:
            keep.append(c)
            acc += q[c]
            if acc >= top_p:
                break
        ks = set(keep)
        q = [v if c in ks else 0.0 for c, v in enumerate(q)]
        s = sum(q)
        q = [v / s for v in q]
    kept = sum(1 for v in q if v > 0)
    return kept, entropy(q), max(q)


p_empty, _, _ = L.forward_lm([], space, P)

# ============================================================
line()
print("一、收口方式：末位收口（默认） vs 平均收口")
line()
print()
print("  末位收口：只拿前缀最后一个词的输出当「当前状态」（本课默认，PPL %.4f）" % L.ppl_lm(sents, space, P)[0])
print("  平均收口：把所有词的输出平均（第 25/26 课的做法）。重新训 30 轮看看：")
print()
t0 = time.time()
P_mean, h_mean = L.train_lm(rows, space, epochs=30, lr=0.05, pool="mean")
ppl_mean, _ = L.ppl_lm(sents, space, P_mean, pool="mean")
print("  平均收口训练完成（耗时 %.1f 秒）：损失 %.4f，训练集 PPL %.4f"
      % (time.time() - t0, h_mean[-1], ppl_mean))
print("  对比：末位收口 PPL 3.8898 → 平均收口 PPL %.4f，差了 %.1f%%"
      % (ppl_mean, 100.0 * (ppl_mean / 3.8898 - 1)))
print()
print("  贪心生成对比（前缀空）：")
print("    末位收口：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("    平均收口：%s" % "".join(L.generate([], space, P_mean, max_new=12, strategy="greedy")))
print()
print("  为什么末位更好？第 25 课讲过：平均会把位置信息抵消掉。")
print("  生成时「最后一个词是什么」恰恰最重要 —— 平均把它摊平了。")
print()

# ============================================================
line()
print("二、训不训 block：4937 全训 vs 冻结 block 只训词表头 1785")
line()
print()
t0 = time.time()
P_frz, h_frz = L.train_lm(rows, space, epochs=30, lr=0.05, trainable="block")
ppl_frz, _ = L.ppl_lm(sents, space, P_frz)
print("  冻结 block 训练完成（耗时 %.1f 秒）：损失 %.4f，训练集 PPL %.4f"
      % (time.time() - t0, h_frz[-1], ppl_frz))
print()
print("  %-30s %-12s %s" % ("做法", "训练集 PPL", "相对全参数"))
print("  " + "-" * 62)
print("  %-30s %-12.4f %s" % ("全参数训练 4937 个", 3.8898, "基准"))
print("  %-30s %-12.4f %s" % ("冻结 block 只训词表头 1785 个", ppl_frz, "%.1f 倍差" % (ppl_frz / 3.8898)))
print("  %-30s %-12.4f %s" % ("（参考）二元 alpha=0.01", 4.5062, "数数模型"))
print()
print("  贪心生成对比：")
print("    全参数  ：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("    冻结block：%s" % "".join(L.generate([], space, P_frz, max_new=12, strategy="greedy")))
print()
print("  冻结 block 也能到 %.2f（比瞎猜 105 好得多），说明随机 block 的输出里" % ppl_frz)
print("  仍有「位置 + 词向量」的信息可被词表头利用；但把 block 一起训，PPL 直接砍到 3.89。")
print("  结论和第 26 课一样：预训练好的底座值钱，只训最后一层是便宜但粗糙的做法。")
print()

# ============================================================
line()
print("三、温度 T：生成 12 条，看多样性怎么变")
line()
print()
print("  前缀空，种子 1..12，每条最多 12 个词；「首步熵」是空开头那一步分布的熵。")
print()
print("  %-6s %-10s %-8s %-10s %-10s %-10s %s" % ("T", "首步第一名", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for T in (0.3, 0.7, 1.0, 1.3, 1.6):
    kept, h1, top1 = filtered_stats(p_empty, temp=T)
    m = batch_metrics(temp=T, temp_=None) if False else batch_metrics("temp", temp=T)
    print("  %-6.1f %-10.4f %-8.4f %-10s %-10.2f %-10.4f %s"
          % (T, top1, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  读表：T 从 0.3 升到 1.3，去重句子 8/12 → 12/12，distinct-1 从 0.43 升到 0.80；")
print("        T=1.6 时 distinct-1 回落到 0.74 —— 长尾里的怪词被抽进来，句子开始不搭界。")
print("        所以多样性不是越高越好：0.7~1.0 左右是「能读」和「有变化」的折中。")
print()

# ============================================================
line()
print("四、top-k：固定留 k 个，看多样性怎么变（T=1.0）")
line()
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %s" % ("k", "首步留下", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for k in (1, 3, 5, 10, 20, 50):
    kept, h1, top1 = filtered_stats(p_empty, temp=1.0, k=k)
    if k == 1:
        m = batch_metrics("greedy")
    else:
        m = batch_metrics("temp", temp=1.0, k=k)
    print("  %-8d %-10d %-10.4f %-10s %-10.2f %-10.4f %s"
          % (k, kept, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  k=1 就是贪心（12 条全一样）；k 从 3 涨到 50，distinct-1 从 0.40 涨到 0.79。")
print("  中间 k=20 的去重句子（10/12）比 k=10（12/12）少一点，是 12 条样本太少造成的波动，")
print("  不是规律 —— 看趋势要盯 distinct-1，不要盯某一行。")
print("  k=50 时已经接近不砍尾巴的原始分布（105 个出口里的长尾也被放进来）。")
print()

# ============================================================
line()
print("五、top-p：留到累计概率 p 为止，看多样性怎么变（T=1.0）")
line()
print()
print("  %-8s %-10s %-10s %-10s %-10s %-10s %s" % ("p", "首步留下", "首步熵", "去重句子", "平均长度", "distinct-1", "样例（种子 1）"))
print("  " + "-" * 92)
for tp in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
    kept, h1, top1 = filtered_stats(p_empty, temp=1.0, top_p=tp)
    m = batch_metrics("temp", temp=1.0, top_p=tp)
    print("  %-8.2f %-10d %-10.4f %-10s %-10.2f %-10.4f %s"
          % (tp, kept, h1, "%d/12" % m["uniq"], m["avg_len"], m["d1"], "".join(m["outs"][0])))
print()
print("  这张表的前缀是「空」，模型最没把握（首步熵 3.34），所以 p=0.50 也要留 9 个、")
print("  p=0.99 要留 37 个；换成前缀「退款」，p=0.50 只留 1 个（见 day27_sample.py）。")
print("  去重句子 10~12 条、distinct-1 都在 0.73~0.79 —— 空开头时 top-p 主要是在砍长尾，")
print("  对多样性的影响不如温度大。")
print("  对照 top-k 的表：k 必须提前写死；top-p 只需要说「保留 90% 的概率质量」。")
print()

# ============================================================
line()
print("小结：五个旋钮怎么配合")
line()
print()
print("  收口方式：末位收口 > 平均收口（生成任务里位置信息要紧）")
print("  block 训练：全参数 3.89 vs 冻结 10.63（底座要训）")
print("  温度：0.7~1.0 是「能读但有点变化」的区间；太小复读、太大乱接")
print("  top-k：k=3~20 常用；k=1 等于贪心")
print("  top-p：0.9 附近最常用，候选个数自动伸缩，比 top-k 省心")
print("  真实模型（GPT 等）的默认组合通常是：温度 0.7~1.0 + top-p 0.9~0.95。")
```

### 12.3 真实运行输出

```text
==============================================================================
一、收口方式：末位收口（默认） vs 平均收口
==============================================================================

  末位收口：只拿前缀最后一个词的输出当「当前状态」（本课默认，PPL 3.8898）
  平均收口：把所有词的输出平均（第 25/26 课的做法）。重新训 30 轮看看：

  平均收口训练完成（耗时 32.3 秒）：损失 1.6725，训练集 PPL 4.4068
  对比：末位收口 PPL 3.8898 → 平均收口 PPL 4.4068，差了 13.3%

  贪心生成对比（前缀空）：
    末位收口：价格实惠质量不错
    平均收口：价格便宜质量不错

  为什么末位更好？第 25 课讲过：平均会把位置信息抵消掉。
  生成时「最后一个词是什么」恰恰最重要 —— 平均把它摊平了。

==============================================================================
二、训不训 block：4937 全训 vs 冻结 block 只训词表头 1785
==============================================================================

  冻结 block 训练完成（耗时 31.1 秒）：损失 2.4828，训练集 PPL 10.6349

  做法                             训练集 PPL      相对全参数
  --------------------------------------------------------------
  全参数训练 4937 个                   3.8898       基准
  冻结 block 只训词表头 1785 个          10.6349      2.7 倍差
  （参考）二元 alpha=0.01              4.5062       数数模型

  贪心生成对比：
    全参数  ：价格实惠质量不错
    冻结block：西红柿有点价格便宜

  冻结 block 也能到 10.63（比瞎猜 105 好得多），说明随机 block 的输出里
  仍有「位置 + 词向量」的信息可被词表头利用；但把 block 一起训，PPL 直接砍到 3.89。
  结论和第 26 课一样：预训练好的底座值钱，只训最后一层是便宜但粗糙的做法。

==============================================================================
三、温度 T：生成 12 条，看多样性怎么变
==============================================================================

  前缀空，种子 1..12，每条最多 12 个词；「首步熵」是空开头那一步分布的熵。

  T      首步第一名      首步熵      去重句子       平均长度       distinct-1 样例（种子 1）
  --------------------------------------------------------------------------------------------
  0.3    0.5263     1.8706   8/12       3.67       0.4318     价格实惠质量不错
  0.7    0.1647     3.0913   12/12      3.25       0.7949     价格实惠质量不错
  1.0    0.1075     3.3379   12/12      3.17       0.7895     价格实惠质量不错
  1.3    0.0815     3.5239   12/12      3.33       0.8000     保质期长毛直接
  1.6    0.0663     3.6916   12/12      3.92       0.7447     分量果子烂了

  读表：T 从 0.3 升到 1.3，去重句子 8/12 → 12/12，distinct-1 从 0.43 升到 0.80；
        T=1.6 时 distinct-1 回落到 0.74 —— 长尾里的怪词被抽进来，句子开始不搭界。
        所以多样性不是越高越好：0.7~1.0 左右是「能读」和「有变化」的折中。

==============================================================================
四、top-k：固定留 k 个，看多样性怎么变（T=1.0）
==============================================================================

  k        首步留下       首步熵        去重句子       平均长度       distinct-1 样例（种子 1）
  --------------------------------------------------------------------------------------------
  1        1          0.0000     1/12       4.00       0.0833     价格实惠质量不错
  3        3          1.0645     9/12       3.58       0.3953     价格实惠质量不错
  5        5          1.5630     12/12      3.42       0.7317     价格实惠质量不错
  10       10         2.2462     12/12      3.67       0.7500     价格实惠质量不错
  20       20         2.8979     10/12      3.25       0.7179     到货提早通知体验很多
  50       50         3.3106     12/12      3.58       0.7907     价格实惠质量不错

  k=1 就是贪心（12 条全一样）；k 从 3 涨到 50，distinct-1 从 0.40 涨到 0.79。
  中间 k=20 的去重句子（10/12）比 k=10（12/12）少一点，是 12 条样本太少造成的波动，
  不是规律 —— 看趋势要盯 distinct-1，不要盯某一行。
  k=50 时已经接近不砍尾巴的原始分布（105 个出口里的长尾也被放进来）。

==============================================================================
五、top-p：留到累计概率 p 为止，看多样性怎么变（T=1.0）
==============================================================================

  p        首步留下       首步熵        去重句子       平均长度       distinct-1 样例（种子 1）
  --------------------------------------------------------------------------------------------
  0.50     9          2.1430     11/12      3.75       0.7333     价格实惠质量不错
  0.70     15         2.6351     10/12      3.33       0.7750     价格实惠质量不错
  0.80     19         2.8515     10/12      3.25       0.7692     到货提早通知体验很多
  0.90     24         3.0605     12/12      3.42       0.7561     价格实惠质量不错
  0.95     28         3.1871     12/12      3.42       0.7317     价格实惠质量不错
  0.99     37         3.2812     12/12      3.50       0.7857     价格实惠质量不错

  这张表的前缀是「空」，模型最没把握（首步熵 3.34），所以 p=0.50 也要留 9 个、
  p=0.99 要留 37 个；换成前缀「退款」，p=0.50 只留 1 个（见 day27_sample.py）。
  去重句子 10~12 条、distinct-1 都在 0.73~0.79 —— 空开头时 top-p 主要是在砍长尾，
  对多样性的影响不如温度大。
  对照 top-k 的表：k 必须提前写死；top-p 只需要说「保留 90% 的概率质量」。

==============================================================================
小结：五个旋钮怎么配合
==============================================================================

  收口方式：末位收口 > 平均收口（生成任务里位置信息要紧）
  block 训练：全参数 3.89 vs 冻结 10.63（底座要训）
  温度：0.7~1.0 是「能读但有点变化」的区间；太小复读、太大乱接
  top-k：k=3~20 常用；k=1 等于贪心
  top-p：0.9 附近最常用，候选个数自动伸缩，比 top-k 省心
  真实模型（GPT 等）的默认组合通常是：温度 0.7~1.0 + top-p 0.9~0.95。
```

### 12.4 代码拆解

**① 收口方式：末位 3.8898 vs 平均 4.4068（差 13.3%）**

| 收口 | 训练集 PPL | 贪心生成（空开头） |
|---|---|---|
| 末位收口（默认） | **3.8898** | 价格实惠质量不错 |
| 平均收口 | 4.4068 | 价格便宜质量不错 |

平均收口也能写出通顺的句子，但 PPL 高了 13.3%。为什么？第 25 课讲过：平均会把位置编码的贡献抵消掉，而生成任务里「最后一个词是什么」最重要。平均收口把 4 个位置的输出混成一个点，相当于让模型在「模糊的记忆」里猜下一个词。

**② 训不训 block：全参 3.89 vs 冻结 10.63（2.7 倍差）**

| 做法 | 训练集 PPL | 相对全参数 |
|---|---|---|
| 全参数训练 4937 个 | **3.8898** | 基准 |
| 冻结 block 只训词表头 1785 个 | 10.6349 | 2.7 倍差 |
| （参考）二元 alpha=0.01 | 4.5062 | 数数模型 |

冻结 block 时，随机初始化的 block 输出里仍有「位置 + 词向量」的信息可被词表头利用，所以 PPL 10.63 比瞎猜 105 好得多；但把 block 一起训，PPL 直接砍到 3.89。

结论和第 26 课一致：**底座要训**。真实大模型先在大规模语料上预训练底座，再换头微调；如果底座是随机的，只训最后一层效果会差很多。

**③ 温度：多样性不是越高越好**

| T | 首步第一名 | 首步熵 | 去重句子 | 平均长度 | distinct-1 | 样例（种子 1） |
|---|---|---|---|---|---|---|
| 0.3 | 0.5263 | 1.8706 | 8/12 | 3.67 | 0.4318 | 价格实惠质量不错 |
| 0.7 | 0.1647 | 3.0913 | 12/12 | 3.25 | 0.7949 | 价格实惠质量不错 |
| 1.0 | 0.1075 | 3.3379 | 12/12 | 3.17 | 0.7895 | 价格实惠质量不错 |
| 1.3 | 0.0815 | 3.5239 | 12/12 | 3.33 | 0.8000 | 保质期长毛直接 |
| 1.6 | 0.0663 | 3.6916 | 12/12 | 3.92 | 0.7447 | 分量果子烂了 |

- T 从 0.3 升到 1.3，去重句子 8/12 → 12/12，distinct-1 从 0.43 升到 0.80；
- T=1.6 时 distinct-1 回落到 0.74 —— 长尾里的怪词被抽进来，句子开始不搭界（「分量 果子 烂了」）；
- 所以 0.7~1.0 是「能读」和「有变化」的折中。

**④ top-k：固定留 k 个**

| k | 首步留下 | 首步熵 | 去重句子 | 平均长度 | distinct-1 |
|---|---|---|---|---|---|
| 1 | 1 | 0.0000 | 1/12 | 4.00 | 0.0833 |
| 3 | 3 | 1.0645 | 9/12 | 3.58 | 0.3953 |
| 5 | 5 | 1.5630 | 12/12 | 3.42 | 0.7317 |
| 10 | 10 | 2.2462 | 12/12 | 3.67 | 0.7500 |
| 20 | 20 | 2.8979 | 10/12 | 3.25 | 0.7179 |
| 50 | 50 | 3.3106 | 12/12 | 3.58 | 0.7907 |

- k=1 就是贪心：12 条全一样，distinct-1 只有 0.0833；
- k 从 3 到 50，distinct-1 从 0.40 升到 0.79；
- k=20 的去重句子（10/12）比 k=10（12/12）少一点，是 12 条样本太少的波动，不是规律 —— 看趋势盯 distinct-1，不要盯某一行。

**⑤ top-p：留到累计概率 p 为止**

| p | 首步留下 | 首步熵 | 去重句子 | 平均长度 | distinct-1 |
|---|---|---|---|---|---|
| 0.50 | 9 | 2.1430 | 11/12 | 3.75 | 0.7333 |
| 0.70 | 15 | 2.6351 | 10/12 | 3.33 | 0.7750 |
| 0.80 | 19 | 2.8515 | 10/12 | 3.25 | 0.7692 |
| 0.90 | 24 | 3.0605 | 12/12 | 3.42 | 0.7561 |
| 0.95 | 28 | 3.1871 | 12/12 | 3.42 | 0.7317 |
| 0.99 | 37 | 3.2812 | 12/12 | 3.50 | 0.7857 |

这张表的前缀是「空」，模型最没把握（首步熵 3.34），所以 p=0.50 也要留 9 个、p=0.99 要留 37 个；换成前缀「退款」，p=0.50 只留 1 个（第 9 节实测）。
在空开头下，去重句子 10~12 条、distinct-1 都在 0.73~0.79 —— top-p 主要作用是在砍长尾，对多样性的影响不如温度大。

**⑥ 五个旋钮总表**

| 旋钮 | 推荐 | 理由 |
|---|---|---|
| 收口 | 末位收口 | 3.8898 < 4.4068，生成任务位置信息要紧 |
| block | 全参数训练 | 3.8898 < 10.6349，底座要训 |
| 温度 | 0.7~1.0 | 太小复读、太大乱接 |
| top-k | 3~20 | k=1 是贪心；k 要按语料调 |
| top-p | 0.9~0.95 | 候选数自动伸缩，GPT 类模型常用 |

> 记住：真实模型的默认组合通常是 **温度 0.7~1.0 + top-p 0.9~0.95**；本课的小模型照这个调，输出也最像「能读的短句」。

### 12.5 小自测

**题 1**：为什么平均收口 PPL 更差？用第 25 课的知识解释。
**答**：平均会把位置编码的贡献抵消（平均(v+PE) = 平均(v) + 平均(PE)），生成任务需要知道「最后一个词是什么」，平均把它摊平了。

**题 2**：冻结 block 只训词表头，PPL 10.63 比二元 alpha=0.01 的 4.51 还差，说明什么？
**答**：说明随机初始化的 block 虽然能给词表头一些可用特征（比瞎猜 105 好），但远不如把底座训起来（3.89）；也和「底座要预训练、只训最后一层是便宜但粗糙的做法」一致。

**题 3**：温度 T=1.6 时 distinct-1 反而比 T=1.3 低（0.74 vs 0.80），是 bug 吗？
**答**：不是。T=1.6 时更多长尾怪词被抽中，句子更容易提前遇到 `<EOS>` 或拼出不搭界的短句，12 条样本下 distinct-1 回落；看多样性要结合去重句子和平均长度一起看。

---

## 十三、第八步：七个坑、实验报告、54 项自检

### 13.1 完整可运行代码：`code/day27_errors.py`

```python
# -*- coding: utf-8 -*-
"""
day27_errors.py —— 七个坑：会报错的、不报错但算歪的、以及「口径错」

本课新加的坑，一半会直接抛异常（好事，马上知道），
另一半**不报错**，只是悄悄给你一个错答案（最坑）。

  坑 1  温度 = 0        → ZeroDivisionError（1/T 里除数为 0）
  坑 2  exp 太大        → OverflowError（softmax 忘了先减最大值）
  坑 3  top-k = 0       → 归一化时除数为 0（我们的代码用「至少留 1 个」兜底）
  坑 4  贪心不停笔      → 不报错，原地复读（把 <EOS> 清零后的样子）
  坑 5  忘了接回前缀    → 不报错，写出来的不是句子，是 6 个「下一个词」
  坑 6  词表外的开头    → 不报错，静默变成「空开头」，生成「价格实惠质量不错」
  坑 7  PPL 当准确率    → 不报错，口径全错（3.89 不是 3.89%）

运行：python day27_errors.py
"""
import math
import os
import random

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=76):
    print(ch * n)


# ============================================================
line()
print("坑 1：温度 = 0 —— 1/T 里除数为 0")
line()
print()
try:
    L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=0.0, rng=random.Random(1))
except Exception as e:
    print("  报错类型：%s" % type(e).__name__)
    print("  报错信息：%s" % e)
print("  正确做法：想「只要第一名」就用 strategy=\"greedy\"，不要用 temp=0。")
print("  温度必须 > 0；想接近贪心可以写 0.01，但别写 0。")
print()

# ============================================================
line()
print("坑 2：exp 太大 —— softmax 忘了先减最大值")
line()
print()
try:
    math.exp(1000.0)
except Exception as e:
    print("  math.exp(1000) 报错：%s: %s" % (type(e).__name__, e))
print("  为什么减最大值就没事？因为 softmax(x) 对「所有 x 同加一个常数」不变：")
print("    exp(x_i - M) / Σ exp(x_j - M) = exp(x_i) / Σ exp(x_j)")
big = [1000.0, 999.0, 998.0]
print("  A.softmax([1000, 999, 998]) = %s（没有溢出）"
      % ["%.6f" % v for v in A.softmax(big, 1.0)])
print("  第 24 课写的 day24_data.softmax 已经内置减最大值（第 26 课也在用），自己手写时别忘了。")
print()

# ============================================================
line()
print("坑 3：top-k = 0 / top-p = 0 —— 归一化时 0 做除数")
line()
print()


def naive_topk(probs, k):
    """没做兜底的 top-k：k=0 时一个都不留，sum=0 → 除零"""
    order = sorted(range(len(probs)), key=lambda c: -probs[c])[:k]
    keep = set(order)
    q = [v if c in keep else 0.0 for c, v in enumerate(probs)]
    s = sum(q)
    return [v / s for v in q]


try:
    naive_topk([0.5, 0.3, 0.2], 0)
except Exception as e:
    print("  手写版 naive_topk(k=0) 报错：%s: %s" % (type(e).__name__, e))
print("  本课 day27_lm.pick_next 的兜底：top-k 用 max(1, k)，top-p 至少留第 1 名：")
c, q = L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=1.0, k=0, rng=random.Random(1))
print("    pick_next(k=0) 不崩，实际按 k=1 处理，挑中编号 %d，概率 %s" % (c, ["%.3f" % v for v in q]))
print("  但别把「兜底」当「正确」：想要 k=1 就写 k=1，别写 k=0 赌它帮你改。")
print()

# ============================================================
line()
print("坑 4：贪心不停笔 —— 不报错，原地复读")
line()
print()
loop = "".join(L.generate([], space, P, max_new=20, strategy="greedy", stop_eos=False))
print("  stop_eos=False（把 <EOS> 概率清零）贪心写 20 个词：")
print("    %s" % loop)
print("  它没有报错，只是掉进了「理赔 理赔 理赔」「便宜 便宜 便宜」的循环。")
print("  真实大模型也会复读（尤其贪心 / 低温度），所以工程上常用 repetition penalty。")
print()

# ============================================================
line()
print("坑 5：忘了把生成的词接回前缀 —— 写出来的不是句子")
line()
print()
print("  正确做法（自回归）：每次把新词接回前缀：")
print("    %s" % "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=1)))
print()
print("  错误做法（忘了接回）：前缀一直是「退款」，连抽 6 次「下一个词」：")
rng = random.Random(1)
draws = []
for _ in range(6):
    p, _, _ = L.forward_lm(["退款"], space, P)
    c, _ = L.pick_next(p, strategy="temp", temp=1.0, rng=rng)
    draws.append(inv[c])
print("    %s" % " ".join(draws))
print("  每个词单看都是「退款」后面可能接的词，但连起来不是一句话 ——")
print("  因为每次都在同一个起点重新抽，前后文完全没有关系。")
print()

# ============================================================
line()
print("坑 6：词表外的开头 —— 不报错，静默变成「空开头」")
line()
print()
oov = ["今天", "天气", "真好"]
print("  前缀「%s」：这些词在 103 词表里吗？%s"
      % (" ".join(oov), [w in idx for w in oov]))
vecs = D.prefix_vecs(oov, space)
print("  prefix_vecs 返回了 %d 个向量，全是 0：%s" % (len(vecs), vecs[0][:4]))
p_oov, _, _ = L.forward_lm(oov, space, P)
p_empty, _, _ = L.forward_lm([], space, P)
print("  用「今天 天气 真好」当前缀，预测前 3 名：%s"
      % " ".join(inv[c] for c in sorted(range(L.V), key=lambda c: -p_oov[c])[:3]))
print("  用「空」当前缀，预测前 3 名：          %s"
      % " ".join(inv[c] for c in sorted(range(L.V), key=lambda c: -p_empty[c])[:3]))
print("  两者最大概率差：%.2e —— 完全一样！"
      % max(abs(a - b) for a, b in zip(p_oov, p_empty)))
print("  生成结果：%s（它把你的开头当成「什么都没说」）"
      % "".join(L.generate(oov, space, P, max_new=12, strategy="greedy")))
print("  根因和第 16/21/24 课一样：词表外（OOV）的词被静默丢掉。")
print("  真实系统要先查「你的词在不在词表里」，不在就提示，而不是假装没看见。")
print()

# ============================================================
line()
print("坑 7：把困惑度当准确率 —— 口径全错")
line()
print()
ppl, ce = L.ppl_lm(sents, space, P)
print("  本课模型：PPL = %.4f，交叉熵 = %.4f" % (ppl, ce))
print("  ✗ 错读成「准确率 3.89%」或「错误率 3.89%」或「准确率 96.11%」")
print("  ✓ 正确读法：「模型每猜一个词，像在约 3.9 个词里犹豫」")
print("  同一批题目的 Top-1 命中率是 58.5%，Top-5 是 81.7% —— 和 PPL 不是一回事。")
print("  而且 %.4f 是**训练集**分数（模型把 81 条留言背下来了）；" % ppl)
print("  换到没背过的 16 条留出集，二元模型从 4.39 掉到 22.99，那才是「没见过」的样子。")
print()
print("  一句总结：报错不可怕（马上能改）；不报错的坑才要命 ——")
print("  贪心复读、断链、OOV、口径错，四个都不抛异常。")
```

### 13.2 真实运行输出

```text
============================================================================
坑 1：温度 = 0 —— 1/T 里除数为 0
============================================================================

  报错类型：ZeroDivisionError
  报错信息：float division by zero
  正确做法：想「只要第一名」就用 strategy="greedy"，不要用 temp=0。
  温度必须 > 0；想接近贪心可以写 0.01，但别写 0。

============================================================================
坑 2：exp 太大 —— softmax 忘了先减最大值
============================================================================

  math.exp(1000) 报错：OverflowError: math range error
  为什么减最大值就没事？因为 softmax(x) 对「所有 x 同加一个常数」不变：
    exp(x_i - M) / Σ exp(x_j - M) = exp(x_i) / Σ exp(x_j)
  A.softmax([1000, 999, 998]) = ['0.665241', '0.244728', '0.090031']（没有溢出）
  第 24 课写的 day24_data.softmax 已经内置减最大值（第 26 课也在用），自己手写时别忘了。

============================================================================
坑 3：top-k = 0 / top-p = 0 —— 归一化时 0 做除数
============================================================================

  手写版 naive_topk(k=0) 报错：ZeroDivisionError: float division by zero
  本课 day27_lm.pick_next 的兜底：top-k 用 max(1, k)，top-p 至少留第 1 名：
    pick_next(k=0) 不崩，实际按 k=1 处理，挑中编号 0，概率 ['1.000', '0.000', '0.000']
  但别把「兜底」当「正确」：想要 k=1 就写 k=1，别写 k=0 赌它帮你改。

============================================================================
坑 4：贪心不停笔 —— 不报错，原地复读
============================================================================

  stop_eos=False（把 <EOS> 概率清零）贪心写 20 个词：
    价格实惠质量不错理赔理赔通知到货提前理赔理赔理赔理赔果子理赔理赔便宜便宜便宜便宜
  它没有报错，只是掉进了「理赔 理赔 理赔」「便宜 便宜 便宜」的循环。
  真实大模型也会复读（尤其贪心 / 低温度），所以工程上常用 repetition penalty。

============================================================================
坑 5：忘了把生成的词接回前缀 —— 写出来的不是句子
============================================================================

  正确做法（自回归）：每次把新词接回前缀：
    什么时候到货

  错误做法（忘了接回）：前缀一直是「退款」，连抽 6 次「下一个词」：
    什么时候 没动静 没动静 什么时候 什么时候 什么时候
  每个词单看都是「退款」后面可能接的词，但连起来不是一句话 ——
  因为每次都在同一个起点重新抽，前后文完全没有关系。

============================================================================
坑 6：词表外的开头 —— 不报错，静默变成「空开头」
============================================================================

  前缀「今天 天气 真好」：这些词在 103 词表里吗？[False, False, False]
  prefix_vecs 返回了 1 个向量，全是 0：[0.0, 0.0, 0.0, 0.0]
  用「今天 天气 真好」当前缀，预测前 3 名：价格 西红柿 群主
  用「空」当前缀，预测前 3 名：          价格 西红柿 群主
  两者最大概率差：0.00e+00 —— 完全一样！
  生成结果：价格实惠质量不错（它把你的开头当成「什么都没说」）
  根因和第 16/21/24 课一样：词表外（OOV）的词被静默丢掉。
  真实系统要先查「你的词在不在词表里」，不在就提示，而不是假装没看见。

============================================================================
坑 7：把困惑度当准确率 —— 口径全错
============================================================================

  本课模型：PPL = 3.8898，交叉熵 = 1.3584
  ✗ 错读成「准确率 3.89%」或「错误率 3.89%」或「准确率 96.11%」
  ✓ 正确读法：「模型每猜一个词，像在约 3.9 个词里犹豫」
  同一批题目的 Top-1 命中率是 58.5%，Top-5 是 81.7% —— 和 PPL 不是一回事。
  而且 3.8898 是**训练集**分数（模型把 81 条留言背下来了）；
  换到没背过的 16 条留出集，二元模型从 4.39 掉到 22.99，那才是「没见过」的样子。

  一句总结：报错不可怕（马上能改）；不报错的坑才要命 ——
  贪心复读、断链、OOV、口径错，四个都不抛异常。
```

### 13.3 七个坑逐条拆解 + 报错急救表

| 坑 | 现象 | 报错类型 | 根因 | 改法 |
|---|---|---|---|---|
| 1 温度=0 | 程序崩 | `ZeroDivisionError: float division by zero` | `1/T` 里 T 做除数 | 想只要第一名用 `strategy="greedy"`，别写 `temp=0` |
| 2 exp 太大 | 程序崩 | `OverflowError: math range error` | softmax 直接 `math.exp(1000)` | 先减最大值：`exp(x - max(x))` |
| 3 top-k=0 | 程序崩（手写版） | `ZeroDivisionError` | 一个候选都不留，`sum=0` 再做除数 | 用 `max(1, k)` 兜底；但想要 k=1 就写 1 |
| 4 贪心不停笔 | **不报错**，原地复读 | 无 | 每步只选最稳的，进入循环出不来 | 用温度/top-p；或 `repetition penalty` |
| 5 忘了接回前缀 | **不报错**，词不成句 | 无 | 每次都从同一个前缀重抽 | 生成后 `seq.append(w)` 再接下一轮 |
| 6 词表外开头 | **不报错**，静默变空开头 | 无（若直接查 `space[w]` 会 `KeyError`） | OOV 词被 `prefix_vecs` 过滤光，兜底成全 0 向量 | 生成前先检查每个词在不在 `idx` 里，不在就提示 |
| 7 PPL 当准确率 | **不报错**，口径全错 | 无 | 把「犹豫范围」当成「命中率」 | 记住 PPL = exp(交叉熵) = 1/几何平均概率 |

**再补三个常见报错（自己写代码时容易撞上）：**

| 报错 | 典型触发 | 怎么改 |
|---|---|---|
| `ValueError: math domain error` | `math.log(0)`，某个词概率被算成 0 | 概率加个下限 `max(p, 1e-12)`（本课 `ppl_lm` 就是这么写的） |
| `KeyError: '今天'` | 没过滤就 `space["今天"]`，词表外 | 先 `if w in space` 再取，或用 `prefix_vecs` |
| `IndexError: list index out of range` | 拿生成结果的下标去取前缀，没考虑抽到 `<EOS>` 提前停笔 | 停笔时不要假设还有下一个词（第 9 节 `trace` 打印就踩过这个） |

**四个「不报错但算歪」的坑（最要命）：**

1. **贪心复读**：不抛异常，只是输出一长串「理赔 理赔 理赔」；
2. **断链**：不抛异常，输出「什么时候 没动静 没动静 什么时候…」，每个词单看都对，连起来不是句子；
3. **OOV 静默**：不抛异常，你的开头被当成空开头，生成「价格实惠质量不错」，和没写开头一模一样（最大概率差 0.00e+00）；
4. **口径错**：不抛异常，把 PPL 3.89 说成准确率 3.89%。

> 记住：**报错不可怕（马上能改），不报错的坑才要命。** 写完生成代码，先检查这四件事：会不会复读？词有没有接回前缀？开头词在不在词表？报的是 PPL 还是准确率？

### 13.4 完整可运行代码：`code/day27_report.py`

```python
# -*- coding: utf-8 -*-
"""
day27_report.py —— 把本课所有关键数字汇总成一份 Markdown 报告

读存档 语言模型27.json（不重训），重新算一遍并写进 code/文本生成报告.md：
  ① 模型与语料配置
  ② 困惑度总表（瞎猜 / 一元 / 二元 / Transformer）+ Top-1 / Top-5 命中率
  ③ 四个前缀的下一个词分布（前 5 名 + 熵 + 累加到 90% 要几个词）
  ④ 四种采样策略在三个前缀下的生成结果（种子 1/2/3）
  ⑤ 结论五条

运行：python day27_report.py
"""
import math
import os

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")
OUT = os.path.join(HERE, "文本生成报告.md")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


lines = []
add = lines.append

add("# 文本生成与采样策略 · 实验报告（第 27 课）")
add("")
add("- 语料：81 条团长留言 / 285 个词 / 平均每条 3.52 词")
add("- 出口：105 个（103 个真词 + `<BOS>` + `<EOS>`）")
add("- 填空题：366 道 = 285 个词 + 81 个 `<EOS>`")
add("- 参数：block 3152 + 词表头 1785（105×16 + 105）= **4937 个**")
add("- 结构：Transformer block（位置编码 / 自注意力 / 残差 / 层归一化 / 前馈）→ 末位收口 16 维 → 词表头 105 出口")
add("- 训练：SGD，学习率 0.05，30 轮，梯度裁剪 5.0，种子 20261215")
add("")

# ---------- ② 困惑度总表 ----------
ppl, ce = L.ppl_lm(sents, space, P)
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp1, _ = D.bigram_ppl()
bp01, _ = D.bigram_ppl(sents, 0.01)
rows = D.samples()
ok1 = ok5 = 0
for pref, tgt in rows:
    p, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -p[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]

add("## 一、困惑度总表（同一批 366 道填空题）")
add("")
add("| 模型 | 困惑度 PPL | 说明 |")
add("|---|---|---|")
add("| 瞎猜（105 个出口均分） | %.4f | 零知识 |" % u)
add("| 一元（只看词频，alpha=1） | %.4f | 只背词频 |" % up)
add("| 二元（只看前一个词，alpha=1） | %.4f | 被平滑罚惨了，不公平 |" % bp1)
add("| 二元（只看前一个词，alpha=0.01） | %.4f | 调好平滑后的公平对手 |" % bp01)
add("| **Transformer 语言模型（本课）** | **%.4f** | 4937 参数全参数训练，末位收口 |" % ppl)
add("")
add("- 平均交叉熵 %.6f，exp(交叉熵) = %.6f（与 PPL 一致）" % (ce, math.exp(ce)))
add("- 对 alpha=1 的二元：降低 %.1f%%；对调好的 alpha=0.01 二元：只低 %.1f%%"
    % (100 * (1 - ppl / bp1), 100 * (1 - ppl / bp01)))
add("- 下一词 Top-1 命中率 **%d/%d = %.1f%%**，Top-5 命中率 **%d/%d = %.1f%%**"
    % (ok1, len(rows), 100.0 * ok1 / len(rows), ok5, len(rows), 100.0 * ok5 / len(rows)))
add("- 注意：以上都是**训练集**分数；4937 参数 / 366 道题 = 13.5 倍，模型已把 81 条留言背熟")
add("")

# ---------- ③ 前缀分布 ----------
add("## 二、训练后：四个前缀的下一个词分布")
add("")
add("| 前缀 | 熵 H | 困惑度 e^H | 累加到 90% 需几个词 | 前 5 名（词 概率） |")
add("|---|---|---|---|---|")
for pref in (["退款"], ["团长"], ["价格"], ["番茄"]):
    p, _, _ = L.forward_lm(pref, space, P)
    order = sorted(range(L.V), key=lambda c: -p[c])
    h = entropy(p)
    acc = 0.0
    n90 = 0
    for c in order:
        acc += p[c]
        n90 += 1
        if acc >= 0.90:
            break
    top5 = " / ".join("%s %.3f" % (inv[c], p[c]) for c in order[:5])
    add("| %s | %.4f | %.2f | %d | %s |" % (" ".join(pref), h, math.exp(h), n90, top5))
add("")

# ---------- ④ 采样对比 ----------
add("## 三、四种采样策略：同一前缀、种子 1/2/3")
add("")
add("| 前缀 | 策略 | 种子 1 | 种子 2 | 种子 3 |")
add("|---|---|---|---|---|")
configs = [
    ("贪心", dict(strategy="greedy")),
    ("温度 T=1.0", dict(strategy="temp", temp=1.0)),
    ("温度 T=0.7", dict(strategy="temp", temp=0.7)),
    ("top-k = 5", dict(strategy="temp", temp=1.0, k=5)),
    ("top-p = 0.9", dict(strategy="temp", temp=1.0, top_p=0.9)),
]
for pref in (["退款"], ["番茄"], []):
    name = " ".join(pref) if pref else "（空）"
    for label, kw in configs:
        outs = ["".join(L.generate(list(pref), space, P, max_new=12, seed=s, **kw)) for s in (1, 2, 3)]
        add("| %s | %s | %s | %s | %s |" % (name, label, outs[0], outs[1], outs[2]))
add("")

# ---------- 贪心不复读 ----------
add("## 四、贪心复读与土办法")
add("")
g_loop = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False))
g_fix = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False, forbid_repeat=True))
add("- 贪心 + 不许停笔（24 词）：`%s`" % g_loop)
add("- 贪心 + 禁止重复（24 词）：`%s`" % g_fix)
add("")

# ---------- ⑤ 结论 ----------
add("## 五、结论")
add("")
add("1. 语言模型 = 分类器换个头：同一个 Transformer block，2 个出口是「好评/差评」，105 个出口就是「猜下一个词」。")
add("2. 自回归 = 把刚写出的词接回输入再算下一个；断链就不是句子。")
add("3. 贪心最稳但会复读；温度不改排名只改集中度；top-k 固定留 k 个；top-p 按累计概率留、候选个数自动伸缩。")
add("4. 困惑度 = exp(平均交叉熵) = 1/几何平均概率；PPL 3.89 的意思是「像在 3.9 个词里犹豫」，不是准确率。")
add("5. 别拿没调好的对手比：二元模型 alpha=1 是 42.58，调到 0.01 就是 4.51，Transformer 的 3.89 只赢 13.7%。")
add("6. 训练集 PPL 好看不代表泛化好：留出集 16 条里 66.2% 的两词搭配在训练集出现过，语料是模板换词，留出法在这里不严格。")
add("")

md = "\n".join(lines) + "\n"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(md)

print("报告已写入：%s" % os.path.basename(OUT))
print("行数：%d 行，字符数：%d" % (len(lines), len(md)))
print()
print("核心数字速览：")
print("  PPL：瞎猜 %.2f / 一元 %.2f / 二元(a=1) %.2f / 二元(a=0.01) %.2f / Transformer %.4f"
      % (u, up, bp1, bp01, ppl))
print("  Top-1 %.1f%% / Top-5 %.1f%%（366 道题，训练集）" % (100.0 * ok1 / len(rows), 100.0 * ok5 / len(rows)))
print("  贪心(空开头)：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("  报告前 12 行预览：")
for ln in lines[:12]:
    print("    " + ln)
```

### 13.5 真实运行输出

```text
报告已写入：文本生成报告.md
行数：67 行，字符数：2598

核心数字速览：
  PPL：瞎猜 105.00 / 一元 58.29 / 二元(a=1) 42.58 / 二元(a=0.01) 4.51 / Transformer 3.8898
  Top-1 58.5% / Top-5 81.7%（366 道题，训练集）
  贪心(空开头)：价格实惠质量不错
  报告前 12 行预览：
    # 文本生成与采样策略 · 实验报告（第 27 课）
    
    - 语料：81 条团长留言 / 285 个词 / 平均每条 3.52 词
    - 出口：105 个（103 个真词 + `<BOS>` + `<EOS>`）
    - 填空题：366 道 = 285 个词 + 81 个 `<EOS>`
    - 参数：block 3152 + 词表头 1785（105×16 + 105）= **4937 个**
    - 结构：Transformer block（位置编码 / 自注意力 / 残差 / 层归一化 / 前馈）→ 末位收口 16 维 → 词表头 105 出口
    - 训练：SGD，学习率 0.05，30 轮，梯度裁剪 5.0，种子 20261215
    
    ## 一、困惑度总表（同一批 366 道填空题）
    
    | 模型 | 困惑度 PPL | 说明 |
```

脚本会把本课所有关键数字写进 `code/文本生成报告.md`（67 行，2598 字符），内容包括：模型与语料配置、困惑度总表（含公平对手 alpha=0.01 的 4.5062）、四个前缀的下一个词分布、四种<mark class="term-hl">采样策略</mark>在三个前缀下的生成结果、贪心复读对比、六条结论。打开文件就能看到一张完整的「实验结果单」。

### 13.6 完整可运行代码：`code/day27_check.py`

```python
# -*- coding: utf-8 -*-
"""
day27_check.py —— 第 27 课自检：把课文里每个数字和每条结论都断言一遍

分五组：
  A. 数据与基线（10 项）
  B. 模型与反向传播（8 项，含中心差分梯度校验）
  C. 采样与生成（15 项）
  D. 训练结果与存档（12 项）
  E. 手算与报错（8 项）

运行：python day27_check.py
"""
import copy
import json
import math
import os
import random

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)
rows = D.samples()

passed = 0
failed = []


def ok(cond, name):
    global passed
    if cond:
        passed += 1
        print("  [%02d] OK  %s" % (passed, name))
    else:
        failed.append(name)
        print("  [--] FAIL %s" % name)


def close(a, b, tol=1e-6):
    return abs(a - b) <= tol * max(1.0, abs(a), abs(b))


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


print("=" * 74)
print("A. 数据与基线")
print("=" * 74)
st = D.stats()
ok(st["n_sent"] == 81 and st["n_tok"] == 285 and st["n_vocab"] == 105, "语料 81 条 / 285 词 / 出口 105")
ok(st["n_word"] == 103 and D.BOS in idx and D.EOS in idx, "103 个真词 + <BOS> + <EOS>")
ok(len(rows) == 366 and sum(1 for _, t in rows if t == idx[D.EOS]) == 81, "填空题 366 道 = 285 词 + 81 <EOS>")
ok(D.prefix_vecs([], space) == [[0.0] * 16], "空前缀 → 1 个全 0 向量（<BOS> 的替身）")
ok(len(D.prefix_vecs(["退款", "团长"], space)) == 2, "两词前缀 → 2 个向量")
u, uce = D.uniform_ppl()
ok(close(u, 105.0) and close(uce, math.log(105.0)), "瞎猜 PPL = 105 = exp(ln105)")
up, _ = D.unigram_ppl()
ok(close(up, 58.2874, 1e-4), "一元 alpha=1 PPL = 58.2874")
bp, _ = D.bigram_ppl()
ok(close(bp, 42.5831, 1e-4), "二元 alpha=1 PPL = 42.5831")
bp01, _ = D.bigram_ppl(sents, 0.01)
ok(close(bp01, 4.5062, 1e-4), "二元 alpha=0.01 PPL = 4.5062（公平对手）")
pu, _ = D.unigram_probs()
ok(abs(sum(pu) - 1.0) < 1e-9, "一元概率合计 = 1")

print("=" * 74)
print("B. 模型与反向传播")
print("=" * 74)
P0 = L.make_params()
ok(L.count_params(P0) == 4937, "参数 = 3152 + 1785 = 4937")
ok(len(P0["Wg"]) == 105 and len(P0["Wg"][0]) == 16 and len(P0["bg"]) == 105, "词表头 Wg 105×16 / bg 105")
p, loss, cache = L.forward_lm(["番茄", "新鲜"], space, P0, idx["价格"])
ok(abs(sum(p) - 1.0) < 1e-12 and all(v > 0 for v in p), "前向输出 105 个概率，合计 = 1，全为正")
ok(close(loss, -math.log(p[idx["价格"]]), 1e-12), "损失 = −ln p(目标词)")
G = L.backward_lm(cache, P0)
ok(abs(sum(G["bg"])) < 1e-12, "dlogits = p − y 的 105 个分量加起来 = 0")
# 词表头 dWg 公式抽查
sent = cache["sent"]
dlogits = [p[c] - (1.0 if c == idx["价格"] else 0.0) for c in range(L.V)]
ok(close(G["Wg"][12][13], dlogits[12] * sent[13], 1e-12), "dWg[c][k] = dlogits[c] × sent[k] 抽查通过")
# 中心差分梯度校验（抽 4 个参数：Wg、bg、Wq、W2）
worst = 0.0
for key, i, j in (("Wg", 12, 13), ("bg", 12, None), ("Wq", 8, 15), ("W2", 1, 11)):
    ana = G[key][i] if j is None else G[key][i][j]
    P1, P2 = copy.deepcopy(P0), copy.deepcopy(P0)
    if j is None:
        P1[key][i] += 1e-5
        P2[key][i] -= 1e-5
    else:
        P1[key][i][j] += 1e-5
        P2[key][i][j] -= 1e-5
    num = (L.forward_lm(["番茄", "新鲜"], space, P1, idx["价格"])[1]
           - L.forward_lm(["番茄", "新鲜"], space, P2, idx["价格"])[1]) / 2e-5
    worst = max(worst, abs(ana - num) / max(1e-12, abs(ana) + abs(num)))
ok(worst < 1e-6, "中心差分梯度校验 4 个参数，最大相对误差 %.2e < 1e-6" % worst)

print("=" * 74)
print("C. 采样与生成")
print("=" * 74)
p_ref, _, _ = L.forward_lm(["退款"], space, P)
order = sorted(range(L.V), key=lambda c: -p_ref[c])
ok("".join(L.generate([], space, P, max_new=12, strategy="greedy")) == "价格实惠质量不错", "贪心（空开头）= 价格实惠质量不错")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="greedy")) == "什么时候到账", "贪心（退款）= 什么时候到账")
ok(len({"".join(L.generate(["退款"], space, P, max_new=12, strategy="greedy", seed=s)) for s in (1, 2, 3)}) == 1,
   "贪心换种子输出不变（用不上随机数）")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2))
   == "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2)),
   "同种子同参数 → 输出完全可复现")
ok("".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=1))
   != "".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=1.0, seed=2)),
   "不同种子 → 输出不同（温度采样有随机性）")
c_g, _ = L.pick_next(p_ref, "greedy")
ok(c_g == order[0] and inv[c_g] == "什么时候", "贪心 = argmax = 什么时候")
q03 = [v ** (1 / 0.3) for v in p_ref]
q03 = [v / sum(q03) for v in q03]
q20 = [v ** (1 / 2.0) for v in p_ref]
q20 = [v / sum(q20) for v in q20]
ok(q03[order[0]] > p_ref[order[0]] > q20[order[0]], "温度：T=0.3 第一名 0.9532 > T=1 0.5154 > T=2 0.1786")
ok(max(range(L.V), key=lambda c: q03[c]) == max(range(L.V), key=lambda c: q20[c]) == order[0],
   "温度不改排名：T=0.3 与 T=2.0 的 argmax 相同")
c_k, q_k = L.pick_next(p_ref, strategy="temp", temp=1.0, k=3, rng=random.Random(1))
ok(sum(1 for v in q_k if v > 0) == 3 and abs(sum(q_k) - 1.0) < 1e-12, "top-k=3 恰好留 3 个，重新归一化后合计 1")
c_k1, q_k1 = L.pick_next(p_ref, strategy="temp", temp=1.0, k=1, rng=random.Random(1))
ok(c_k1 == order[0] and close(q_k1[order[0]], 1.0), "top-k=1 等于贪心（第一名概率变 1）")
c_p, q_p = L.pick_next(p_ref, strategy="temp", temp=1.0, top_p=0.5, rng=random.Random(1))
ok(sum(1 for v in q_p if v > 0) == 1 and c_p == order[0], "top-p=0.5 在「退款」上只留 1 个词")
c_p9, q_p9 = L.pick_next(p_ref, strategy="temp", temp=1.0, top_p=0.9, rng=random.Random(1))
kept9 = sum(1 for v in q_p9 if v > 0)
ok(kept9 == 6, "top-p=0.9 在「退款」上留 6 个词（前 5 名累计 0.8850 < 0.9）")
ok(sum(p_ref[c] for c in order[:5]) < 0.90 <= sum(p_ref[c] for c in order[:6]),
   "边界核对：前 5 名累计 0.8850 < 0.9 ≤ 前 6 名累计 0.9188")
loop = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False)
run = best = 1
for i in range(1, len(loop)):
    run = run + 1 if loop[i] == loop[i - 1] else 1
    best = max(best, run)
ok(len(loop) == 24 and best >= 4, "贪心不许停笔 → 复读（最长连续同一个词 %d 次）" % best)
fix = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False, forbid_repeat=True)
ok(len(fix) == 24 and len(set(fix)) == 24, "forbid_repeat → 24 个词全不重复")
ok(D.EOS not in L.generate([], space, P, max_new=12, strategy="greedy"), "生成结果里不会出现 <EOS>（它只负责停笔）")

print("=" * 74)
print("D. 训练结果与存档")
print("=" * 74)
ok(os.path.exists(CKPT), "存档 语言模型27.json 存在")
ok(len(P) == 12 and len(P["Wg"]) == 105 and len(P["Wg"][0]) == 16, "存档 12 个键，Wg 105×16")
ppl, ce = L.ppl_lm(sents, space, P)
ok(close(ppl, 3.8898, 1e-4), "训练集 PPL = 3.8898")
ok(close(math.exp(ce), ppl, 1e-12), "exp(平均交叉熵) = PPL")
ok(ce < math.log(bp01), "Transformer 交叉熵 %.4f < 公平二元 %.4f" % (ce, math.log(bp01)))
ok(ppl < up and ppl < bp, "PPL 低于一元 / 二元（alpha=1）")
ok1 = ok5 = 0
for pref, tgt in rows:
    pp, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -pp[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]
ok(ok1 == 214 and ok5 == 299, "Top-1 214/366 = 58.5%，Top-5 299/366 = 81.7%")
ok(close(entropy(p_ref), 1.7270, 1e-4) and inv[order[0]] == "什么时候" and close(p_ref[order[0]], 0.5154, 1e-4),
   "前缀「退款」：熵 1.7270，Top1 什么时候 0.5154")
p_t, _, _ = L.forward_lm(["团长"], space, P)
o_t = sorted(range(L.V), key=lambda c: -p_t[c])
ok(inv[o_t[0]] == "辛苦" and close(p_t[o_t[0]], 0.4654, 1e-4), "前缀「团长」：Top1 辛苦 0.4654")
p_p, _, _ = L.forward_lm(["价格"], space, P)
o_p = sorted(range(L.V), key=lambda c: -p_p[c])
ok(inv[o_p[0]] == "实惠" and close(p_p[o_p[0]], 0.5067, 1e-4), "前缀「价格」：Top1 实惠 0.5067")
p_f, _, _ = L.forward_lm(["番茄"], space, P)
o_f = sorted(range(L.V), key=lambda c: -p_f[c])
ok(inv[o_f[0]] == "有点" and close(p_f[o_f[0]], 0.3253, 1e-4), "前缀「番茄」：Top1 有点 0.3253")
ok(L.V * L.DIM + L.V == 1785 and 4937 / 366 > 13.0, "词表头 1785 个参数；参数/题 = 13.5 倍")

print("=" * 74)
print("E. 手算与报错")
print("=" * 74)
ok(abs(sum(A.softmax([2.0, 1.0, 0.0, -1.0], 1.0)) - 1.0) < 1e-12, "softmax 归一化")
ps = A.softmax([2.0, 1.0, 0.0, -1.0], 1.0)
ok(close(ps[0], 0.6439, 1e-4) and close(ps[1], 0.2369, 1e-4) and close(ps[2], 0.0871, 1e-4) and close(ps[3], 0.0321, 1e-4),
   "手算 T=1：[0.6439, 0.2369, 0.0871, 0.0321]")
ok(close(A.softmax([2.0, 1.0, 0.0, -1.0], 0.5)[0], 0.864955, 1e-5), "手算 T=0.5 第一名 0.864955")
ok(close(math.exp(entropy(ps)), 2.579349, 1e-4), "手算 exp(熵) = 2.579349")
ppl_h, ce_h = D.ppl_from_logprobs([math.log(0.5), math.log(0.25), math.log(0.125)])
ok(close(ppl_h, 4.0, 1e-9) and close(ce_h, math.log(4.0), 1e-9), "手算 [0.5,0.25,0.125] → CE 1.386294 → PPL 4")
try:
    L.pick_next([0.5, 0.3, 0.2], strategy="temp", temp=0.0, rng=random.Random(1))
    ok(False, "温度=0 应抛 ZeroDivisionError")
except ZeroDivisionError:
    ok(True, "温度=0 → ZeroDivisionError")
try:
    math.exp(1000.0)
    ok(False, "exp(1000) 应抛 OverflowError")
except OverflowError:
    ok(True, "exp(1000) → OverflowError")
ok(all(math.isfinite(v) for v in A.softmax([1000.0, 999.0, 998.0], 1.0)), "减最大值后 softmax([1000,999,998]) 不溢出")
ok(len(L.generate([], space, P, max_new=12, strategy="greedy")) == 4, "贪心（空开头）写出 4 个词后遇到 <EOS> 停笔")

print()
print("=" * 74)
print("自检结果：%d 项通过，%d 项失败" % (passed, len(failed)))
if failed:
    for f in failed:
        print("  失败：" + f)
else:
    print("全部通过。")
```

### 13.7 真实运行输出

```text
==========================================================================
A. 数据与基线
==========================================================================
  [01] OK  语料 81 条 / 285 词 / 出口 105
  [02] OK  103 个真词 + <BOS> + <EOS>
  [03] OK  填空题 366 道 = 285 词 + 81 <EOS>
  [04] OK  空前缀 → 1 个全 0 向量（<BOS> 的替身）
  [05] OK  两词前缀 → 2 个向量
  [06] OK  瞎猜 PPL = 105 = exp(ln105)
  [07] OK  一元 alpha=1 PPL = 58.2874
  [08] OK  二元 alpha=1 PPL = 42.5831
  [09] OK  二元 alpha=0.01 PPL = 4.5062（公平对手）
  [10] OK  一元概率合计 = 1
==========================================================================
B. 模型与反向传播
==========================================================================
  [11] OK  参数 = 3152 + 1785 = 4937
  [12] OK  词表头 Wg 105×16 / bg 105
  [13] OK  前向输出 105 个概率，合计 = 1，全为正
  [14] OK  损失 = −ln p(目标词)
  [15] OK  dlogits = p − y 的 105 个分量加起来 = 0
  [16] OK  dWg[c][k] = dlogits[c] × sent[k] 抽查通过
  [17] OK  中心差分梯度校验 4 个参数，最大相对误差 1.54e-10 < 1e-6
==========================================================================
C. 采样与生成
==========================================================================
  [18] OK  贪心（空开头）= 价格实惠质量不错
  [19] OK  贪心（退款）= 什么时候到账
  [20] OK  贪心换种子输出不变（用不上随机数）
  [21] OK  同种子同参数 → 输出完全可复现
  [22] OK  不同种子 → 输出不同（温度采样有随机性）
  [23] OK  贪心 = argmax = 什么时候
  [24] OK  温度：T=0.3 第一名 0.9532 > T=1 0.5154 > T=2 0.1786
  [25] OK  温度不改排名：T=0.3 与 T=2.0 的 argmax 相同
  [26] OK  top-k=3 恰好留 3 个，重新归一化后合计 1
  [27] OK  top-k=1 等于贪心（第一名概率变 1）
  [28] OK  top-p=0.5 在「退款」上只留 1 个词
  [29] OK  top-p=0.9 在「退款」上留 6 个词（前 5 名累计 0.8850 < 0.9）
  [30] OK  边界核对：前 5 名累计 0.8850 < 0.9 ≤ 前 6 名累计 0.9188
  [31] OK  贪心不许停笔 → 复读（最长连续同一个词 8 次）
  [32] OK  forbid_repeat → 24 个词全不重复
  [33] OK  生成结果里不会出现 <EOS>（它只负责停笔）
==========================================================================
D. 训练结果与存档
==========================================================================
  [34] OK  存档 语言模型27.json 存在
  [35] OK  存档 12 个键，Wg 105×16
  [36] OK  训练集 PPL = 3.8898
  [37] OK  exp(平均交叉熵) = PPL
  [38] OK  Transformer 交叉熵 1.3584 < 公平二元 1.5054
  [39] OK  PPL 低于一元 / 二元（alpha=1）
  [40] OK  Top-1 214/366 = 58.5%，Top-5 299/366 = 81.7%
  [41] OK  前缀「退款」：熵 1.7270，Top1 什么时候 0.5154
  [42] OK  前缀「团长」：Top1 辛苦 0.4654
  [43] OK  前缀「价格」：Top1 实惠 0.5067
  [44] OK  前缀「番茄」：Top1 有点 0.3253
  [45] OK  词表头 1785 个参数；参数/题 = 13.5 倍
==========================================================================
E. 手算与报错
==========================================================================
  [46] OK  softmax 归一化
  [47] OK  手算 T=1：[0.6439, 0.2369, 0.0871, 0.0321]
  [48] OK  手算 T=0.5 第一名 0.864955
  [49] OK  手算 exp(熵) = 2.579349
  [50] OK  手算 [0.5,0.25,0.125] → CE 1.386294 → PPL 4
  [51] OK  温度=0 → ZeroDivisionError
  [52] OK  exp(1000) → OverflowError
  [53] OK  减最大值后 softmax([1000,999,998]) 不溢出
  [54] OK  贪心（空开头）写出 4 个词后遇到 <EOS> 停笔

==========================================================================
自检结果：54 项通过，0 项失败
全部通过。
```

54 项自检覆盖：

- **A 数据与基线（10 项）**：81 条 / 285 词 / 105 出口 / 366 道题；瞎猜 105；一元 58.2874；二元 42.5831；公平二元 4.5062；概率和 = 1；
- **B 模型与反向（7 项）**：4937 个参数；Wg 105×16；105 个概率和为 1；损失 = −ln p；Σ(p−y)=0；dWg 公式抽查；中心差分最大误差 1.54e-10；
- **C 采样（16 项）**：贪心输出确定；同种子可复现；不同种子不同；温度不改排名；top-k 留 k 个；top-p 边界 0.8850 < 0.9 ≤ 0.9188；复读最长 8 次；禁止重复 24 词全不同；
- **D 训练结果（12 项）**：PPL 3.8898；exp(CE)=PPL；Top-1 214/366；Top-5 299/366；四个前缀的 Top1 与概率；参数/题 13.5 倍；
- **E 手算与报错（9 项）**：softmax 四个数；T=0.5 第一名 0.864955；exp(熵)=2.579349；手算 PPL = 4；温度 0 抛 `ZeroDivisionError`；`exp(1000)` 抛 `OverflowError`；减最大值不溢出。

---

## 十四、本课自测（6 题，含报错排查与代码找错）

先自己做，答案就写在每题下面，做完再看。

### 自测 1（概念辨析）：语言模型为什么能「写字」？

一句话回答：模型每步输出的是什么？「自回归」体现在代码的哪一行？

**答**：模型每步输出 105 个出口（103 词 + `<BOS>` + `<EOS>`）上的概率分布，按某种采样策略挑一个词；自回归体现在 `day27_lm.py` 的 `generate()` 里 `seq.append(w)` —— 把刚挑中的词接回前缀，下一轮重新算 105 个概率。抽到 `<EOS>` 就停笔。

### 自测 2（公式手算）：温度与 top-p

模型给四个候选的概率是 `[0.5, 0.3, 0.15, 0.05]`。
（1）T=1.0 时 top-p=0.8 留几个？留下谁？
（2）T=2.0 时 top-k=2 留下谁？第一名概率变成多少？（用 exp/近似算，保留 3 位小数）

**答**：
（1）累计：0.5 → 0.8（正好 0.8，≥ 0.8 停），所以留 **2 个**（候选 0、1），重新归一化后是 `[0.625, 0.375, 0, 0]`。
（2）T=2.0 时先开平方：`[0.7071, 0.5477, 0.3873, 0.2236]`，归一化后 `[0.3790, 0.2936, 0.2076, 0.1198]`；top-k=2 留候选 0、1，原来合计 0.6726，重新归一化：候选 0 = 0.3790/0.6726 = **0.5635**，候选 1 = 0.4365。（注意：温度把第一名从 0.5 降到 0.3790，top-k 砍完又把它抬回 0.5635。）

### 自测 3（概念 vs 误用）：PPL 3.8898 到底在说什么？

下面四种读法哪个对？其余错在哪？
A. 模型准确率 3.89%
B. 模型有 96.11% 的词猜对了
C. 模型每猜一个词，像在约 3.9 个词里犹豫
D. 模型在测试集上的 PPL 是 3.89

**答**：**C 对**。A、B 把「犹豫范围」当成「命中率」；实际下一词 Top-1 命中率是 214/366 = 58.5%，Top-5 是 81.7%。D 错在口径：3.8898 是**训练集** 366 道题的 PPL，不是测试集；留出集上二元模型都从 4.39 掉到 22.99，而且那 16 条留出集本身也太像训练集。

### 自测 4（代码找错）：这段生成代码有 3 处错，找出来

```python
def bad_generate(prefix, space, P, steps=5):
    out = []
    for _ in range(steps):
        probs, _, _ = forward_lm(prefix, space, P)
        c = max(range(V), key=lambda i: probs[i])
        w = inv[c]
        out.append(w)                 # 错 ①
        if w == EOS:
            continue                  # 错 ②
        prefix = prefix               # 错 ③
    return out
```

**答**：
- 错 ①：先 `out.append(w)` 再判断 `<EOS>`，会把 `<EOS>` 也塞进结果；应先判断 `if w == D.EOS: break`，确认不是 `<EOS>` 再 append。
- 错 ②：抽到 `<EOS>` 应该 `break` 停笔，`continue` 只是跳过拼接、循环还会用旧前缀再跑 5 次。
- 错 ③：`prefix = prefix` 等于没接回前缀 —— 自回归断了，每一轮都在同一个起点重抽，写出来的不是句子。正确写法 `prefix = prefix + [w]`（或 `seq.append(w)`，注意别直接 `prefix.append(w)` 改到调用者的列表）。
- 另外，函数里用到 `forward_lm` / `V` / `inv` / `EOS`，直接跑还会 `NameError`，要像 `day27_lm.py` 那样导入或定义好。修正版就是 `day27_lm.py` 里的 `generate()`：`if w == D.EOS: break; out.append(w); seq.append(w)`。

### 自测 5（报错排查）：运行 `python day27_sample.py` 报 `ZeroDivisionError: float division by zero`

小明把代码改成 `L.generate(["退款"], space, P, strategy="temp", temp=0, seed=1)`，结果报 `ZeroDivisionError`。请回答：
（1）哪一行出的错？（2）为什么 `strategy="greedy"` 不报错？（3）想「几乎只要第一名」应该怎么改？

**答**：
（1）`pick_next` 的温度分支 `q = [max(v, 1e-300) ** (1.0 / temp) for v in q]`，`1.0 / 0` 触发除零。
（2）贪心分支直接 `max`，根本不走温度计算，也不需要 `rng`。
（3）用 `strategy="greedy"`；或 `temp=0.01`（极小但大于 0），不要写 0。

### 自测 6（报错排查）：为什么生成结果和「空开头」一模一样？

小红写 `L.generate(["今天", "天气", "真好"], space, P, max_new=12, strategy="greedy")`，输出「价格实惠质量不错」，和她不传前缀时一模一样。程序没报错，为什么？

**答**：「今天」「天气」「真好」都不在 103 词表里（OOV）。`prefix_vecs` 把它们全过滤掉后返回空列表，兜底成 1 个全 0 向量，等价于空前缀（`<BOS>`）；所以模型算出来的 105 个概率和空开头完全相同（最大差 0.00e+00），贪心自然输出同一条「价格实惠质量不错」。修法：生成前先检查前缀词是否都在 `idx` 里，不在就提示用户，而不是静默丢弃。

---

## 十五、今日作业（3 题，附答案）

### 作业 1：拧温度旋钮（必做）

用存档 `语言模型27.json`，前缀「退款」，种子 1 / 2 / 3，分别用 `temp=0.3` 和 `temp=1.5` 各生成 3 条（`max_new=12`）。记录：
（1）两种温度下 Top1 还是「什么时候」吗？它的概率从 0.5154 变成多少？
（2）6 条输出分别是什么？

**答案（已实跑）**：
- T=0.3：Top1 仍是「什么时候」，概率 **0.9532**；种子 1/2/3 → 什么时候到账 ｜ 有点很甜 ｜ 什么时候到账；
- T=1.5：Top1 仍是「什么时候」，概率 **0.2972**；种子 1/2/3 → 什么时候新鲜菜市场便宜 ｜ 退钱 ｜ 什么时候到账；
- 排名没变（温度不改排序），只改集中度；T=1.5 开始出现发散续写。

### 作业 2：治复读（必做）

用 `L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False)` 让贪心「不许停笔」写 24 个词：
（1）数一数最长连续重复同一个词多少次？是哪个词？
（2）加上 `forbid_repeat=True` 再跑，24 个词里有几个不同的词？句子通顺吗？

**答案（已实跑）**：
（1）最长连续重复 **8 次**（「便宜」×8；前面「理赔」也连续出现了 6 次）；
（2）`forbid_repeat=True` 后 24 个词全不重复（24/24），但句子是「价格实惠质量不错理赔通知到货提前果子补发便宜还买太薄团长提早拍照很乱门口没人几点货堆分量下次菜市场」—— 不复读但乱，硬规则治标不治本。

### 作业 3：手算困惑度（必做）

模型给三个正确词的概率是 `0.8 / 0.4 / 0.2`。请用两种方法算 PPL：
（1）交叉熵路线：先算三步 `−ln p`，取平均，再 `exp`；
（2）几何平均路线：三个概率相乘开立方根，再取倒数。
（3）如果 PPL = 2.5，白话怎么解释？

**答案（已实跑）**：
（1）`−ln(0.8)=0.223144`，`−ln(0.4)=0.916291`，`−ln(0.2)=1.609438`；平均 = **0.916291**；`exp(0.916291) = 2.500000`；
（2）`0.8×0.4×0.2 = 0.064`，立方根 = **0.4**，倒数 = **2.5**；
（3）模型每猜一个词，像在约 2.5 个词里犹豫（PPL 越低越有把握，1 是神仙，105 是瞎猜）。

### 作业答案复核脚本：`code/_hw27_check.py`

```python
# -*- coding: utf-8 -*-
"""
_hw27_check.py —— 第 27 课三道作业的答案复核（直接跑，不改任何文件）

作业 1：温度 0.3 / 1.5，前缀「退款」，种子 1/2/3，各生成 3 条 + 首步第一名概率
作业 2：forbid_repeat 让贪心写 24 词；数不复读版最长连续重复了几次
作业 3：手算三个正确词概率 0.8 / 0.4 / 0.2 的困惑度

运行：python _hw27_check.py
"""
import math
import os

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def line(ch="=", n=74):
    print(ch * n)


line()
print("作业 1：温度 0.3 vs 1.5（前缀「退款」，种子 1/2/3）")
line()
print()
p_ref, _, _ = L.forward_lm(["退款"], space, P)
o = sorted(range(L.V), key=lambda c: -p_ref[c])
print("  原始 Top1「%s」= %.4f" % (inv[o[0]], p_ref[o[0]]))
for T in (0.3, 1.5):
    q = [v ** (1.0 / T) for v in p_ref]
    s = sum(q)
    q = [v / s for v in q]
    print()
    print("  T=%.1f：Top1 仍是「%s」，概率变成 %.4f" % (T, inv[o[0]], q[o[0]]))
    print("          Top5 概率：%s" % "  ".join("%s %.4f" % (inv[c], q[c]) for c in o[:5]))
    outs = ["".join(L.generate(["退款"], space, P, max_new=12, strategy="temp", temp=T, seed=s))
            for s in (1, 2, 3)]
    print("          种子 1 → %s" % outs[0])
    print("          种子 2 → %s" % outs[1])
    print("          种子 3 → %s" % outs[2])
print()
print("  答案要点：排名没变（温度不改排序），只改集中度 —— T=0.3 时 Top1 从 0.5154 升到 0.9532，")
print("            T=1.5 时降到 0.2972，所以 T=0.3 的三条里两条还是「什么时候到账」，")
print("            T=1.5 开始出现「什么时候新鲜菜市场便宜」这种发散续写。")
print()

line()
print("作业 2：forbid_repeat 让贪心不复读")
line()
print()
loop = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False)
run = best = 1
for i in range(1, len(loop)):
    run = run + 1 if loop[i] == loop[i - 1] else 1
    best = max(best, run)
print("  不禁止重复（24 词）：")
print("    %s" % "".join(loop))
print("    最长连续重复同一个词：%d 次（「便宜」×%d）" % (best, best))
fix = L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False, forbid_repeat=True)
print("  禁止重复（24 词）：")
print("    %s" % "".join(fix))
print("    不同词个数：%d / %d" % (len(set(fix)), len(fix)))
print()
print("  答案要点：硬禁止重复能消灭复读，但只是把「循环」换成「随机游走」，句子仍然不通顺；")
print("            真正治复读要靠训练数据 + repetition penalty（降已出现词的概率，不是一刀切清零）。")
print()

line()
print("作业 3：手算 PPL（三个正确词概率 0.8 / 0.4 / 0.2）")
line()
print()
ps = [0.8, 0.4, 0.2]
for i, p in enumerate(ps):
    print("  第 %d 步：−ln(%.1f) = %.6f" % (i + 1, p, -math.log(p)))
ce = -sum(math.log(p) for p in ps) / 3
gm = (ps[0] * ps[1] * ps[2]) ** (1.0 / 3.0)
print("  交叉熵 = %.6f" % ce)
print("  几何平均 = %.6f，倒数 = %.6f" % (gm, 1.0 / gm))
print("  exp(交叉熵) = %.6f" % math.exp(ce))
print("  答案：PPL = 2.5（交叉熵 = ln 2.5 = 0.916291）")
print()
print("  用程序核对：%.6f" % D.ppl_from_logprobs([math.log(p) for p in ps])[0])
```

### 真实运行输出

```text
==========================================================================
作业 1：温度 0.3 vs 1.5（前缀「退款」，种子 1/2/3）
==========================================================================

  原始 Top1「什么时候」= 0.5154

  T=0.3：Top1 仍是「什么时候」，概率变成 0.9532
          Top5 概率：什么时候 0.9532  没动静 0.0438  有点 0.0026  新鲜 0.0002  一斤 0.0001
          种子 1 → 什么时候到账
          种子 2 → 有点很甜
          种子 3 → 什么时候到账

  T=1.5：Top1 仍是「什么时候」，概率变成 0.2972
          Top5 概率：什么时候 0.2972  没动静 0.1605  有点 0.0911  新鲜 0.0559  一斤 0.0499
          种子 1 → 什么时候新鲜菜市场便宜
          种子 2 → 退钱
          种子 3 → 什么时候到账

  答案要点：排名没变（温度不改排序），只改集中度 —— T=0.3 时 Top1 从 0.5154 升到 0.9532，
            T=1.5 时降到 0.2972，所以 T=0.3 的三条里两条还是「什么时候到账」，
            T=1.5 开始出现「什么时候新鲜菜市场便宜」这种发散续写。

==========================================================================
作业 2：forbid_repeat 让贪心不复读
==========================================================================

  不禁止重复（24 词）：
    价格实惠质量不错理赔理赔通知到货提前理赔理赔理赔理赔果子理赔理赔便宜便宜便宜便宜便宜便宜便宜便宜
    最长连续重复同一个词：8 次（「便宜」×8）
  禁止重复（24 词）：
    价格实惠质量不错理赔通知到货提前果子补发便宜还买太薄团长提早拍照很乱门口没人几点货堆分量下次菜市场
    不同词个数：24 / 24

  答案要点：硬禁止重复能消灭复读，但只是把「循环」换成「随机游走」，句子仍然不通顺；
            真正治复读要靠训练数据 + repetition penalty（降已出现词的概率，不是一刀切清零）。

==========================================================================
作业 3：手算 PPL（三个正确词概率 0.8 / 0.4 / 0.2）
==========================================================================

  第 1 步：−ln(0.8) = 0.223144
  第 2 步：−ln(0.4) = 0.916291
  第 3 步：−ln(0.2) = 1.609438
  交叉熵 = 0.916291
  几何平均 = 0.400000，倒数 = 2.500000
  exp(交叉熵) = 2.500000
  答案：PPL = 2.5（交叉熵 = ln 2.5 = 0.916291）

  用程序核对：2.500000
```

---

## 十六、本课小结

### 16.1 十个必须记住的点

1. **语言模型 = 分类器换个头**：同一个 Transformer block，2 个出口判好评/差评，105 个出口猜下一个词；总参数 4937 = block 3152 + 词表头 1785。
2. **自回归**：每一步的输出接回输入，再算下一步；`seq.append(w)` 那一行就是全部秘密；抽到 `<EOS>` 停笔。
3. **末位收口 > 平均收口**：生成任务里位置信息要紧，平均会把位置编码抵消；实测 3.8898 vs 4.4068。
4. **`dlogits = p − y`**：softmax + 交叉熵的梯度，出口从 2 个变 105 个形式不变；Σ(p−y) 恒为 0。
5. **梯度校验是唯一保险**：新加词表头必须用中心差分对一遍，本课最大相对误差 1.54e-10；还要挑多词前缀、挑非零梯度位置。
6. **贪心**：最稳、确定、可复现，但容易复读；`forbid_repeat` 只是硬规则，治标不治本。
7. **温度**：不改排名，只改集中度；`p^(1/T)` 归一化 ≡ `softmax(logits/T)`；T<1 更尖、T>1 更平。
8. **top-k 与 top-p**：都要「砍完重新归一化」；top-k 留几个是死数字，top-p 按累计概率留、候选数自动伸缩；top-p 0.9 在「退款」上留 6 个（前 5 累计 0.8850 < 0.9 ≤ 前 6 累计 0.9188）。
9. **困惑度**：PPL = exp(平均交叉熵) = 1/几何平均概率；PPL 3.89 = 像在 3.9 个词里犹豫，不是准确率；短句单句 PPL 容易爆炸。
10. **公平比较**：二元模型 alpha=1 是 42.58，调到 0.01 是 4.51，Transformer 只赢 13.7%；留出集反而更低是因为模板换词语料（66.2% 两词搭配重合），不是泛化好。

### 16.2 本课产出清单

| 文件 | 作用 | 关键数字 |
|---|---|---|
| `code/day27_data.py` | 语料、105 出口、366 道填空题、三条基线 | 基线 PPL 105 / 58.2874 / 42.5831 |
| `code/day27_lm.py` | 词表头前向、反向、四种采样、自回归、训练 | 4937 参数；梯度长度 10.671472 |
| `code/day27_grad.py` | 中心差分梯度校验 + 两个手滑版 | 最大相对误差 1.54e-10 |
| `code/day27_train.py` | 训练 30 轮并存档 | 损失 5.6495→1.5233；PPL 3.8898；耗时约 32 秒 |
| `code/day27_sample.py` | 四种采样策略同台对比 + 一步一看 | 贪心「退款」→ 什么时候到账 |
| `code/day27_handcalc.py` | 温度 / top-k / top-p / 困惑度手算 | T=1 概率 0.6439/0.2369/0.0871/0.0321；PPL 4.0 |
| `code/day27_ppl.py` | 困惑度、公平对比、逐句、留出集、Top-1/5 | 3.8898；Top-1 58.5%；留出集 3.7409 |
| `code/day27_tune.py` | 五个旋钮逐个拧 | 末位 3.89 vs 平均 4.41；全参 3.89 vs 冻结 10.63 |
| `code/day27_report.py` | 生成 `文本生成报告.md` | 67 行，2598 字符 |
| `code/day27_errors.py` | 七个坑 + 报错演示 | 4 个静默坑 + 3 个抛异常 |
| `code/day27_check.py` | 54 项自检 | 54 项全通过 |
| `code/_hw27_check.py` | 三道作业复核 | T=0.3 Top1 0.9532；T=1.5 0.2972；重复 8 次；PPL 2.5 |
| `code/语言模型27.json` | 训好的 4937 个参数存档 | 104720 字节 |
| `code/文本生成报告.md` | 本课实验报告 | 六条结论 |

### 16.3 下一站

第 26 课我们让 3186 个参数「学会判卷」，第 27 课让 4937 个参数「学会猜下一个词、自己写字」。
到这里，NLP 入门的核心循环走完了一圈：**分词 → 词袋 → 朴素贝叶斯 → TextRank → 聚类 → 语义向量/RAG → 词向量 → 注意力 → Transformer → 训练 → 生成**。

下一站（第 28 课）：**NLP 入门⑫ 从零到一问一答：把生成模型接成一个小助手（对话/指令微调入门）**——
现在模型只会「接话」，不会「听话」：给它「退款」它会接「什么时候到账」，但你问「退款多久到账？」它不会回答。
下一步要讲：① 指令微调（instruction tuning）：把「问题 → 回答」也拆成填空题，让模型学会「看到问题就答」；② 提示词模板与对话格式；③ 怎么评一个问答模型（命中率 / 人工看 / 留出集）；
继续复用本课的 `day27_lm.py` 与 `day27_data.py`，不用推倒重来。

> 记住：**先有「会接话」的底座，再教它「听话」**。这就是 GPT 从「预训练」到「指令微调」的两步走。

---

## 十七、学习检查清单（待回填）

- [ ] 第 27 课作业 1 是否完成（T=0.3 Top1 0.9532 / T=1.5 Top1 0.2972，是否理解「温度不改排名只改集中度」）
- [ ] 作业 2 是否完成（不复读最长连续 8 次「便宜」；forbid_repeat 后 24/24 不重复但乱）
- [ ] 作业 3 是否完成（两种算法都得 PPL = 2.5；白话是「像在 2.5 个词里犹豫」）
- [ ] 「语言模型 = 分类器换个头」能否说清（2 出口 vs 105 出口；4937 = 3152 + 1785）
- [ ] 「自回归 = 把刚写的词接回前缀」能否在代码里指出是哪一行（`seq.append(w)`）
- [ ] 「末位收口 vs 平均收口」为什么生成要用末位（第 25 课平均抵消位置编码；3.8898 vs 4.4068）
- [ ] 「dlogits = p − y」能否写出来，是否知道 105 个分量加起来 = 0
- [ ] 梯度校验为什么要用多词前缀、挑梯度最大那格（1 词时 LN 梯度为 0）
- [ ] 贪心为什么会复读，`forbid_repeat` 为什么治标不治本
- [ ] 温度公式 `p^(1/T)` 与 `softmax(logits/T)` 是否知道等价
- [ ] top-k 与 top-p 都要「砍完重新归一化」是否记住
- [ ] top-p=0.9 在「退款」上留 6 个的原因（0.8850 < 0.9 ≤ 0.9188）是否看懂
- [ ] 困惑度两条公式（exp(平均交叉熵) = 1/几何平均）能否各算一遍
- [ ] 「PPL 3.89 不是准确率 3.89%」是否记住（Top-1 58.5%，Top-5 81.7%）
- [ ] 「公平对手」：二元 alpha=1 的 42.58 vs alpha=0.01 的 4.51，Transformer 只赢 13.7%
- [ ] 「留出集反而更低」的原因（模板换词、66.2% 两词搭配重合、16 条太少）是否理解
- [ ] 四个静默坑（贪心复读 / 断链 / OOV 变空开头 / PPL 当准确率）是否都能复述
- [ ] 三个抛异常的坑（temp=0 → ZeroDivisionError；exp 太大 → OverflowError；log(0) → ValueError）是否知道改法
- [ ] 是否亲手跑过 `python day27_train.py` 并看到 `语言模型27.json` 被写出
- [ ] 是否打开过 `code/文本生成报告.md` 看过完整实验单