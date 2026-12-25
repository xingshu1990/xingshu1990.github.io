---
title: "第29课｜从「一问一答」到「接着聊」：多轮对话与上下文管理"
url: "/py-tech-stack/29/"
slug: "29"
date: 2026-12-16T00:00:07+08:00
description: "本课定位：NLP 入门⑬。第 28 课的问答模型只会单轮：问一句、答一句，答完就忘。这一课不改模型结构（Transformer block 3152 个参数一字未动），只补三样东西：把历史拼进模板、给历史设预算、用三把尺…"
categories:
  - Python技术栈
tags:
  - 多轮对话
  - 上下文管理
  - Python技术栈
lesson: 29
---

<!-- evidence-json-note -->
> **关于文中的 JSON 文件名说明**：文中出现的 `多轮模型29.json`、`问答模型28.json` 这类「中文实验名 + 课号 + `.json`」文件（如「二分46.json」即本课[第 46 课](/py-tech-stack/46-git-advanced/)二分查找实验的记录文件），是课程配套脚本在作者电脑上实跑时自动保存的**运行结果记录快照**，正文里的实测输出数字就摘录自这些记录，用来保证结果可核对。
>
> 这些 `.json` 是本地运行产物，**博客里不提供单独下载，阅读时也不需要去找它**。你直接看正文里的实测输出，并运行文中贴出的 Python 代码，就会在自己电脑上自动生成同名 JSON 文件。

> 本课定位：[NLP](/py-tech-stack/32-nlp/) 入门⑬。[第 28 课](/py-tech-stack/28/)的问答模型只会单轮：问一句、答一句，答完就忘。这一课**不改模型结构**（[Transformer](/py-tech-stack/25-transformer/) block 3152 个参数一字未动），只补三样东西：把历史拼进模板、给历史设预算、用三把尺子评多轮。
> 一句话记住：**模型本身没有记忆，所谓「记得上一句」，是每一轮都把前几轮按模板重新喂一遍；上下文管理的全部工作就是「存好、拼对、砍准」。**

---

## 一、生活化引入：团购群里的「那土豆呢？」

**场景 1：团购群里的追问。**
团长在群里发了个价目表。邻居问：

- 第 1 句：「番茄多少钱一斤？」→「番茄五元一斤」
- 第 2 句：「那土豆呢？」→「三斤十元」
- 第 3 句：「那苹果呢？」→「六元一斤」

注意第 2 句「那土豆呢」——这句话里**根本没有「多少钱一斤」五个字**。人能听懂，是因为脑子里还挂着上一句。换成只会单轮问答的机器人，它看到「那土豆呢」只会一脸茫然：**土豆怎么了？多少钱？新不新鲜？什么时候送？**

**场景 2：理发店和面馆的「老样子」。**
常客进门说一句「老样子」，理发师不用问就知道是几号推子；面馆老板听「跟刚才一样」就知道是二两牛肉面。这两个词在语言学里各有一个名字：

- 「老样子」「那土豆呢」——**省略**（ellipsis）：该说的词没说出来，靠上文补。
- 「它」「那」「一样」——**指代**（pronoun / reference）：用一个短词指向前面说过的东西。

**场景 3：传话游戏。**
一排人传话，每传一个人，前面的话就要被复述一遍，越传越走样。我们的模型比传话游戏还惨：**它连上一棒的话都记不住**。每一次开口，都像是刚被叫醒。

所以「让模型记住上下文」的真实做法一点也不神秘：**在每一轮开口之前，把前面几轮的问答原样抄一遍，连当前这句一起递过去。** 就像考试时允许带一张「前情提要」的小抄——小抄不是模型自己记的，是你每道题前重新递给它的。

**先翻译四个最容易吓人的术语：**

| 术语 | 英文 | 读音提示 | 大白话 |
|---|---|---|---|
| 轮 | turn | 特恩 | 一问一答算一轮 |
| 会话 | session | 塞申 | 一次完整的聊天，从「你好」到「再见」 |
| 历史 | history | 黑斯吹 | 这次会话里前面所有轮次，按顺序存成一个列表 |
| 上下文 | context | 康泰克斯特 | 这一轮喂给模型的全部内容 = 历史 + 当前问题 + 分隔符 |
| 模板 | template | 坦普雷特 | 把词排成固定格式的「填空纸」：`<Q> 问 <A> 答 <EOS>` |
| 词元 | token | 偷肯 | 模型眼里的一小块文本，本课里 1 个词 = 1 个 token，`<Q>` `<A>` `<EOS>` 也各算 1 个 |
| 截断 | truncate | 创K特 | 历史太长时砍掉一部分 |
| 预算 | budget | 巴吉特 | 给历史定一个 token 上限，超了就按规则丢 |
| 追问 | follow-up | 法罗阿普 | 第 2 轮及以后的问句，必须靠历史才答得对 |
| 灾难性遗忘 | catastrophic forgetting | 卡塔斯特罗菲克 佛盖廷 | 学了新本事，把旧本事忘了 |
| 词表外 | OOV（out of vocabulary） | 欧维维 | 词表里没有这个词，模型不认识 |
| 数据泄漏 | leakage | 利基奇 | 考试题混进了复习资料，分数虚高 |

**本课要亲手推翻的四个常见误解：**

1. 「模型答完上一句，自然就记得了。」——错。它没有任何记忆，不喂历史就等于失忆。
2. 「历史给得越多越好。」——错。实测塞 1 轮无关历史，4/4 变 0/4；`last1` 砍掉 1/3 历史，逐轮分数不变但整段从 1/4 掉到 0/4。
3. 「历史太长就按字数从前面砍一刀。」——错。会把某一轮拦腰砍断，剩下的开头是「地址 `<EOS>`」，模板直接坏掉。
4. 「追问答对 8/12，就是多轮能力 66.7%。」——只报逐轮是报喜不报忧。同一份答案，整段全对只有 1/4 = 25%。

---

## 二、上一课留下的缺口：一问一答，转头就忘

先复习第 28 课的成果：一个 132 个出口的问答模型，5396 个参数 = Transformer block 3152 + 词表头 2244。模板是单轮的：

```text
<Q> 退款 多久 到账 <A> 三个 工作日 内 原路 退回 <EOS>
```

它在第 28 课的留出集上整句命中 4/10。现在拿它来应付多轮对话，会遇到**三个硬伤**：

| 硬伤 | 具体表现 | 后果 |
|---|---|---|
| ① 词表缺字 | 132 个词里没有「那」「呢」 | 追问句一进来就被静默丢掉两个字 |
| ② 没见过多轮模板 | 训练时只见过「一段前缀接一个 `<A>`」 | 前面挂着几轮历史的长模板它没见过 |
| ③ 没有存历史的地方 | 代码里根本没有 `history` 这个[变量](/py-tech-stack/01/) | 上一句说完就忘 |

**最小可验证闭环是什么？**

> 一句话：**一段 2 轮对话、第 2 轮能答对**——第 1 轮「番茄多少钱一斤 → 番茄五元一斤」，第 2 轮只问「那土豆呢」，模型能答出「三斤十元」。这一条通了，多轮就算立住了；不通，后面所有实验都没有意义。

注意「那土豆呢」里没有「多少钱」，模型要答对「三斤十元」，只能靠前面那轮历史。这就是最小闭环的验证点：**把历史清空，它必错；把历史放回去，它对——这才证明它真的在用上下文。**

### 构建顺序路线表

| 步 | 解决什么 | 新增内容 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 0 | 先证明上一课的模型真的不会 | `day29_baseline.py`：拿第 28 课存档直接跑多轮留出集 | 带历史 4/12、第 1 轮 4/4、追问几乎全崩 | 3 分钟 |
| 1 | 原料：对话从哪来、新词怎么补 | `day29_dialog.py`：12 段训练 + 4 段留出、词表 132→134、170 道填空题 | 134 词、170 道（不掩码 644）、混合 407 道 | 10 分钟 |
| 2 | 历史怎么存、怎么拼、怎么砍 | `day29_context.py`：`Turn`、六种策略、长对话 8 轮 | 8 轮 80 token、硬切出「地址 `<EOS>`」 | 8 分钟 |
| 3 | 模型长什么样 | `day29_lm.py`：5430 参数、热启动、`generate_answer` | 热启动未训答「那土豆呢」→ 空；前缀 14 token | 10 分钟 |
| 4 | 把它训出来 | `day29_train.py`：407 题 × 60 轮，混合语料 | 损失 1.7038→0.0682；留出逐轮 8/12、整段 1/4 | 15 分钟（实跑约 5 分钟） |
| 5 | 多轮怎么评 | `day29_eval.py`：三把尺子、八种策略、错误累积 | full 追问 4/8 vs 不带 2/8；budget=10 逐轮 9/12 | 10 分钟 |
| 6 | 数学补课 | `day29_handcalc.py`：token 计数、连乘、p^n、预算、n² | E02 整段概率 0.171970、PPL 1.1736 | 8 分钟 |
| 7 | 什么真的有用 | `day29_tune.py`：无关历史、学习率、语料配比 | 4/4→0/4；只训多轮单轮 2/10 | 8 分钟 |
| 8 | 八个坑 | `day29_errors.py`：串台、硬切、丢答案、滚雪球、OOV… | 硬切回答为空；漏 `<EOS>` 答成复读 | 8 分钟 |
| 9 | 自检与报告 | `day29_check.py`（54 项）+ `day29_report.py` | 54/54 全通过、报告 74 行 | 6 分钟 |

---

## 三、本课新增的数学与英语小抄

### 3.1 十二个英语词

| 单词 | 读音提示 | 意思 | 在本课代码里对应什么 |
|---|---|---|---|
| turn | 特恩 | 一轮 | `Turn(q, a)`，一问一答 |
| session | 塞申 | 一段会话 | `{"id": "S01", "turns": [...]}` |
| history | 黑斯吹 | 历史 | `kept = manage_history(hist)` |
| context | 康泰克斯特 | 上下文（喂进去的全部） | `encode_turn(history, q)` 的输出 |
| prefix | 普瑞菲克斯 | 前缀 | 模型看到的那串 token，答案之前的全部 |
| mask | 马斯克 | 遮住 | `mask_question=True`：只给当前轮答案出题 |
| policy | 泡乐西 | 策略 | `full / last / no_history / questions_only / budget` |
| budget | 巴吉特 | 预算 | 历史最多允许多少 token |
| truncate | 创K特 | 截断 | `manage_history(..., policy="budget")` |
| follow-up | 法罗阿普 | 追问 | 第 2 轮起的问题，`turn >= 2` |
| warm start | 沃姆 斯塔特 | 热启动 | 从第 28 课存档接着训，不重新初始化 |
| catastrophic forgetting | 卡塔斯特罗菲克 佛盖廷 | 灾难性遗忘 | 只训多轮 → 单轮留出 4/10 掉到 2/10 |

### 3.2 六个公式（后面每一步都用得上）

**公式 1：一轮占多少 token**

```text
一轮的 token 数 = 问题词数 + 答案词数 + 3（<Q>、<A>、<EOS> 各 1 个）
当前这一问的前缀 = 前面所有轮 + 当前问题词数 + 2（<Q>、<A>）
```

例：E01 第 1 轮「土豆 多少钱」（2 词）→「土豆 三斤 十元」（3 词）：本轮 = 2 + 3 + 3 = 8 token；前缀 = 0 + 2 + 2 = 4 token。第 2 轮「那 苹果 呢」（3 词）：前缀 = 历史 8 + 3 + 2 = 13 token。

**公式 2：多轮的概率是「条件概率连乘」（链式法则）**

两轮都答对的概率，等于第 1 轮答对 × 在第 1 轮已经答对的前提下第 2 轮也答对：

```text
P(第1轮, 第2轮) = P(第1轮) × P(第2轮 | 第1轮)
```

而每一轮又是一个词一个词猜出来的，所以每一轮的概率 = 这一轮每个答案词（含 `<EOS>`）概率连乘：

```text
P(整段) = ∏（每一轮） ∏（该轮每个答案词） P(这个词 | 它前面的一切)
```

**公式 3：逐轮命中率 p 换算整段命中率**

如果每轮独立、答对概率都是 p，n 轮全对 = p 的 n 次方：

| 每轮 p | 1 轮 | 2 轮 | 3 轮 | 4 轮 |
|---|---|---|---|---|
| 0.9 | 0.9000 | 0.8100 | 0.7290 | 0.6561 |
| 0.8 | 0.8000 | 0.6400 | 0.5120 | 0.4096 |
| 0.7 | 0.7000 | 0.4900 | 0.3430 | 0.2401 |
| 0.5 | 0.5000 | 0.2500 | 0.1250 | 0.0625 |

本课留出集逐轮 8/12 = 66.7%，(8/12)³ ≈ 29.6%，实测整段 1/4 = 25.0% —— 对得上。**整段命中低不是模型突然变差，是尺子更严。**

**公式 4：交叉熵与困惑度（第 27、28 课学过，这里再用一次）**

```text
交叉熵 CE = −ln(P)     困惑度 PPL = exp(CE) = 1 ÷ P
平均交叉熵 = CE 合计 ÷ 目标个数      PPL = exp(平均交叉熵)
```

例：E02 整段 11 个目标，CE 合计 1.760435 → 整段概率 e^(−1.760435) = 0.171970；平均 CE 0.160040 → PPL = e^0.160040 = 1.1736。**PPL 1.17 的意思是「模型平均每一步的犹豫程度，相当于在 1.17 个候选词里挑」**——越接近 1 越确定。

**公式 5：自注意力的计算量随 token 数平方增长**

每个词都要和每个词打一次分：n 个词 → n × n 对。10 词 100 对，85 词 7225 对（72 倍），1000 词 100 万对（10000 倍）。所以历史不是想留多少留多少——**不是模型记不住，是算不起。**

**公式 6：按预算丢整轮（贪心）**

```text
当 历史总 token > 预算：
    丢掉最旧的一整轮
```

8 轮长对话每轮 [9, 9, 9, 10, 11, 10, 12, 10] token，合计 80。预算 32 时：71 → 62 → 53 → 43 → 32，丢 5 轮，剩 3 轮刚好 32 token。

---

## 四、第 0 步：先让上一课的模型「出丑」

**这一步解决什么问题：** 先别急着写新代码。拿第 28 课的存档 `问答模型28.json` 直接去跑第 29 课的多轮留出集，亲眼看到它坏在哪——不看到失败，后面每一步都不知道在修什么。

**新增或改动了什么：** 只新增一个 `day29_baseline.py`，它只做三件事：① 对比两套词表，找出缺的字；② 用第 28 课的 `forward` 跑 4 段留出对话（带历史 / 不带历史）；③ 把它「真正看到的前缀」打印出来。不训练、不改模型。

**验证点是什么：** 带历史 4/12、不带历史 5/12、第 1 轮 4/4；E01 第 2 轮答「（空）」；「那」「呢」在喂进去时被静默吞掉。

### 4.1 完整可运行代码：`code/day29_baseline.py`

```python
# -*- coding: utf-8 -*-
"""
day29_baseline.py —— 先看「第 28 课单轮模型」碰上多轮对话会怎样

它有三个硬伤：
  ① 词表里没有「那」「呢」→ 追问句一进来就被静默丢掉两个字
  ② 训练时只见过 <Q> 问 <A> 答 <EOS>，没见过「前面还有几轮」的长模板
  ③ 没有 history 这个东西，上一句说完就忘

本脚本拿第 28 课存档 问答模型28.json 直接去跑第 29 课的留出对话，
看它「带历史」和「不带历史」各对几轮，并把它看到的词打印出来。

运行：python day29_baseline.py
"""
import os

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space28 = Q28.build_space()
P28 = L28.load_params(CKPT28)
_p28, w28, idx28, inv28 = Q28.load_qa()
te = D.split_sessions("test")

# ============================================================
line()
print("一、词表对不上：第 28 课 132 个词，没有「那」「呢」")
line()
print()
new_missing = [w for w in D.NEW_WORDS if w not in idx28]
print("  第 28 课词表 %d 个；第 29 课新增的 %s 里，缺失：%s" % (len(w28), D.NEW_WORDS, new_missing))
follow = [r for r in D.session_turns(te) if r["turn"] >= 2]
oov_turns = [r for r in follow if any(w not in idx28 for w in r["q"])]
print("  留出对话的追问 %d 轮里，含词表外词的：%d 轮" % (len(follow), len(oov_turns)))
print("  例：%s → 第 28 课模型真正看到的只有 %s"
      % (" ".join(D.toks("那/苹果/呢")),
         [w for w in D.toks("那/苹果/呢") if w in space28]))
print()


# ============================================================
# 用第 28 课的模型跑任意前缀（它的 forward 只认 132 个出口）
# ============================================================
def generate28(prefix, max_new=10):
    """按第 28 课的 forward 贪心生成；词表外词会在 forward 里被静默跳过"""
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, _ = L28.forward(seq, space28, P28)
        c = max(range(len(probs)), key=lambda i: probs[i])
        w = inv28[c]
        if w == Q28.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


def eval28(policy="full"):
    ok, total, rows = 0, 0, []
    for s in te:
        hist = []
        for t, turn in enumerate(s["turns"], 1):
            kept = C.manage_history(hist, policy=policy)
            pref = D.encode_turn(kept, turn["q"])
            pred = generate28(pref)
            good = (pred == turn["a"])
            ok += good
            total += 1
            rows.append(dict(sid=s["id"], turn=t, q=turn["q"], gold=turn["a"],
                             pred=pred, exact=good, seen=[w for w in pref if w in space28]))
            hist.append(C.Turn(turn["q"], turn["a"]))
    return ok, total, rows


# ============================================================
line()
print("二、直接拿第 28 课模型跑留出对话（带历史 vs 不带历史）")
line()
print()
ok_full, tot_full, rows_full = eval28("full")
ok_none, tot_none, _ = eval28("no_history")
print("  第 28 课模型 + 带历史模板：%d / %d 轮答对 = %.1f%%"
      % (ok_full, tot_full, 100.0 * ok_full / tot_full))
print("  第 28 课模型 + 不带历史  ：%d / %d 轮答对 = %.1f%%"
      % (ok_none, tot_none, 100.0 * ok_none / tot_none))
print()
print("  逐轮看「带历史」的结果（标准答案 vs 它答的）：")
for r in rows_full:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    print("    %s 第%d轮 %-12s 标准：%-20s 第28课模型：%s"
          % (r["sid"], r["turn"], "".join(r["q"]), " ".join(r["gold"]), ans))
print()
print("  它「看到」的前缀（词表外的字被丢掉）：")
for r in rows_full:
    if r["sid"] == "E01" and r["turn"] == 2:
        print("    原始前缀：%s" % " ".join(D.encode_turn([C.Turn(D.toks("土豆/多少钱"), D.toks("土豆/三斤/十元"))], D.toks("那/苹果/呢"))))
        print("    实际看到：%s" % " ".join(r["seen"]))
print()
first_ok = sum(1 for r in rows_full if r["turn"] == 1 and r["exact"])
first_tot = sum(1 for r in rows_full if r["turn"] == 1)
print("  读法：第 28 课模型答单轮题还行（第 1 轮 %d/%d），一到追问就露馅 ——"
      % (first_ok, first_tot))
print("  它既看不见「那」「呢」，也没学过「前面还有几轮」的模板，更没有地方存上一句。")
print("  这就是第 29 课要补的三件事：扩词表、多轮模板、history 管理。")
```

### 4.2 真实运行输出

```text
==============================================================================
一、词表对不上：第 28 课 132 个词，没有「那」「呢」
==============================================================================

  第 28 课词表 132 个；第 29 课新增的 ['那', '呢'] 里，缺失：['那', '呢']
  留出对话的追问 8 轮里，含词表外词的：6 轮
  例：那 苹果 呢 → 第 28 课模型真正看到的只有 ['苹果']

==============================================================================
二、直接拿第 28 课模型跑留出对话（带历史 vs 不带历史）
==============================================================================

  第 28 课模型 + 带历史模板：4 / 12 轮答对 = 33.3%
  第 28 课模型 + 不带历史  ：5 / 12 轮答对 = 41.7%

  逐轮看「带历史」的结果（标准答案 vs 它答的）：
    E01 第1轮 土豆多少钱        标准：土豆 三斤 十元             第28课模型：土豆 三斤 十元
    E01 第2轮 那苹果呢         标准：六元 一斤                第28课模型：（空）
    E01 第3轮 那番茄呢         标准：五元 一斤                第28课模型：（空）
    E02 第1轮 蔬菜发霉了        标准：拍照 发给 团长 理赔          第28课模型：拍照 发给 团长 理赔
    E02 第2轮 那苹果呢         标准：拍照 理赔                第28课模型：（空）
    E02 第3轮 那土豆呢         标准：拍照 理赔                第28课模型：（空）
    E03 第1轮 什么时候送货       标准：明天 上午 送到 自提点         第28课模型：明天 上午 送到 自提点
    E03 第2轮 那今天呢         标准：今天 晚上 七点 前 送到        第28课模型：小区
    E03 第3轮 几点去自提点取      标准：明天 中午 十二点 后 可以 取     第28课模型：送到
    E04 第1轮 没货了怎么办       标准：可以 补发 或者 退款          第28课模型：可以 补发 或者 退款
    E04 第2轮 那苹果呢         标准：补发 或者 退款             第28课模型：（空）
    E04 第3轮 退款多久到账       标准：三个 工作日 内 原路 退回       第28课模型：（空）

  它「看到」的前缀（词表外的字被丢掉）：
    原始前缀：<Q> 土豆 多少钱 <A> 土豆 三斤 十元 <EOS> <Q> 那 苹果 呢 <A>
    实际看到：<Q> 土豆 多少钱 <A> 土豆 三斤 十元 <EOS> <Q> 苹果 <A>

  读法：第 28 课模型答单轮题还行（第 1 轮 4/4），一到追问就露馅 ——
  它既看不见「那」「呢」，也没学过「前面还有几轮」的模板，更没有地方存上一句。
  这就是第 29 课要补的三件事：扩词表、多轮模板、history 管理。
```

### 4.3 代码拆解：三个硬伤，数字说话

**① 缺字：追问 8 轮里有 6 轮含词表外的词。**

第 28 课词表 132 个词，没有「那」「呢」。代码里 `forward` 有一句 `X = [space[w] for w in prefix if w in space]`——不在词表里的词**不报错，直接当没看见**。所以：

```text
原始前缀：<Q> 土豆 多少钱 <A> 土豆 三斤 十元 <EOS> <Q> 那 苹果 呢 <A>
实际看到：<Q> 土豆 多少钱 <A> 土豆 三斤 十元 <EOS> <Q> 苹果 <A>
```

「那苹果呢」被削成了「苹果」。你问它「那苹果呢」，它听到的是「苹果」——当然答不出「六元 一斤」，直接吐了个空答案（第一个词就选了 `<EOS>`）。

**② 没见过多轮模板。** 第 28 课的模型只学过「一段前缀 + `<A>`」，前面挂着两轮历史的长前缀它一次都没见过。

**③ 没有 history。** 所以第 3 轮 E03「几点去自提点取」被答成「送到」，E01 第 3 轮「那番茄呢」也是空。

**一个反直觉的数字：不带历史（5/12）反而比带历史（4/12）高 1 轮。** 为什么？因为带历史时，模型看到的是它没见过的长模板 + 被削掉字的前缀，越看越乱；不带历史时，它只是把「那苹果呢」当单轮题硬答，偶尔蒙对。**这正说明：把历史硬塞给一个没学过用历史的模型，不但没帮忙，还帮了倒忙。**

### 4.4 小自测

**问：** 为什么 `generate28` 里没有写任何「过滤 OOV」的代码，「那」「呢」却消失了？

**答：** 过滤发生在 `L28.forward` 内部：`X = [space[w] for w in prefix if w in space]`。`generate28` 只是把整串前缀传进去，真正丢字的是 forward 里的 `if w in space`。这种「不报错的丢字」就是本课第一个静默坑——后面第 12 节「坑 5」还会专门再讲一次。

---

## 五、第 1 步：原料仓 —— 12 段对话、134 个词、170 道填空题

**这一步解决什么问题：** 第 0 步看到模型不会接话，缺三样：语料、新词的向量、多轮的出题方式。这一步把「原料」全部备齐，不碰模型一行代码。

**新增或改动了什么：** 新增 `day29_dialog.py`，只加不改：

1. **12 段训练对话 + 4 段留出对话**，每段 2～3 轮。第 28 课的 44 条单轮问答原样保留、不修改。
2. **词表从 132 扩到 134**：老词编号 0～131 一个不动，新词「呢」「那」追加在末尾（132、133）。老编号不变，第 28 课的存档就能直接「热启动」。
3. **新词的向量用「邻居平均」补位**：在训练语料里找「那」「呢」左右各 2 个词范围内的老邻居，把老邻居的 16 维向量平均一下当坐标。只用训练语料统计邻居，留出对话不参与，避免数据泄漏（第 28 课的做法，这里沿用）。
4. **模板与出题**：一段多轮对话按 `<Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS> ...` 铺平；每一轮的「答案词 + `<EOS>`」各出一道填空题，前面所有轮只当前缀（`mask_question=True`）。

**验证点是什么：** 16 段 = 12 + 4；训练 35 轮 / 留出 12 轮；词表 134、老词编号不变、覆盖 0 缺失；多轮填空 170 道（不掩码 644 道）；混合语料 407 道 = 237 + 170。

### 5.1 为什么「那 苹果 呢」是个好考题

同一句「那 苹果 呢」，在不同对话里答案完全不同：

| 对话 | 上一轮在聊什么 | 「那 苹果 呢」的答案 |
|---|---|---|
| S01 价格追问 | 番茄多少钱一斤 → 番茄五元一斤 | 六元 一斤 |
| S02 新鲜度追问 | 蔬菜新鲜吗 → 当天采摘当天送到 | 当天 采摘 当天 送到 |
| S03 坏果理赔 | 苹果压坏了怎么办 → 拍照发给团长理赔 | 拍照 理赔 |
| S04 缺货追问 | 土豆缺货怎么办 → 可以补发或者退款 | 补发 或者 退款 |
| S08 保存追问 | 能放几天 → 放冰箱两天内吃完 | 两天 内 吃完 |

**五个答案、五个不同的话题。** 所以「那 苹果 呢」答什么，完全取决于历史。模型只要学会「看历史」，这五个答案都能答；不看历史，最多蒙对一个。

### 5.2 完整可运行代码：`code/day29_dialog.py`

```python
# -*- coding: utf-8 -*-
"""
day29_dialog.py —— 第 29 课的公共底座（「多轮对话」的原料仓）

第 28 课的模型只会「一问一答」：
    <Q> 退款 多久 到账 <A> 三个 工作日 内 原路 退回 <EOS>   → 停笔，转头就忘

这一课要让它学会「接着上一句聊」：
    第 1 轮：<Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS>
    第 2 轮：<Q> 那 土豆 呢 <A> 土豆 三斤 十元 <EOS>
    ↑ 第 2 轮的问题里根本没有「多少钱」，全靠前面那轮的历史撑着。

统一模板（单轮只是「只有 1 轮的多轮」，完全同一套写法）：
    <Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS> ...
每一轮都用 <EOS> 收尾，历史 = 前面几轮的 <Q> 问 <A> 答 <EOS> 原样拼起来。

本文件只做原料和尺子，不碰模型：
  ① 语料：12 段训练对话 + 4 段留出对话（每段 2～4 轮）
  ② 词表：第 28 课的 132 个 + 2 个新词「那」「呢」= 134 个
  ③ 词向量：老词直接复用第 28 课；新词用「邻居平均」补坐标
  ④ 训练样本：每一轮的「答案词 + <EOS>」各出一道填空题，前面所有轮只当前缀
  ⑤ 尺子：整句命中 / 首词命中 / 词级重合（与第 28 课同一把尺子）

运行：python day29_dialog.py   （体检打印，不写文件）
"""
import random
from collections import Counter

import day28_qa as Q28        # 第 28 课：单轮问答语料、词表、词向量
import day24_data as A24      # 第 24 课：103 个老词的 16 维向量

DIM = 16
SEED = 20261217               # 第 29 课的新种子
Q_TOK = Q28.Q_TOK             # <Q>
A_TOK = Q28.A_TOK             # <A>
EOS = Q28.EOS                 # <EOS>
SPECIAL = Q28.SPECIAL

# 第 29 课新增的两个词：追问必备的「那……呢」
NEW_WORDS = ["那", "呢"]

# ============================================================
# ① 语料：12 段训练对话（每段 2～4 轮）
#    写法：("问题词/用斜杠隔开", "答案词/用斜杠隔开")
#    注意「那 苹果 呢」在不同话题下答案不同 —— 必须看历史才知道问的是什么
# ============================================================
DIALOG_TRAIN = [
    # S01 价格追问：番茄 → 土豆 → 苹果（追问的回答更短：省掉主语）
    ("S01", [
        ("番茄/多少钱/一斤", "番茄/五元/一斤"),
        ("那/土豆/呢", "三斤/十元"),
        ("那/苹果/呢", "六元/一斤"),
    ]),
    # S02 新鲜度追问：蔬菜 → 水果 → 苹果
    ("S02", [
        ("蔬菜/新鲜/吗", "当天/采摘/当天/送到"),
        ("那/水果/呢", "当天/采摘/当天/送到"),
        ("那/苹果/呢", "当天/采摘/当天/送到"),
    ]),
    # S03 坏果理赔追问：苹果 → 番茄 → 蔬菜
    ("S03", [
        ("苹果/压坏/了/怎么办", "拍照/发给/团长/理赔"),
        ("那/番茄/呢", "拍照/理赔"),
        ("那/蔬菜/呢", "拍照/理赔"),
    ]),
    # S04 缺货追问：土豆 → 苹果
    ("S04", [
        ("土豆/缺货/怎么办", "可以/补发/或者/退款"),
        ("那/苹果/呢", "补发/或者/退款"),
    ]),
    # S05 配送时间追问：今天 → 明天
    ("S05", [
        ("什么时候/送货", "明天/上午/送到/自提点"),
        ("那/今天/呢", "今天/晚上/七点/前/送到"),
        ("那/明天/呢", "明天/上午/送到/自提点"),
    ]),
    # S06 取消与改地址
    ("S06", [
        ("怎么/取消/订单", "截单/前/可以/取消"),
        ("那/改/地址/呢", "截单/前/可以/改/地址"),
        ("自提点/在/哪", "小区/东门/超市/门口"),
    ]),
    # S07 退款流程
    ("S07", [
        ("退款/怎么/申请", "打开/订单/点/退款/直接/申请"),
        ("退款/到/哪里/了", "原路/退回/微信/零钱"),
        ("多久/能/到账", "三个/工作日/内/原路/退回"),
    ]),
    # S08 保存与新鲜
    ("S08", [
        ("能/放/几天", "放/冰箱/两天/内/吃完"),
        ("那/苹果/呢", "两天/内/吃完"),
        ("蔬菜/新鲜/吗", "当天/采摘/当天/送到"),
    ]),
    # S09 起送与满减
    ("S09", [
        ("多少/起送", "满/三十/免/运费"),
        ("要/运费/吗", "满/三十/免/运费"),
        ("满减/活动/有/吗", "满/三十/减/五元"),
    ]),
    # S10 问候与找团长
    ("S10", [
        ("你好", "你好/请问/有/什么/可以/帮/您"),
        ("团长/电话", "群/公告/里/有/团长/电话"),
        ("请问/找/谁", "请/联系/团长"),
    ]),
    # S11 话题切换：先问价，再问新鲜度
    ("S11", [
        ("苹果/价格", "苹果/六元/一斤"),
        ("那/番茄/呢", "五元/一斤"),
        ("番茄/新鲜/吗", "当天/采摘/当天/送到"),
    ]),
    # S12 话题切换：先问理赔，再问保存
    ("S12", [
        ("番茄/烂了/怎么办", "拍照/发给/团长/理赔"),
        ("那/土豆/呢", "拍照/理赔"),
        ("能/放/几天", "放/冰箱/两天/内/吃完"),
    ]),
]

# ============================================================
# ② 留出对话：4 段，训练时一个字都不给看
#    重点考「那 苹果 呢 / 那 土豆 呢 / 那 番茄 呢」在历史不同时答案不同
# ============================================================
DIALOG_TEST = [
    # E01 价格追问
    ("E01", [
        ("土豆/多少钱", "土豆/三斤/十元"),
        ("那/苹果/呢", "六元/一斤"),
        ("那/番茄/呢", "五元/一斤"),
    ]),
    # E02 坏果理赔追问
    ("E02", [
        ("蔬菜/发霉/了", "拍照/发给/团长/理赔"),
        ("那/苹果/呢", "拍照/理赔"),
        ("那/土豆/呢", "拍照/理赔"),
    ]),
    # E03 配送时间追问
    ("E03", [
        ("什么时候/送货", "明天/上午/送到/自提点"),
        ("那/今天/呢", "今天/晚上/七点/前/送到"),
        ("几点/去/自提点/取", "明天/中午/十二点/后/可以/取"),
    ]),
    # E04 缺货 + 退款混合
    ("E04", [
        ("没货/了/怎么办", "可以/补发/或者/退款"),
        ("那/苹果/呢", "补发/或者/退款"),
        ("退款/多久/到账", "三个/工作日/内/原路/退回"),
    ]),
]


def toks(s):
    """把 '那/土豆/呢' 切成 ['那', '土豆', '呢']"""
    return [w for w in s.split("/") if w]


def _make_sessions(raw, split):
    out = []
    for sid, turns in raw:
        ts = [{"q": toks(q), "a": toks(a)} for q, a in turns]
        out.append({"id": sid, "split": split, "turns": ts})
    return out


_CACHE = {}


# ============================================================
# ③ 词表：第 28 课的 132 个 + 新词（追加在后面，老词编号不变）
# ============================================================
def load_dialog():
    """
    返回 (sessions, words, idx, inv)
      sessions : 16 段对话（12 训练 + 4 留出）
      words    : 第 28 课的 132 个 + ['呢', '那'] = 134 个
      idx/inv  : 词 ↔ 编号
    老词编号保持 0..131 不变 → 第 28 课的存档可以「热启动」直接接着训。
    """
    if "dialog" in _CACHE:
        return _CACHE["dialog"]
    _p28, w28, _i28, _v28 = Q28.load_qa()
    sessions = _make_sessions(DIALOG_TRAIN, "train") + _make_sessions(DIALOG_TEST, "test")
    words = list(w28) + sorted(NEW_WORDS)
    idx = {w: i for i, w in enumerate(words)}
    inv = list(words)
    _CACHE["dialog"] = (sessions, words, idx, inv)
    return _CACHE["dialog"]


def split_sessions(split="train"):
    sessions = load_dialog()[0]
    return [s for s in sessions if s["split"] == split]


def session_turns(sessions=None):
    """把对话拆成一轮一条的扁平列表，方便统计"""
    if sessions is None:
        sessions = load_dialog()[0]
    out = []
    for s in sessions:
        for t, turn in enumerate(s["turns"]):
            out.append({"sid": s["id"], "split": s["split"], "turn": t + 1,
                        "q": turn["q"], "a": turn["a"]})
    return out


def stats():
    sessions = load_dialog()[0]
    tr = split_sessions("train")
    te = split_sessions("test")
    all_turns = session_turns(sessions)
    tr_turns = [x for x in all_turns if x["split"] == "train"]
    te_turns = [x for x in all_turns if x["split"] == "test"]
    tr_len = [len(s["turns"]) for s in tr]
    te_len = [len(s["turns"]) for s in te]
    q_len = [len(x["q"]) for x in all_turns]
    a_len = [len(x["a"]) for x in all_turns]
    follow = [x for x in all_turns if x["turn"] >= 2]
    return dict(n_all=len(sessions), n_train=len(tr), n_test=len(te),
                turns_all=len(all_turns), turns_train=len(tr_turns), turns_test=len(te_turns),
                avg_turns_tr=sum(tr_len) / len(tr_len), max_turns_tr=max(tr_len),
                avg_turns_te=sum(te_len) / len(te_len),
                avg_q=sum(q_len) / len(q_len), max_q=max(q_len),
                avg_a=sum(a_len) / len(a_len), max_a=max(a_len),
                n_follow=len(follow),
                n_follow_train=sum(1 for x in tr_turns if x["turn"] >= 2))


# ============================================================
# ④ 词向量：老词用第 28 课的，新词用「邻居平均」补位
# ============================================================
def build_space():
    """
    返回 {词: [16 个数]}，共 134 个词。
      - 第 28 课词表里的 132 个：直接拿 Q28.build_space() 的结果（一个字不改）；
      - 新词「那」「呢」：在训练语料（第 28 课 44 条单轮 + 第 29 课 12 段对话）里
        找左右各 2 个词范围内的老邻居，把老邻居的向量平均一下当坐标。
    只用训练语料统计邻居 —— 留出对话不参与，避免数据泄漏。
    """
    if "space" in _CACHE:
        return _CACHE["space"]
    space28 = Q28.build_space()
    _s, words, _i, _v = load_dialog()
    space = {w: list(space28[w]) for w in space28}

    neighbors = {w: Counter() for w in words}
    # 第 28 课训练问答（单轮）
    for p in Q28.split_pairs("train"):
        seq = [Q_TOK] + p["q"] + [A_TOK] + p["a"] + [EOS]
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1
    # 第 29 课训练对话（多轮）
    for s in split_sessions("train"):
        seq = flatten_turns(s["turns"])
        for i, w in enumerate(seq):
            for j in range(max(0, i - 2), min(len(seq), i + 3)):
                if j != i:
                    neighbors[w][seq[j]] += 1

    rng = random.Random(SEED)
    for w in words:
        if w in space:
            continue
        vecs = [space28[n] for n, _c in neighbors[w].items() if n in space28]
        if vecs:
            space[w] = [sum(v[k] for v in vecs) / len(vecs) for k in range(DIM)]
        else:
            space[w] = [rng.gauss(0.0, 0.2) for _ in range(DIM)]
    _CACHE["space"] = space
    return space


# ============================================================
# ⑤ 模板与训练样本
# ============================================================
def flatten_turns(turns):
    """
    把若干轮拼成模板串：
        [<Q>, q1..., <A>, a1..., <EOS>, <Q>, q2..., <A>, a2..., <EOS>, ...]
    历史就是这样一段一段拼起来的 —— 没有任何「记忆」，全靠把它重新喂进去。
    """
    out = []
    for t in turns:
        q = t["q"] if isinstance(t, dict) else t.q
        a = t["a"] if isinstance(t, dict) else t.a
        out += [Q_TOK] + list(q) + [A_TOK] + list(a) + [EOS]
    return out


def encode_turn(history, q):
    """
    历史若干轮 + 当前问题 → 喂给模型的前缀：
        <Q> 问1 <A> 答1 <EOS> ... <Q> 当前问 <A>
    模型看到这个前缀，下一个要猜的词就是当前答案的第一个词。
    """
    return flatten_turns(history) + [Q_TOK] + list(q) + [A_TOK]


def samples(sessions=None, mask_question=True):
    """
    把每段对话的每一轮拆成「前缀 → 猜下一个词」的填空题。

    mask_question=True（默认）：
        只给「当前这一轮的答案词 + <EOS>」出题；前面几轮只当前缀。
        例：S01 第 2 轮「那 土豆 呢」：
            前缀 <Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS> <Q> 那 土豆 呢 <A>
              → 猜 土豆；… → 猜 <EOS>；然后第 3 轮接着拼。
    mask_question=False（对照组）：
        连历史里的问答也一起出题（把历史当课文背），题数会暴涨。
    """
    if sessions is None:
        sessions = split_sessions("train")
    _s, _w, idx, _inv = load_dialog()
    out = []
    for s in sessions:
        turns = s["turns"]
        for t, turn in enumerate(turns):
            history = turns[:t]
            base = encode_turn(history, turn["q"])
            target_seq = turn["a"] + [EOS]
            if not mask_question:
                # 不掩码：把这一轮之前的历史也全部当目标（只用于对照实验）
                full = flatten_turns(history) + [Q_TOK] + turn["q"] + [A_TOK] + target_seq
                for k in range(1, len(full)):
                    out.append((full[:k], idx[full[k]]))
                continue
            for k in range(len(target_seq)):
                out.append((base + target_seq[:k], idx[target_seq[k]]))
    return out


def single_turn_as_sessions(pairs):
    """把第 28 课的 (q, a) 问答包装成「只有 1 轮的对话」，复用同一套评估"""
    out = []
    for p in pairs:
        out.append({"id": p["id"], "split": p["split"],
                    "turns": [{"q": p["q"], "a": p["a"]}]})
    return out


# ============================================================
# ⑥ 尺子：与第 28 课同一把
# ============================================================
def exact_match(pred_tokens, gold_tokens):
    return list(pred_tokens) == list(gold_tokens)


def token_prf(pred_tokens, gold_tokens):
    hit = sum(1 for a, b in zip(pred_tokens, gold_tokens) if a == b)
    return hit, len(pred_tokens), len(gold_tokens)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    sessions, words, idx, inv = load_dialog()
    st = stats()
    print("多轮对话语料：%d 段 = 训练 %d + 留出 %d" % (st["n_all"], st["n_train"], st["n_test"]))
    print("  训练：%d 段 / %d 轮（平均 %.2f 轮，最长 %d 轮，追问 %d 轮）"
          % (st["n_train"], st["turns_train"], st["avg_turns_tr"], st["max_turns_tr"], st["n_follow_train"]))
    print("  留出：%d 段 / %d 轮（平均 %.2f 轮）" % (st["n_test"], st["turns_test"], st["avg_turns_te"]))
    print("  每轮问题平均 %.2f 词（最长 %d），答案平均 %.2f 词（最长 %d）"
          % (st["avg_q"], st["max_q"], st["avg_a"], st["max_a"]))
    print()
    print("词表：%d 个 = 第 28 课 132 个 + 新词 %s" % (len(words), NEW_WORDS))
    print("  老词编号保持不变：%s=%d，%s=%d；新词追加在末尾：%s=%d，%s=%d"
          % (words[0], idx[words[0]], words[131], idx[words[131]],
             words[132], idx[words[132]], words[133], idx[words[133]]))
    print()
    # 检查所有对话里的词都在词表里
    missing = []
    for s in sessions:
        for t in s["turns"]:
            for w in t["q"] + t["a"]:
                if w not in idx:
                    missing.append(w)
    print("词表覆盖检查：缺失 %d 个词 %s" % (len(missing), sorted(set(missing)) if missing else ""))
    print()
    print("模板示例（S01 前两轮）：")
    s = split_sessions("train")[0]
    print("  第 1 轮前缀：%s" % " ".join(encode_turn([], s["turns"][0]["q"])))
    print("  第 2 轮前缀：%s" % " ".join(encode_turn(s["turns"][:1], s["turns"][1]["q"])))
    print()
    rows = samples()
    rows_all = samples(mask_question=False)
    print("只给当前轮答案出题（mask）：%d 道填空题" % len(rows))
    print("连历史也出题（不 mask）    ：%d 道填空题" % len(rows_all))
    print("  最后一道题：前缀 %s → 猜「%s」" % (" ".join(rows[-1][0][-8:]), inv[rows[-1][1]]))
    print()
    space = build_space()
    print("词向量：%d 个词 × 16 维（老词 132 个复用第 28 课，新词 2 个邻居平均）" % len(space))
    for w in NEW_WORDS:
        print("  %-3s 向量前 4 个数：%s" % (w, ["%+.4f" % x for x in space[w][:4]]))
```

### 5.3 真实运行输出

```text
多轮对话语料：16 段 = 训练 12 + 留出 4
  训练：12 段 / 35 轮（平均 2.92 轮，最长 3 轮，追问 23 轮）
  留出：4 段 / 12 轮（平均 3.00 轮）
  每轮问题平均 2.94 词（最长 4），答案平均 3.77 词（最长 7）

词表：134 个 = 第 28 课 132 个 + 新词 ['那', '呢']
  老词编号保持不变：<Q>=0，零钱=131；新词追加在末尾：呢=132，那=133

词表覆盖检查：缺失 0 个词 

模板示例（S01 前两轮）：
  第 1 轮前缀：<Q> 番茄 多少钱 一斤 <A>
  第 2 轮前缀：<Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS> <Q> 那 土豆 呢 <A>

只给当前轮答案出题（mask）：170 道填空题
连历史也出题（不 mask）    ：644 道填空题
  最后一道题：前缀 放 几天 <A> 放 冰箱 两天 内 吃完 → 猜「<EOS>」

词向量：134 个词 × 16 维（老词 132 个复用第 28 课，新词 2 个邻居平均）
  那   向量前 4 个数：['-0.0442', '-0.1167', '-0.4326', '-0.1091']
  呢   向量前 4 个数：['-0.0981', '-0.1014', '-0.4046', '-0.2457']
```

### 5.4 代码拆解：四个关键点

**① 模板是「一段一段拼」出来的。**

```python
def flatten_turns(turns):
    out = []
    for t in turns:
        out += [Q_TOK] + list(t["q"]) + [A_TOK] + list(t["a"]) + [EOS]
    return out
```

第 28 课的模板是 `<Q> 问 <A> 答 <EOS>`（1 轮）；本课的模板就是把这同一段**重复 n 次**。单轮 = 只有 1 轮的多轮，写法完全统一。

**② 每一轮单独出一道填空题，前面几轮只当前缀。**

```python
base = encode_turn(history, turn["q"])       # <Q> 问1 <A> 答1 <EOS> ... <Q> 当前问 <A>
target_seq = turn["a"] + [EOS]
for k in range(len(target_seq)):
    out.append((base + target_seq[:k], idx[target_seq[k]]))
```

例：S01 第 2 轮「那 土豆 呢」→ 前缀是 `<Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS> <Q> 那 土豆 呢 <A>`，目标「三斤 十元 `<EOS>`」出 3 道题：猜「三斤」、猜「十元」、猜 `<EOS>`。**历史里的「番茄 五元 一斤」只当前缀，不要求模型去背**——这就叫掩码（mask），和第 28 课「只对答案段算损失」是同一个思想。

如果 `mask_question=False`（不掩码），连历史里的每个词也都要猜，题数从 170 暴涨到 644。第 28 课已经实测过：不掩码模型只顾着背历史，追问学不会。

**③ 词表「只加不改」。**

```python
words = list(w28) + sorted(NEW_WORDS)      # 老 132 个在前，新词 ['呢', '那'] 追加
```

`sorted(["那", "呢"])` 按 Unicode 编码排出来是 `['呢', '那']`，所以 呢=132、那=133。**老词编号不变，是热启动能成立的前提**：第 28 课存档里 `Wg` 的第 i 行就是第 i 个词的打分模板，编号一乱，学过的全废。

**④ 新[词向量](/py-tech-stack/22/) = 老邻居的平均。**

```python
vecs = [space28[n] for n, _c in neighbors[w].items() if n in space28]
space[w] = [sum(v[k] for v in vecs) / len(vecs) for k in range(DIM)]
```

「那」「呢」在第 28 课的 132 个词里找不到自己，但它们的邻居（番茄、土豆、苹果、多少钱……）都是老词。把邻居的向量平均一下，新词就落在一个「意思差不多」的位置上。这是第 24 课「用邻居表示一个词」思想的直接复用，不是随便随机一个坐标。

### 5.5 小自测

**问 1：** 训练语料是 12 段 35 轮，为什么多轮填空题只有 170 道，而不是 35 × 平均答案词数？提示：每轮的题数 = 答案词数 + 1。

**答 1：** 答案平均 3.77 词，加上每轮必出的 `<EOS>`，每轮约 4.77 道，35 × 4.77 ≈ 167，实测 170 道（有的答案 5 词、有的 2 词，逐轮加总）。多出来的 1 就是 `<EOS>`——它也是一个要猜的「词」，模型必须学会「说到这儿该停」。

**问 2：** 如果把新词插在词表中间（比如插到编号 50），会发生什么？

**答 2：** 老词「编号 → 词」的对应关系全乱。第 28 课存档 `Wg` 的每一行是按旧编号排的，热启动后每一行都张冠李戴——模型会把「退款」的打分模板安到别的词头上。这就是为什么词表扩展永远「只追加、不改中间」。

---

## 六、第 2 步：上下文工具箱 —— 存、拼、砍

**这一步解决什么问题：** 历史到底长什么样、怎么数它有多少 token、太长的时候怎么砍才不把模板弄坏。这是本课标题里「<mark class="term-hl">上下文管理</mark>」四个字的全部内容。

**新增或改动了什么：** 新增 `day29_context.py`：

1. `Turn = namedtuple("Turn", ["q", "a"])`：一轮就是一个「问题词列表 + 答案词列表」的小盒子。
2. 三个计数[函数](/py-tech-stack/08-def/)：`count_turn_tokens` / `count_history_tokens` / `count_context_tokens`。
3. `manage_history(history, policy, n, budget)`：六种策略——`full`（全留）、`last`（最近 n 轮）、`no_history`（不带）、`questions_only`（只留问题、答案清空）、`budget`（按 token 预算从最旧丢整轮）；策略名写错抛 `ValueError`。
4. `make_long_history()`：造一段 8 轮、80 token 的长对话，专门用来看「越聊越长」。
5. `cut_mid_turn()`：**错误示范**——把拼好的 token 串从左边硬切，会把某一轮拦腰砍断。

**验证点是什么：** 8 轮 80 token、当前问 4 词 → 前缀 85 token；`budget=32` 剩 3 轮 32 token、`budget=16` 剩 1 轮 10 token；`last1` 1 轮 10 token、`last2` 2 轮 22 token；`questions_only` 8 轮 50 token；硬切 12 token 开头是「地址 `<EOS>`」。

### 6.1 完整可运行代码：`code/day29_context.py`

```python
# -*- coding: utf-8 -*-
"""
day29_context.py —— 第 29 课的工具箱：历史怎么存、怎么拼、太长怎么砍

「上下文管理」听着玄，其实就是三个动作：
  ① 存：把每一轮的（问题, 答案）按顺序放进一个列表 history
  ② 拼：喂模型前，把 history 里每一轮按 <Q> 问 <A> 答 <EOS> 拼成前缀
  ③ 砍：history 太长时，按某种规则丢掉一部分（只丢整轮，不能拦腰砍）

本文件提供：
  - count_turn_tokens / count_history_tokens / count_context_tokens：数 token 数
  - manage_history(history, policy, n, budget)：六种历史管理策略
      full            全留
      last1 / last2   只留最近 1 / 2 轮
      questions_only  只留问题、答案清空（模板会变样，对照用）
      budget          按 token 预算丢最旧的整轮，直到装得下
  - make_long_history()：造一段 8 轮的长对话，专门用来看「历史膨胀」和「截断」
  - cut_mid_turn(turns, keep_tokens)：错误示范 —— 按 token 硬切，会把一轮拦腰砍断

运行：python day29_context.py   （打印策略演示）
"""
from collections import namedtuple

import day29_dialog as D

# 一轮对话 = 问题词 + 答案词 + 3 个特殊符号（<Q> <A> <EOS>）
# 当前这一问的开销 = 问题词 + 2 个特殊符号（<Q> <A>）
Turn = namedtuple("Turn", ["q", "a"])


def count_turn_tokens(turn):
    """一轮（问 + 答 + 3 个分隔符）占多少个 token"""
    return len(turn.q) + len(turn.a) + 3


def count_history_tokens(history):
    """整段历史占多少个 token"""
    return sum(count_turn_tokens(t) for t in history)


def count_context_tokens(history, q):
    """喂给模型的整条前缀有多少 token = 历史 + 当前问题 + <Q> <A>"""
    return count_history_tokens(history) + len(q) + 2


def manage_history(history, policy="full", n=None, budget=None):
    """
    输入历史（Turn 列表），输出「真正要拼进前缀」的那部分。
    返回一个新的列表，不改原历史（原历史是用户的对话记录，不能弄丢）。
    """
    history = list(history)
    if policy == "full":
        return history
    if policy == "no_history":
        return []
    if policy == "last":
        k = 1 if n is None else n
        return history[-k:] if k > 0 else []
    if policy == "questions_only":
        # 只留问题、答案留空：模板会变成 <Q> 问 <A> <EOS>，训练时从没见过
        return [Turn(t.q, []) for t in history]
    if policy == "budget":
        if budget is None:
            return history
        kept = list(history)
        # 从最旧的一轮开始丢，一次丢一整轮，直到历史 token 数 ≤ budget
        while kept and count_history_tokens(kept) > budget:
            kept.pop(0)
        return kept
    raise ValueError("未知策略：%s" % policy)


def make_long_history():
    """
    造一段 8 轮的长对话（词都来自词表），用来看「越聊越长」：
      番茄多少钱一斤 → 那土豆呢 → 那苹果呢 → 要运费吗 → 满减活动有吗
      → 怎么取消订单 → 那改地址呢 → 自提点在哪
    """
    raw = [
        ("番茄/多少钱/一斤", "番茄/五元/一斤"),
        ("那/土豆/呢", "土豆/三斤/十元"),
        ("那/苹果/呢", "苹果/六元/一斤"),
        ("要/运费/吗", "满/三十/免/运费"),
        ("满减/活动/有/吗", "满/三十/减/五元"),
        ("怎么/取消/订单", "截单/前/可以/取消"),
        ("那/改/地址/呢", "截单/前/可以/改/地址"),
        ("自提点/在/哪", "小区/东门/超市/门口"),
    ]
    return [Turn(D.toks(q), D.toks(a)) for q, a in raw]


def cut_mid_turn(turns, keep_tokens):
    """
    【错误示范】把拼好的 token 串从左边硬切，只留最后 keep_tokens 个。
    这样会把某一轮拦腰砍断：可能剩下半句 <A> 答案 或 半个问题，模板就坏了。
    正确做法是 manage_history(policy="budget") —— 一次丢一整轮。
    """
    flat = D.flatten_turns(turns)
    return flat[-keep_tokens:] if keep_tokens < len(flat) else flat


if __name__ == "__main__":
    h = make_long_history()
    print("长对话 8 轮，每轮 token 数：")
    for i, t in enumerate(h, 1):
        print("  第 %d 轮  %-14s → %-16s %d token"
              % (i, "".join(t.q), "".join(t.a), count_turn_tokens(t)))
    print("历史合计：%d token；再问一句「那 退款 呢」（4 词）整条前缀 %d token"
          % (count_history_tokens(h), count_context_tokens(h, ["那", "退款", "呢"])))
    print()
    print("策略对照（当前问题「那 退款 呢」，4 词）：")
    print("  %-16s %-10s %-8s %s" % ("策略", "留下轮数", "历史token", "拼出来的前缀（截前 60 字）"))
    print("  " + "-" * 78)
    for name, kw in (("full", dict(policy="full")),
                     ("last1", dict(policy="last", n=1)),
                     ("last2", dict(policy="last", n=2)),
                     ("budget=16", dict(policy="budget", budget=16)),
                     ("budget=32", dict(policy="budget", budget=32)),
                     ("questions_only", dict(policy="questions_only"))):
        kept = manage_history(h, **kw)
        pref = D.encode_turn(kept, ["那", "退款", "呢"])
        print("  %-16s %-10d %-8d %s"
              % (name, len(kept), count_history_tokens(kept), " ".join(pref)[:60]))
    print()
    print("错误示范：把 8 轮拼好的 token 硬切只剩 12 个 →")
    print("  %s" % " ".join(cut_mid_turn(h, 12)))
    print("  看开头：既不是 <Q> 也不是完整的一轮，模型从没见过这种开头。")
```

### 6.2 真实运行输出

```text
长对话 8 轮，每轮 token 数：
  第 1 轮  番茄多少钱一斤        → 番茄五元一斤           9 token
  第 2 轮  那土豆呢           → 土豆三斤十元           9 token
  第 3 轮  那苹果呢           → 苹果六元一斤           9 token
  第 4 轮  要运费吗           → 满三十免运费           10 token
  第 5 轮  满减活动有吗         → 满三十减五元           11 token
  第 6 轮  怎么取消订单         → 截单前可以取消          10 token
  第 7 轮  那改地址呢          → 截单前可以改地址         12 token
  第 8 轮  自提点在哪          → 小区东门超市门口         10 token
历史合计：80 token；再问一句「那 退款 呢」（4 词）整条前缀 85 token

策略对照（当前问题「那 退款 呢」，4 词）：
  策略               留下轮数       历史token  拼出来的前缀（截前 60 字）
  ------------------------------------------------------------------------------
  full             8          80       <Q> 番茄 多少钱 一斤 <A> 番茄 五元 一斤 <EOS> <Q> 那 土豆 呢 <A> 土豆 三斤 十元 <EO
  last1            1          10       <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS> <Q> 那 退款 呢 <A>
  last2            2          22       <Q> 那 改 地址 呢 <A> 截单 前 可以 改 地址 <EOS> <Q> 自提点 在 哪 <A> 小区 东门 超市
  budget=16        1          10       <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS> <Q> 那 退款 呢 <A>
  budget=32        3          32       <Q> 怎么 取消 订单 <A> 截单 前 可以 取消 <EOS> <Q> 那 改 地址 呢 <A> 截单 前 可以 改
  questions_only   8          50       <Q> 番茄 多少钱 一斤 <A> <EOS> <Q> 那 土豆 呢 <A> <EOS> <Q> 那 苹果 呢 <A> 

错误示范：把 8 轮拼好的 token 硬切只剩 12 个 →
  地址 <EOS> <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS>
  看开头：既不是 <Q> 也不是完整的一轮，模型从没见过这种开头。
```

### 6.3 代码拆解：三个动作

**动作一：存。** 一轮 = `Turn(q, a)`，历史 = `Turn` 的列表。注意 `manage_history` 第一行 `history = list(history)`——**返回新列表，不改原历史**。原历史是用户的对话记录，砍是「这次喂给模型多少」，不是「把用户的记录删了」。

**动作二：拼。** 拼的时候只拼 `kept`（管理之后留下的部分），再加上当前问题和 `<A>`：

```python
pref = D.encode_turn(kept, ["那", "退款", "呢"])
# <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS> <Q> 那 退款 呢 <A>
```

看输出的表格：`full` 拼出来 80 token 历史，`last1` 只拼最后 1 轮 10 token，`budget=32` 从第 6 轮「怎么取消订单」开始拼（3 轮 32 token）。

**动作三：砍。** 两条规矩：

1. **一次丢一整轮。** `while kept and count_history_tokens(kept) > budget: kept.pop(0)`——从最旧的一轮开始整轮整轮地丢，直到装得下。
2. **绝不拦腰砍。** 错误示范 `cut_mid_turn` 把 8 轮拼好的 80 token 从左边硬切只剩 12 个，结果是：

```text
地址 <EOS> <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS>
```

开头是「地址 `<EOS>`」——既不是 `<Q>`，也不是完整的一轮。模型训练时从没见过这种开头，等于递了一张撕掉一半的答题卡。

**为什么 `budget=10` 和 `budget=16` 结果一样（都是 1 轮 10 token）？** 因为最后一轮「自提点在哪 → 小区东门超市门口」刚好 10 token，再往前一轮是 12 token，加上去就 22 > 16。所以 16 和 10 都只能留下最后这一轮。**预算不是精确控制，是「不超过」的上限。**

### 6.4 小自测

**问 1：** 当前问题是「那 退款 呢」（3 个词），`count_context_tokens(h, q)` 为什么加 2 而不是加 3？

**答 1：** 一轮完整存进历史时要有 `<Q>`、`<A>`、`<EOS>` 三个分隔符；而当前这一问还没答，前缀只需要 `<Q> 问题 <A>`，不需要 `<EOS>`（`<EOS>` 是模型要自己吐出来的目标）。所以是 +2。

**问 2：** 8 轮历史 80 token，如果直接从第 5 轮开始留（丢前 4 轮），剩多少 token？和 `budget=32` 的结果比哪个更省？

**答 2：** 每轮 [9, 9, 9, 10, 11, 10, 12, 10]，丢前 4 轮剩 11 + 10 + 12 + 10 = 43 token，超过 32；`budget=32` 丢前 5 轮剩 10 + 12 + 10 = 32 token，刚好装下。所以按预算丢更省，而且是自动算的，不用手数。

---

## 七、第 3 步：模型 —— 结构一行没改，只换出口数和模板

**这一步解决什么问题：** 有了语料和上下文工具箱，得有一个能吃「任意长前缀」的模型。第 28 课的模型只能吃单轮短前缀、只认 132 个出口；这一步把它改成「任意长前缀 + 134 个出口」。

**新增或改动了什么：** 新增 `day29_lm.py`，改动只有三处，全部是在第 28 课的基础上「加宽」而不是「重写」：

1. **出口 132 → 134**，参数 5396 → **5430** = block 3152 + 词表头 134×16 + 134（= 2278）。
2. **热启动 `make_params(warm=True)`**：直接读第 28 课存档 `问答模型28.json`，block 的 8 个键和 `Wg` 的前 132 行原样搬来，只给新词「呢」「那」各加一行随机 `Wg` 和 `bg=0`。
3. **`generate_answer(history, q, ...)`**：先 `encode_turn(history, q)` 拼前缀，再一个词一个词贪心吐，吐到 `<EOS>` 停；吐出来的答案**不写回**（写不写回由调用方决定，见第 9 节）。

**验证点是什么：** 5430 参数；热启动未再训时，带第 1 轮历史问「那 土豆 呢」，模型第一个词给 `<EOS>` 0.9962 —— 直接答了个空；一次反向梯度长度 34.775566；前缀 14 token。

### 7.1 热启动之后为什么还是「答空」

看输出：带着「番茄多少钱一斤 → 番茄五元一斤」的历史问「那 土豆 呢」，热启动（还没再训）的模型给第一个词的概率：

| 候选词 | 概率 |
|---|---|
| `<EOS>` | 0.9962 |
| 申请 | 0.0020 |
| 取 | 0.0004 |
| 直接 | 0.0003 |
| 一斤 | 0.0002 |

**它 99.6% 确定「该停笔了」。** 原因不神秘：第 28 课只教过它单轮模板，它从没见过「`<A>` 后面接答案」的多轮场景，也没学过「那」「呢」之后该接什么；在它的经验里，看到一堆历史再看到 `<A>`，最安全的猜测就是「答案已经说完了」。所以「那 土豆 呢」的答案就是空的。

这也正是第 4 步要训练的理由：**参数结构是潜力，训练才是兑现**（第 25 课的老话）。

### 7.2 完整可运行代码：`code/day29_lm.py`

```python
# -*- coding: utf-8 -*-
"""
day29_lm.py —— 第 29 课的正题：把「一问一答」升级成「多轮对话」

第 28 课的问答模型：
    <Q> 问题 <A> 答案 <EOS>     → 答完就忘，第 2 轮再问「那土豆呢」它一脸茫然

本课的多轮模型：
    <Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS> ...
    ① 模型结构一行没改：还是 block 3152 + 词表头
    ② 词表 132 → 134：多了追问必备的「那」「呢」
    ③ 训练语料：第 28 课 44 条单轮（237 题）+ 第 29 课 12 段多轮（170 题）= 407 题
    ④ 热启动：从第 28 课存档出发，只给词表头加 2 行新词，接着训 30 轮
    ⑤ 推理：每轮把 history 按模板拼成前缀 → 贪心吐答案 → 把这一轮存回 history

复用：
  L27.pick_next / save_params / load_params   （第 27 课）
  M._block_forward / _block_backward / clip_by_norm / sgd_step  （第 26 课）
  D / C                                       （第 29 课：语料 + 上下文策略）

运行：python day29_lm.py   （体检：参数量 + 随机权重下答一句 + 梯度长度）
"""
import copy
import math
import os
import random

import day26_data as M            # 第 26 课：block 前向 / 反向 / 优化器
import day27_lm as L27           # 第 27 课：采样策略、存档
import day28_qa as Q28           # 第 28 课：单轮问答
import day28_lm as L28           # 第 28 课：单轮模型（存档格式 / 词表头）
import day29_dialog as D         # 第 29 课：多轮语料 / 模板 / 词表
import day29_context as C        # 第 29 课：上下文管理策略

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")
CKPT29 = os.path.join(HERE, "多轮模型29.json")

DIM = D.DIM                      # 16
SEED = D.SEED                    # 20261217

_sessions, _words, _idx, _inv = D.load_dialog()
V = len(_words)                  # 出口数 = 134（3 特殊 + 131 真词）
N_OLD = 132                      # 第 28 课的出口数


# ============================================================
# ① 参数：block 3152 + 词表头（134×16 + 134 = 2278）= 5430 个
# ============================================================
def make_params(seed=SEED, warm=True):
    """
    warm=True（默认）：热启动 —— 读第 28 课存档，原样搬来 block 和 132 行词表头，
                        再给新词「呢」「那」各加一行随机初始化的 Wg 和 bg=0。
    warm=False：随机初始化（从头训，对照实验用）。
    """
    if not warm:
        P = M.make_params(seed)
        del P["Wc"], P["bc"]
        rng = random.Random(seed + 1)
        P["Wg"] = [[rng.gauss(0.0, 0.3) for _ in range(DIM)] for _ in range(V)]
        P["bg"] = [0.0] * V
        return P

    P28 = L27.load_params(CKPT28)
    rng = random.Random(seed + 1)
    P = {}
    for k in ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2"):
        P[k] = [list(row) if isinstance(row[0], list) else list(row) for row in P28[k]] \
            if k.startswith("W") else list(P28[k])
    P["Wg"] = [list(row) for row in P28["Wg"]]          # 前 132 行：原样搬来
    P["bg"] = list(P28["bg"])
    for _ in range(V - N_OLD):                           # 新词：加行
        P["Wg"].append([rng.gauss(0.0, 0.3) for _ in range(DIM)])
        P["bg"].append(0.0)
    return P


def count_params(P):
    """block 参数 + 词表头参数"""
    n = sum(len(P[k]) * len(P[k][0]) for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2"))
    n += len(P["b1"]) + len(P["b2"])
    n += len(P["Wg"]) * len(P["Wg"][0]) + len(P["bg"])
    return n


def zero_grads(P):
    G = {k: [[0.0] * len(P[k][0]) for _ in range(len(P[k]))]
         for k in ("Wq", "Wk", "Wv", "Wo", "W1", "W2")}
    G["b1"] = [0.0] * len(P["b1"])
    G["b2"] = [0.0] * len(P["b2"])
    G["Wg"] = [[0.0] * len(P["Wg"][0]) for _ in range(len(P["Wg"]))]
    G["bg"] = [0.0] * len(P["bg"])
    return G


save_params = L27.save_params
load_params = L27.load_params


# ============================================================
# ② 前向：前缀 → 134 个概率（与第 28 课逐行相同，只把出口数从 132 换成 134）
# ============================================================
def forward(prefix, space, P, target=None, pool="last"):
    """
    prefix 可以是任意长的模板串（单轮 5 词，多轮可能 30+ 词）：
        词向量 → 位置编码 → 自注意力 → 残差/归一化 → 前馈 → 残差/归一化
        → 末位收口（最后一个位置的 16 维输出，也就是 <A> 后面那个位置）
        → 词表头 logits = Wg · sent + bg（134 个分数）→ softmax
    注意：`if w in space` 会把词表外的词静默丢掉（第 28 课坑 4，本课还会再踩）。
    """
    X = [space[w] for w in prefix if w in space]
    if not X:
        X = [[0.0] * DIM]
    Z, bc = M._block_forward(X, P, use_pe=True, alpha=1.0, temp=1.0,
                             use_res=True, use_ln=True)
    n = len(Z)
    if pool == "last":
        sent = list(Z[-1])
    else:
        sent = [sum(z[k] for z in Z) / n for k in range(DIM)]

    logits = [sum(P["Wg"][c][k] * sent[k] for k in range(DIM)) + P["bg"][c]
              for c in range(V)]
    mx = max(logits)
    ex = [math.exp(x - mx) for x in logits]
    s = sum(ex)
    probs = [x / s for x in ex]

    loss = None
    if target is not None:
        loss = -math.log(max(probs[target], 1e-12))
    return probs, loss, dict(n=n, X=X, bc=bc, Z=Z, sent=sent,
                             logits=logits, probs=probs, target=target, pool=pool)


# ============================================================
# ③ 反向：与第 28 课逐行相同（dlogits = p − y → 词表头 → 末位收口 → block）
# ============================================================
def backward(cache, P):
    G = zero_grads(P)
    p, target, sent, n = cache["probs"], cache["target"], cache["sent"], cache["n"]
    dlogits = [p[c] - (1.0 if c == target else 0.0) for c in range(V)]

    for c in range(V):
        G["bg"][c] += dlogits[c]
        row = G["Wg"][c]
        for k in range(DIM):
            row[k] += dlogits[c] * sent[k]
    dsent = [sum(P["Wg"][c][k] * dlogits[c] for c in range(V)) for k in range(DIM)]

    if cache["pool"] == "last":
        dZ = [[0.0] * DIM for _ in range(n)]
        dZ[-1] = dsent
    else:
        dZ = [[dsent[k] / n for k in range(DIM)] for _ in range(n)]

    M._block_backward(cache["bc"], P, dZ, G)
    return G


# ============================================================
# ④ 推理：带着历史答一轮
# ============================================================
def generate_answer(history, q, space, P, max_new=12, strategy="greedy",
                    temp=1.0, k=None, top_p=None, seed=42, trace=None):
    """
    输入：history（前面几轮，每轮有 q/a）+ 当前问题 q
    流程：
        ① 拼前缀：history 按 <Q> 问 <A> 答 <EOS> 铺开，再接 <Q> 当前问 <A>
        ② 前缀喂模型 → 134 个概率 → 按策略挑一个词
        ③ 挑到 <EOS> 就停笔；否则接到前缀末尾，回到 ②
    返回当前这一轮的答案词列表（不含 <EOS>）。
    """
    rng = random.Random(seed)
    seq = D.encode_turn(history, q)
    out = []
    for _ in range(max_new):
        probs, _, _ = forward(seq, space, P)
        cand = list(probs)
        if trace is not None:
            top5 = sorted(range(V), key=lambda c: -cand[c])[:5]
            trace.append([(_inv[c], cand[c]) for c in top5])
        chosen, _ = L27.pick_next(cand, strategy, temp, k, top_p, rng)
        w = _inv[chosen]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
# ⑤ 训练：每道填空题「前向 → 反向 → 挪一步」
# ============================================================
def train_rows(rows, space, P0=None, epochs=30, lr=0.05, seed=SEED,
               max_norm=5.0, verbose=False, shuffle=True):
    """
    P0 传了就从 P0 接着训（热启动 / 微调）；不传就随机初始化从头训。
    返回 (P, 每轮平均损失列表)。
    """
    P = copy.deepcopy(P0) if P0 is not None else make_params(seed, warm=False)
    rng = random.Random(seed + 7)
    order = list(range(len(rows)))
    hist = []
    for ep in range(epochs):
        if shuffle:
            rng.shuffle(order)
        tot = 0.0
        for i in order:
            prefix, target = rows[i]
            _, loss, cache = forward(prefix, space, P, target)
            G = backward(cache, P)
            M.clip_by_norm(G, max_norm)
            M.sgd_step(P, G, lr, None)
            tot += loss
        hist.append(tot / len(rows))
        if verbose and (ep % 5 == 0 or ep == epochs - 1):
            print("    第 %3d 轮  平均损失 %.4f  困惑度 %.2f"
                  % (ep + 1, hist[-1], math.exp(hist[-1])))
    return P, hist


def eval_rows(rows, space, P):
    """在一批填空题上算平均损失和困惑度（不训练）"""
    tot = 0.0
    for prefix, target in rows:
        _, loss, _ = forward(prefix, space, P, target)
        tot += loss
    avg = tot / len(rows)
    return avg, math.exp(avg)


# ============================================================
# ⑥ 评估：一整段对话，一轮一轮答
# ============================================================
def run_session(session, space, P, policy="full", budget=None, n=None,
                use_gold_history=True, strategy="greedy"):
    """
    跑完一段对话，返回每一轮的明细：
      {"sid", "turn", "q", "gold", "pred", "exact", "hit", "n_pred", "n_gold",
       "first_ok", "hist_turns", "hist_tokens", "prefix_tokens"}

    use_gold_history=True  ：历史里放「标准答案」（隔离变量，只看上下文管理的影响）
    use_gold_history=False ：历史里放「模型自己刚吐的答案」（真实上线；错会滚雪球）
    """
    turns = session["turns"]
    gold_hist = []          # 标准历史
    pred_hist = []          # 模型自己答出来的历史
    res = []
    for t, turn in enumerate(turns):
        source = gold_hist if use_gold_history else pred_hist
        kept = C.manage_history(source, policy=policy, n=n, budget=budget)
        pred = generate_answer(kept, turn["q"], space, P, strategy=strategy)
        exact = D.exact_match(pred, turn["a"])
        hit, npred, ngold = D.token_prf(pred, turn["a"])
        res.append(dict(sid=session["id"], turn=t + 1, q=turn["q"], gold=turn["a"],
                        pred=pred, exact=exact, hit=hit, n_pred=npred, n_gold=ngold,
                        first_ok=bool(pred and pred[0] == turn["a"][0]),
                        hist_turns=len(kept),
                        hist_tokens=C.count_history_tokens(kept),
                        prefix_tokens=C.count_context_tokens(kept, turn["q"])))
        gold_hist.append(C.Turn(turn["q"], turn["a"]))
        pred_hist.append(C.Turn(turn["q"], list(pred)))
    return res


def eval_sessions(sessions, space, P, policy="full", budget=None, n=None,
                  use_gold_history=True, strategy="greedy"):
    """
    对一批对话做总评：
      turn_ok / turn_total       一轮一轮算的命中率（每一轮都算一次）
      session_ok / session_total 整段全对才算命中（一段里错一轮就整段 0 分）
      first_ok                   每段第 1 轮（单轮问题，不靠历史）命中
      follow_ok / follow_total   每段第 2 轮起（追问，必须靠历史）命中
    """
    records = []
    session_ok = 0
    for s in sessions:
        rs = run_session(s, space, P, policy=policy, budget=budget, n=n,
                         use_gold_history=use_gold_history, strategy=strategy)
        records += rs
        if all(r["exact"] for r in rs):
            session_ok += 1
    turn_ok = sum(r["exact"] for r in records)
    first = [r for r in records if r["turn"] == 1]
    follow = [r for r in records if r["turn"] >= 2]
    by_turn = {}
    for r in records:
        by_turn.setdefault(r["turn"], []).append(r["exact"])
    return dict(records=records, turn_ok=turn_ok, turn_total=len(records),
                turn_acc=100.0 * turn_ok / len(records),
                session_ok=session_ok, session_total=len(sessions),
                session_acc=100.0 * session_ok / len(sessions),
                first_ok=sum(r["exact"] for r in first), first_total=len(first),
                follow_ok=sum(r["exact"] for r in follow), follow_total=len(follow),
                follow_acc=100.0 * sum(r["exact"] for r in follow) / len(follow),
                by_turn={k: (sum(v), len(v)) for k, v in sorted(by_turn.items())},
                records_by_session=records)


# ============================================================
# 体检
# ============================================================
if __name__ == "__main__":
    space = D.build_space()
    P = make_params(warm=True)
    rows = D.samples()
    print("参数：block 3152 + 词表头 %d×%d + %d = 共 %d 个"
          % (V, DIM, V, count_params(P)))
    print("出口：%d 个（%d 个真词 + <Q> <A> <EOS>）；比第 28 课多 %d 个出口（呢、那）"
          % (V, V - 3, V - N_OLD))
    print("训练填空题：%d 道（第 28 课单轮 237 + 第 29 课多轮 %d）"
          % (len(rows) + len(Q28.samples()), len(rows)))
    print()
    h = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
    q = D.toks("那/土豆/呢")
    pref = D.encode_turn(h, q)
    p, loss, cache = forward(pref, space, P, _idx["土豆"])
    top5 = sorted(range(V), key=lambda c: -p[c])[:5]
    print("带着第 1 轮历史问「%s」，答案第一个词前 5 名（热启动后未再训）：" % " ".join(q))
    for c in top5:
        print("    %-6s %.4f" % (_inv[c], p[c]))
    print()
    G = backward(cache, P)
    print("一次反向：梯度总长度 %.6f" % M.grad_norm(G))
    print("新词「那」的 Wg 行（编号 %d）前 4 个数：%s"
          % (_idx["那"], ["%+.4f" % x for x in P["Wg"][_idx["那"]][:4]]))
    print("前缀长度：%d token（历史 %d + 当前问题 %d + 2 个分隔符）"
          % (len(pref), C.count_history_tokens(h), len(q)))
    print()
    print("热启动未再训时答「%s」：%s"
          % (" ".join(q), " ".join(generate_answer(h, q, space, P, max_new=8))))
```

### 7.3 真实运行输出

```text
参数：block 3152 + 词表头 134×16 + 134 = 共 5430 个
出口：134 个（131 个真词 + <Q> <A> <EOS>）；比第 28 课多 2 个出口（呢、那）
训练填空题：407 道（第 28 课单轮 237 + 第 29 课多轮 170）

带着第 1 轮历史问「那 土豆 呢」，答案第一个词前 5 名（热启动后未再训）：
    <EOS>  0.9962
    申请     0.0020
    取      0.0004
    直接     0.0003
    一斤     0.0002

一次反向：梯度总长度 34.775566
新词「那」的 Wg 行（编号 133）前 4 个数：['+0.2480', '-0.0524', '-0.0377', '+0.5102']
前缀长度：14 token（历史 9 + 当前问题 3 + 2 个分隔符）

热启动未再训时答「那 土豆 呢」：
```

### 7.4 代码拆解：三个函数看懂就够

**① `make_params(warm=True)`：搬旧参数、加两行新行。**

```python
P["Wg"] = [list(row) for row in P28["Wg"]]      # 前 132 行：原样搬来
P["bg"] = list(P28["bg"])
for _ in range(V - N_OLD):                       # 新词：加行
    P["Wg"].append([rng.gauss(0.0, 0.3) for _ in range(DIM)])
    P["bg"].append(0.0)
```

为什么要热启动而不是从头训？第 28 课已经花 80 轮把「团购客服话术」的底子打好了（单轮留出 4/10）。从头训要多花几倍时间，还未必能到同样的水平。热启动 = **在老员工基础上培训新流程**，不是招个新人重新教。

**② `forward(prefix, ...)`：前缀可以任意长。**

```python
X = [space[w] for w in prefix if w in space]     # 注意：词表外的词被静默丢掉
if not X:
    X = [[0.0] * DIM]
Z, bc = M._block_forward(X, P, use_pe=True, ...)
sent = list(Z[-1])                               # 末位收口：<A> 后面那个位置
```

和第 28 课逐行相同，唯一的区别是前缀长度不再固定是 5 个词——可能是 4 个，也可能是 30 个。自注意力天然能吃任意长度（第 24 课），位置编码给每个位置发「钟摆」（第 25 课），所以结构一行不用改。

**③ `generate_answer`：拼前缀 → 猜词 → 接到末尾 → 再猜。**

```python
seq = D.encode_turn(history, q)       # 历史 + 当前问 + <A>
for _ in range(max_new):
    probs, _, _ = forward(seq, space, P)
    chosen, _ = L27.pick_next(probs, "greedy", ...)
    w = _inv[chosen]
    if w == D.EOS:
        break
    out.append(w)
    seq.append(w)                     # 猜出来的词接在末尾，成为下一轮的输入
```

注意 `seq.append(w)`：每吐一个词，就把它接到前缀后面再喂一次——这就是「自回归生成」，和第 27、28 课完全一样。**所谓多轮，只是初始的 `seq` 变长了。**

**④ 训练循环 `train_rows`：把 407 道题打乱顺序，每题「前向 → 反向 → 梯度裁剪 → 走一步」。**

```python
for i in order:
    prefix, target = rows[i]
    _, loss, cache = forward(prefix, space, P, target)
    G = backward(cache, P)
    M.clip_by_norm(G, max_norm)
    M.sgd_step(P, G, lr, None)
```

反向传播逐行和第 28 课相同（`dlogits = p − y` → 词表头 → 末位收口 → block），只是出口数从 132 变 134、前缀变长。

### 7.5 小自测

**问 1：** 参数为什么是 5430，不是 5396 + 2 = 5398？

**答 1：** 新词不是只加一个「词」。每个出口在词表头里有两部分参数：一行 16 维的 `Wg`（16 个数）+ 一个偏置 `bg`（1 个数）= 17 个。加 2 个出口 = 2 × 17 = 34 个。5396 + 34 = 5430。词表头从 132×17 = 2244 变成 134×17 = 2278。

**问 2：** 热启动未再训时模型答空，是不是代码写错了？

**答 2：** 不是。`<EOS>` 概率 0.9962、前 5 名全是零碎词，这是「没学过这个题型」的正常表现——它只学过单轮。第 28 课也出现过类似现象：随机初始化的损失 5.6113 比瞎猜的 ln132 = 4.8828 还高。**未训练的模型表现差不是 bug，是起点。**

---

## 八、第 4 步：训练 —— 混合 407 题 × 60 轮

**这一步解决什么问题：** 让热启动的模型学会「看历史答追问」，同时**别忘了单轮**。所以训练语料不是只用多轮 170 道，而是把第 28 课的 237 道单轮题混回来，一共 407 道。

**新增或改动了什么：** 新增 `day29_train.py`：热启动 → 训练前体检 → 60 轮 lr 0.02 → 看参数变化 → 留出逐轮 → 三把尺子（带历史 / 不带历史 / last1）+ 第 28 课留出集 → 存档 `多轮模型29.json`。

**验证点是什么：** 训练前损失 1.9793（PPL 7.24）；损失 1.7038 → 0.0682（降 96.0%，本次耗时 300.2 秒）；留出逐轮 8/12 = 66.7%、追问 4/8、整段 1/4；第 28 课单轮留出仍是 4/10。

### 8.1 为什么要把 237 道单轮题混回来

只训多轮，模型会把「单轮模板」的力气全花在多轮上，结果单轮能力被压下去——这叫**灾难性遗忘**。第 7 步的对照实验会实测：只训多轮 20 轮，单轮留出从 4/10 掉到 2/10。所以正题把单轮题按 237 : 170 的比例混进去，等于**学新流程的同时，老业务每天也练一遍**。

### 8.2 完整可运行代码：`code/day29_train.py`

```python
# -*- coding: utf-8 -*-
"""
day29_train.py —— 正题：把「多轮小助手」训出来（热启动 + 混合语料）

训练数据（407 道填空题）：
  第 28 课单轮 44 条 → 237 道   （保持「一问一答」不丢）
  第 29 课多轮 12 段 35 轮 → 170 道 （学会「看历史答追问」）
起点：第 28 课存档 问答模型28.json（热启动）
      只给词表头加 2 行（呢、那），其他参数原样搬来接着训 60 轮。

这一节看六件事：
  一、训练配置与训练前体检（热启动的初始损失）
  二、训练过程：损失 / 困惑度怎么降
  三、参数变化：block 和词表头谁动得多
  四、训练完之后：4 段留出对话逐轮看
  五、三把尺子：多轮整段命中 vs 单轮整句命中
  六、存档 多轮模型29.json

运行：python day29_train.py   （约 5～6 分钟；只需跑一次，后面脚本读存档）
"""
import math
import os
import time

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")
CKPT29 = os.path.join(HERE, "多轮模型29.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
tr_sessions = D.split_sessions("train")
te_sessions = D.split_sessions("test")
tr_pairs28 = Q28.split_pairs("train")
te_pairs28 = Q28.split_pairs("test")
rows28 = Q28.samples(tr_pairs28)          # 第 28 课单轮 237 道
rows_d = D.samples(tr_sessions)           # 第 29 课多轮 170 道
rows = rows28 + rows_d                    # 混合 407 道

# ============================================================
line()
print("一、配置与训练前体检")
line()
print()
print("  单轮语料（第 28 课）：44 条 → %d 道填空题" % len(rows28))
print("  多轮语料（第 29 课）：12 段 / 35 轮 → %d 道填空题" % len(rows_d))
print("  混合后一共：%d 道填空题 / 轮" % len(rows))
print("  词表：%d 个出口（第 28 课 132 + 新词「呢」「那」）" % L.V)
P0 = L.make_params(warm=True)
print("  参数：block 3152 + 词表头 %d×%d + %d = %d 个"
      % (L.V, L.DIM, L.V, L.count_params(P0)))
print("  起点：热启动自 问答模型28.json（132 行词表头原样搬来，新词 2 行随机初始化）")
print("  超参：学习率 0.02，60 轮，梯度裁剪 5.0，种子 %d，贪心解码" % L.SEED)
print()
init_loss = sum(L.forward(pref, space, P0, tgt)[1] for pref, tgt in rows) / len(rows)
print("  训练前（热启动、还没再训）407 道题平均损失 %.4f，困惑度 %.2f" % (init_loss, math.exp(init_loss)))
print("  对照：闭眼瞎猜的损失是 ln(%d)=%.4f（困惑度 %d）" % (L.V, math.log(L.V), L.V))
print()

# ============================================================
line()
print("二、训练：407 道题 × 60 轮")
line()
print()
t0 = time.time()
P, hist = L.train_rows(rows, space, P0=P0, epochs=60, lr=0.02, verbose=True)
dt = time.time() - t0
print()
print("  损失从 %.4f 降到 %.4f，降了 %.1f%%（本次耗时 %.1f 秒）"
      % (hist[0], hist[-1], 100.0 * (1 - hist[-1] / hist[0]), dt))
print("  训练集困惑度从 %.2f 降到 %.2f（exp(损失)）" % (math.exp(hist[0]), math.exp(hist[-1])))
print()
print("  损失曲线（每 5 轮一个点）：")
for i in range(0, len(hist), 5):
    bar = "#" * int(round(hist[i] * 10))
    print("    第 %2d 轮  %.4f  PPL %6.2f  %s" % (i + 1, hist[i], math.exp(hist[i]), bar))
print()
print("  注意：第 1 轮的 %.4f 是「边训边记」的平均，已经低于训练前的 %.4f；"
      % (hist[0], init_loss))
print("  热启动让模型一上来就认识大部分词，前几轮主要在学「怎么用历史」。")
print()

# ============================================================
line()
print("三、参数真的变了吗：block 各矩阵 + 词表头")
line()
print()
print("  %-6s %-16s %-16s %s" % ("参数", "变化量（长度）", "原始长度", "相对变化"))
print("  " + "-" * 58)
for k in ("Wg", "Wq", "Wk", "Wv", "Wo", "W1", "W2"):
    d = math.sqrt(sum((P[k][i][j] - P0[k][i][j]) ** 2
                      for i in range(len(P[k])) for j in range(len(P[k][0]))))
    base = math.sqrt(sum(v * v for row in P0[k] for v in row))
    print("  %-6s %-16.6f %-16.6f %.1f%%" % (k, d, base, 100.0 * d / base))
bgd = math.sqrt(sum((P["bg"][i] - P0["bg"][i]) ** 2 for i in range(L.V)))
print("  %-6s %-16.6f" % ("bg", bgd))
print()
print("  新词「那」「呢」的 Wg 行训练前后对比：")
for w in D.NEW_WORDS:
    c = idx[w]
    print("    %-3s 训练前 %s" % (w, ["%+.4f" % x for x in P0["Wg"][c][:4]]))
    print("    %-3s 训练后 %s" % (w, ["%+.4f" % x for x in P["Wg"][c][:4]]))
print()

# ============================================================
line()
print("四、留出对话逐轮看：%d 段 %d 轮（训练时一个字都没看过）"
      % (len(te_sessions), sum(len(s["turns"]) for s in te_sessions)))
line()
print()
for s in te_sessions:
    rs = L.run_session(s, space, P, policy="full")
    ok = sum(r["exact"] for r in rs)
    print("  %s（%d 轮，对 %d 轮）" % (s["id"], len(rs), ok))
    for r in rs:
        ans = " ".join(r["pred"]) if r["pred"] else "（空）"
        print("    第%d轮 [%s] 历史%2d token | %-12s 标准：%-20s 模型：%s"
              % (r["turn"], "对" if r["exact"] else "错", r["hist_tokens"],
                 "".join(r["q"]), " ".join(r["gold"]), ans))
    print()

# ============================================================
line()
print("五、三把尺子：多轮（看历史）vs 单轮（第 28 课留出集）")
line()
print()
ev_full = L.eval_sessions(te_sessions, space, P, policy="full")
ev_none = L.eval_sessions(te_sessions, space, P, policy="no_history")
ev_last1 = L.eval_sessions(te_sessions, space, P, policy="last", n=1)
print("  %-26s %-12s %-14s %-14s %s" % ("做法", "单轮命中", "追问命中", "整段全对", "逐轮命中"))
print("  " + "-" * 82)
for name, ev in (("带完整历史 full", ev_full),
                 ("不带历史 no_history", ev_none),
                 ("只留最近 1 轮 last1", ev_last1)):
    print("  %-26s %-12s %-14s %-14s %s"
          % (name, "%d/%d" % (ev["first_ok"], ev["first_total"]),
             "%d/%d" % (ev["follow_ok"], ev["follow_total"]),
             "%d/%d" % (ev["session_ok"], ev["session_total"]),
             "%d/%d = %.1f%%" % (ev["turn_ok"], ev["turn_total"], ev["turn_acc"])))
print()
# 第 28 课留出集：单轮能力有没有被多轮训练冲掉
r28 = []
for p in te_pairs28:
    pred = L.generate_answer([], p["q"], space, P)
    r28.append(dict(id=p["id"], q=p["q"], gold=p["a"], pred=pred, exact=(pred == p["a"])))
ok28 = sum(r["exact"] for r in r28)
print("  第 28 课单轮留出集（10 条）：新模型 %d/10；第 28 课原模型 4/10" % ok28)
print("  混入 237 道单轮题的目的：防止「学了多轮、忘了单轮」（灾难性遗忘）。")
print()
print("  按轮次看（带完整历史）：")
for t, (ok, tot) in ev_full["by_turn"].items():
    print("    第 %d 轮：%d/%d" % (t, ok, tot))
print()

# ============================================================
line()
print("六、存档：训练一次，到处使用")
line()
print()
L.save_params(P, CKPT29)
size = os.path.getsize(CKPT29)
print("  参数已写入：%s（%d 字节）" % (os.path.basename(CKPT29), size))
print("  读回来校验：%d 个键，Wg 形状 %d×%d，和训练完的完全一致：%s"
      % (len(P), len(P["Wg"]), len(P["Wg"][0]),
         all(P[k] == L.load_params(CKPT29)[k] for k in P)))
print()
print("  后面 day29_eval.py / day29_tune.py / day29_errors.py 都直接 load_params，")
print("  不再重新训练 —— 和第 27、28 课一样：训练和推理分开。")
```

### 8.3 真实运行输出

```text
==============================================================================
一、配置与训练前体检
==============================================================================

  单轮语料（第 28 课）：44 条 → 237 道填空题
  多轮语料（第 29 课）：12 段 / 35 轮 → 170 道填空题
  混合后一共：407 道填空题 / 轮
  词表：134 个出口（第 28 课 132 + 新词「呢」「那」）
  参数：block 3152 + 词表头 134×16 + 134 = 5430 个
  起点：热启动自 问答模型28.json（132 行词表头原样搬来，新词 2 行随机初始化）
  超参：学习率 0.02，60 轮，梯度裁剪 5.0，种子 20261217，贪心解码

  训练前（热启动、还没再训）407 道题平均损失 1.9793，困惑度 7.24
  对照：闭眼瞎猜的损失是 ln(134)=4.8978（困惑度 134）

==============================================================================
二、训练：407 道题 × 60 轮
==============================================================================

    第   1 轮  平均损失 1.7038  困惑度 5.49
    第   6 轮  平均损失 0.8143  困惑度 2.26
    第  11 轮  平均损失 0.5667  困惑度 1.76
    第  16 轮  平均损失 0.4330  困惑度 1.54
    第  21 轮  平均损失 0.3382  困惑度 1.40
    第  26 轮  平均损失 0.2602  困惑度 1.30
    第  31 轮  平均损失 0.2120  困惑度 1.24
    第  36 轮  平均损失 0.1896  困惑度 1.21
    第  41 轮  平均损失 0.1475  困惑度 1.16
    第  46 轮  平均损失 0.1215  困惑度 1.13
    第  51 轮  平均损失 0.0981  困惑度 1.10
    第  56 轮  平均损失 0.0849  困惑度 1.09
    第  60 轮  平均损失 0.0682  困惑度 1.07

  损失从 1.7038 降到 0.0682，降了 96.0%（本次耗时 300.2 秒）
  训练集困惑度从 5.49 降到 1.07（exp(损失)）

  损失曲线（每 5 轮一个点）：
    第  1 轮  1.7038  PPL   5.49  #################
    第  6 轮  0.8143  PPL   2.26  ########
    第 11 轮  0.5667  PPL   1.76  ######
    第 16 轮  0.4330  PPL   1.54  ####
    第 21 轮  0.3382  PPL   1.40  ###
    第 26 轮  0.2602  PPL   1.30  ###
    第 31 轮  0.2120  PPL   1.24  ##
    第 36 轮  0.1896  PPL   1.21  ##
    第 41 轮  0.1475  PPL   1.16  #
    第 46 轮  0.1215  PPL   1.13  #
    第 51 轮  0.0981  PPL   1.10  #
    第 56 轮  0.0849  PPL   1.09  #

  注意：第 1 轮的 1.7038 是「边训边记」的平均，已经低于训练前的 1.9793；
  热启动让模型一上来就认识大部分词，前几轮主要在学「怎么用历史」。

==============================================================================
三、参数真的变了吗：block 各矩阵 + 词表头
==============================================================================

  参数     变化量（长度）          原始长度             相对变化
  ----------------------------------------------------------
  Wg     4.711343         29.304005        16.1%
  Wq     1.351584         5.383569         25.1%
  Wk     1.422033         5.658190         25.1%
  Wv     1.602209         7.252083         22.1%
  Wo     1.439835         3.252559         44.3%
  W1     4.407121         12.705346        34.7%
  W2     4.289036         9.900284         43.3%
  bg     0.694280        

  新词「那」「呢」的 Wg 行训练前后对比：
    那   训练前 ['+0.2480', '-0.0524', '-0.0377', '+0.5102']
    那   训练后 ['+0.2401', '-0.0540', '-0.0389', '+0.5031']
    呢   训练前 ['-0.4384', '+0.3851', '-0.0088', '+0.0785']
    呢   训练后 ['-0.4375', '+0.3822', '-0.0092', '+0.0785']

==============================================================================
四、留出对话逐轮看：4 段 12 轮（训练时一个字都没看过）
==============================================================================

  E01（3 轮，对 1 轮）
    第1轮 [对] 历史 0 token | 土豆多少钱        标准：土豆 三斤 十元             模型：土豆 三斤 十元
    第2轮 [错] 历史 8 token | 那苹果呢         标准：六元 一斤                模型：五元 申请 拍照 理赔
    第3轮 [错] 历史16 token | 那番茄呢         标准：五元 一斤                模型：拍照 理赔 理赔

  E02（3 轮，对 3 轮）
    第1轮 [对] 历史 0 token | 蔬菜发霉了        标准：拍照 发给 团长 理赔          模型：拍照 发给 团长 理赔
    第2轮 [对] 历史10 token | 那苹果呢         标准：拍照 理赔                模型：拍照 理赔
    第3轮 [对] 历史18 token | 那土豆呢         标准：拍照 理赔                模型：拍照 理赔

  E03（3 轮，对 2 轮）
    第1轮 [对] 历史 0 token | 什么时候送货       标准：明天 上午 送到 自提点         模型：明天 上午 送到 自提点
    第2轮 [对] 历史 9 token | 那今天呢         标准：今天 晚上 七点 前 送到        模型：今天 晚上 七点 前 送到
    第3轮 [错] 历史20 token | 几点去自提点取      标准：明天 中午 十二点 后 可以 取     模型：明天 上午 送到

  E04（3 轮，对 2 轮）
    第1轮 [对] 历史 0 token | 没货了怎么办       标准：可以 补发 或者 退款          模型：可以 补发 或者 退款
    第2轮 [对] 历史10 token | 那苹果呢         标准：补发 或者 退款             模型：补发 或者 退款
    第3轮 [错] 历史19 token | 退款多久到账       标准：三个 工作日 内 原路 退回       模型：减 有 团长 团长 团长 团长 团长 团长 找 电话 团长 团长

==============================================================================
五、三把尺子：多轮（看历史）vs 单轮（第 28 课留出集）
==============================================================================

  做法                         单轮命中         追问命中           整段全对           逐轮命中
  ----------------------------------------------------------------------------------
  带完整历史 full                 4/4          4/8            1/4            8/12 = 66.7%
  不带历史 no_history            4/4          2/8            0/4            6/12 = 50.0%
  只留最近 1 轮 last1             4/4          4/8            0/4            8/12 = 66.7%

  第 28 课单轮留出集（10 条）：新模型 4/10；第 28 课原模型 4/10
  混入 237 道单轮题的目的：防止「学了多轮、忘了单轮」（灾难性遗忘）。

  按轮次看（带完整历史）：
    第 1 轮：4/4
    第 2 轮：3/4
    第 3 轮：1/4

==============================================================================
六、存档：训练一次，到处使用
==============================================================================

  参数已写入：多轮模型29.json（114794 字节）
  读回来校验：10 个键，Wg 形状 134×16，和训练完的完全一致：True

  后面 day29_eval.py / day29_tune.py / day29_errors.py 都直接 load_params，
  不再重新训练 —— 和第 27、28 课一样：训练和推理分开。
```

### 8.4 代码拆解：四个数字背后的意思

**① 训练前损失 1.9793，比瞎猜的 4.8978 低很多。** 瞎猜基线 ln134 = 4.8978（134 个出口等概率）。热启动后还没训，损失已经只有 1.9793（PPL 7.24）——因为第 28 课学过的 132 个词、block 参数都还在，大部分题它「认识词」。前几轮主要在学「怎么用历史」。

**② 损失 1.7038 → 0.0682，第 1 轮的 1.7038 已经低于训练前的 1.9793。** 训练日志里的「第 1 轮平均损失」是边训边记的平均（每做一道题就更新一次参数），不是训练前测的，所以天然低于 1.9793。这个细节第 27 课也踩过。

**③ 参数变化：`Wo` 44.3%、`W2` 43.3%、`W1` 34.7% 动得最多，`Wg` 只动 16.1%。** 说明这 60 轮主要在改「怎么把上下文的信息揉进表示里」（注意力输出和前馈层），而不是推翻词表头。新词「那」「呢」的 `Wg` 行训练前后几乎没变（那：+0.2480 → +0.2401；呢：−0.4384 → −0.4375）——因为「那」「呢」几乎只出现在问题里，从来不作为答案被猜，它们那一行只受到 `p[c] − 0 = 很小的概率` 的微弱梯度。**新词是靠「输入侧的向量」起作用的，不是靠输出侧的打分。**

**④ 留出集：第 1 轮 4/4、第 2 轮 3/4、第 3 轮 1/4。** 越往后越难：第 1 轮是单轮题，模型本来就会；第 2 轮开始必须看历史；第 3 轮历史已经有 16～20 token，又被拉长、又更容易被带偏（第 12 节坑 7 会看到「退款多久到账」这种单轮题在长历史下反而答成乱码）。

**看留出集里最典型的两条：**

| 段 | 轮 | 问题 | 标准答案 | 模型答案 | 为什么错 |
|---|---|---|---|---|---|
| E01 | 2 | 那 苹果 呢 | 六元 一斤 | 五元 申请 拍照 理赔 | 历史里是「土豆多少钱 → 土豆三斤十元」，模型把「土豆」的价格「三斤 十元」和别的模板混在一起 |
| E04 | 3 | 退款 多久 到账 | 三个 工作日 内 原路 退回 | 减 有 团长 团长…（复读） | 这本来是第 28 课会答的单轮题，被 19 token 历史带歪了 |

### 8.5 小自测

**问 1：** 训练集逐轮 29/35 = 82.9%，留出集逐轮 8/12 = 66.7%。能不能对外说「我们的多轮对话准确率是 82.9%」？

**答 1：** 不能。训练集是模型见过的题，82.9% 是「背题成绩」；对外只能报留出集 66.7%（而且还要同时报整段命中 1/4 = 25%）。第 28 课「训练集当测试集」的口径坑，这里换个马甲又出现了。

**问 2：** 为什么「那」「呢」的 `Wg` 行几乎不动，模型却学会了用它们？

**答 2：** 一个词在模型里有两套「身份」：输入侧看 `space[词]`（16 维向量，决定它怎么影响上下文），输出侧看 `Wg[编号]`（决定模型会不会「说出」这个词）。「那」「呢」只出现在问题里，几乎从不出现在答案里，所以输出侧用不上、梯度极小；它们的作用全在输入侧——「看到『那』就知道是在追问上一个话题」。输入侧向量是邻居平均给的，已经够用。

---

## 九、第 5 步：评估 —— 多轮到底怎么算「会」

**这一步解决什么问题：** 训练完不能只看「训练集 82.9%」就宣布成功。多轮对话有它自己的尺子：**一轮对不算会，整段对才算会；带历史对才算会，不带历史对不算；自己答的错会不会滚雪球；单轮的老本事有没有丢。**

**新增或改动了什么：** 新增 `day29_eval.py`，读存档 `多轮模型29.json`（不重训），做五组实验：

1. 留出 4 段逐段逐轮（带完整历史，贪心解码）。
2. 三把尺子：逐轮命中 / 追问命中（第 2 轮起）/ 整段全对（一段 3 轮全对才算 1 段）。
3. 历史管理策略对比：`full / last2 / last1 / no_history / questions_only / budget=24 / 16 / 10` 八种。
4. 错误累积：历史里放「标准答案」vs 放「模型自己刚吐的答案」。
5. 单轮能力检查：第 28 课留出集 10 条，新旧模型各答一遍。

**验证点是什么：** 留出逐轮 8/12 = 66.7%、追问 4/8 = 50.0%、整段 1/4 = 25.0%；`full` 追问 4/8 vs `no_history` 2/8；`budget=10` 逐轮 9/12；新旧模型单轮都是 4/10。

### 9.1 完整可运行代码：`code/day29_eval.py`

```python
# -*- coding: utf-8 -*-
"""
day29_eval.py —— 多轮对话怎么评：三把尺子 + 六种历史策略 + 错误累积

模型答得好不好，不能只看「训练集全对」。本脚本读取 多轮模型29.json（不重训），
用四组实验把「上下文管理」的影响量出来：

  一、留出对话逐段逐轮（带完整历史）
  二、三把尺子：逐轮命中 / 追问命中 / 整段命中（一段里全对才算对）
  三、历史策略对比：full / no_history / last1 / last2 / questions_only / budget
  四、错误累积：历史里放「标准答案」vs 放「模型自己刚答的」
  五、单轮能力有没有被冲掉：第 28 课留出集 10 条

运行：python day29_eval.py   （约 20 秒）
"""
import os

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT29 = os.path.join(HERE, "多轮模型29.json")
CKPT28 = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(CKPT29)
te = D.split_sessions("test")
tr = D.split_sessions("train")
te_pairs28 = Q28.split_pairs("test")

# ============================================================
line()
print("一、留出对话逐段逐轮（带完整历史 full，贪心解码）")
line()
print()
ev_full = L.eval_sessions(te, space, P, policy="full")
for s in te:
    rs = [r for r in ev_full["records"] if r["sid"] == s["id"]]
    ok = sum(r["exact"] for r in rs)
    print("  %s（%d 轮，对 %d 轮）" % (s["id"], len(rs), ok))
    for r in rs:
        ans = " ".join(r["pred"]) if r["pred"] else "（空）"
        print("    第%d轮 [%s] 历史%2d token | %-14s 标准：%-22s 模型：%s"
              % (r["turn"], "对" if r["exact"] else "错", r["hist_tokens"],
                 "".join(r["q"]), " ".join(r["gold"]), ans))
    print()

# ============================================================
line()
print("二、三把尺子：逐轮命中 / 追问命中 / 整段命中")
line()
print()
print("  %-6s %-8s %-10s %-10s %-12s %s" % ("集合", "段数", "逐轮命中", "追问命中", "整段全对", "首轮命中"))
print("  " + "-" * 72)
for name, ss in (("训练集", tr), ("留出集", te)):
    ev = L.eval_sessions(ss, space, P, policy="full")
    print("  %-6s %-8d %-10s %-10s %-12s %s"
          % (name, len(ss),
             "%d/%d = %.1f%%" % (ev["turn_ok"], ev["turn_total"], ev["turn_acc"]),
             "%d/%d = %.1f%%" % (ev["follow_ok"], ev["follow_total"], ev["follow_acc"]),
             "%d/%d = %.1f%%" % (ev["session_ok"], ev["session_total"], ev["session_acc"]),
             "%d/%d" % (ev["first_ok"], ev["first_total"])))
print()
print("  留出集按轮次拆开：")
for t, (ok, tot) in ev_full["by_turn"].items():
    print("    第 %d 轮：%d/%d = %.1f%%" % (t, ok, tot, 100.0 * ok / tot))
print()
print("  口径说明：逐轮命中 = 每一轮单独算一次；整段命中 = 一段 3 轮全对才算 1 段。")
print("  同一份答案，逐轮能报出 %d/%d，整段只有 %d/%d —— 汇报时必须写清用哪把尺子。"
      % (ev_full["turn_ok"], ev_full["turn_total"], ev_full["session_ok"], ev_full["session_total"]))
print()

# ============================================================
line()
print("三、历史管理策略对比（同一个模型，只换「喂多少历史」）")
line()
print()
POLICIES = [
    ("full 全留", dict(policy="full")),
    ("last2 最近 2 轮", dict(policy="last", n=2)),
    ("last1 最近 1 轮", dict(policy="last", n=1)),
    ("no_history 不带", dict(policy="no_history")),
    ("questions_only 只留问题", dict(policy="questions_only")),
    ("budget=24 token", dict(policy="budget", budget=24)),
    ("budget=16 token", dict(policy="budget", budget=16)),
    ("budget=10 token", dict(policy="budget", budget=10)),
]
print("  %-26s %-12s %-12s %-12s %-12s %s" % ("策略", "平均历史 token", "逐轮命中", "追问命中", "整段全对", "首轮"))
print("  " + "-" * 88)
strat_rows = []
for name, kw in POLICIES:
    ev = L.eval_sessions(te, space, P, **kw)
    avg_hist = sum(r["hist_tokens"] for r in ev["records"]) / len(ev["records"])
    strat_rows.append((name, avg_hist, ev))
    print("  %-26s %-12s %-12s %-12s %-12s %s"
          % (name, "%.1f" % avg_hist,
             "%d/%d = %.0f%%" % (ev["turn_ok"], ev["turn_total"], ev["turn_acc"]),
             "%d/%d = %.0f%%" % (ev["follow_ok"], ev["follow_total"], ev["follow_acc"]),
             "%d/%d" % (ev["session_ok"], ev["session_total"]),
             "%d/%d" % (ev["first_ok"], ev["first_total"])))
print()
print("  看四行就够：")
strat_map = {name: ev for name, _avg, ev in strat_rows}
no_ev = strat_map["no_history 不带"]
print("    ① full vs no_history：带完整历史时追问 %d/%d，不带历史 %d/%d —— 历史确实在起作用。"
      % (ev_full["follow_ok"], ev_full["follow_total"], no_ev["follow_ok"], no_ev["follow_total"]))
print("    ② last1 省了 1/3 历史 token（9.2→6.1），但 E02 第 3 轮答错了：")
print("       它只看得到上一轮「那苹果呢→拍照理赔」，看不到第 1 轮「蔬菜发霉了」这个理赔话题；")
print("       full 留了 18 token 历史，靠第 1 轮认出这是理赔话题 → 答对。")
print("       同时 last1 反而救回了 E01 第 3 轮（丢掉了第 1 轮「番茄」的干扰，答对「五元 一斤」）——")
print("       所以逐轮仍是 8/12，但整段从 1/4 掉到 0/4：砍历史有得有失，不是单向变好。")
print("    ③ budget=10 逐轮 9/12 反而比 full 的 8/12 高，但这是取舍：")
print("       它救回了 E01 第 3 轮、E03 第 3 轮（长历史下被带歪的单轮题），")
print("       却丢了 E02 第 3 轮（需要两轮历史）—— 上下文不是越多越好，也不是越短越好。")
print("    ④ questions_only：把答案清空，模板变成 <Q> 问 <A> <EOS>，模型训练时没见过，追问 0/8。")
print()

# ============================================================
line()
print("四、错误累积：历史里放标准答案 vs 放模型自己答的")
line()
print()
ev_gold = L.eval_sessions(te, space, P, policy="full", use_gold_history=True)
ev_self = L.eval_sessions(te, space, P, policy="full", use_gold_history=False)
print("  %-30s %-12s %-12s %s" % ("历史来源", "逐轮命中", "追问命中", "整段全对"))
print("  " + "-" * 66)
for name, ev in (("标准答案（隔离变量）", ev_gold), ("模型自己答的（真实上线）", ev_self)):
    print("  %-30s %-12s %-12s %s"
          % (name, "%d/%d" % (ev["turn_ok"], ev["turn_total"]),
             "%d/%d" % (ev["follow_ok"], ev["follow_total"]),
             "%d/%d" % (ev["session_ok"], ev["session_total"])))
print()
print("  模型自己答错之后，错答案会被写进历史，后面的追问跟着歪。")
print("  逐轮对照（只要预测词变了就列出来，不管对错）：")
shown = 0
for s in te:
    g = [r for r in ev_gold["records"] if r["sid"] == s["id"]]
    m = [r for r in ev_self["records"] if r["sid"] == s["id"]]
    for rg, rm in zip(g, m):
        if rg["pred"] != rm["pred"]:
            print("    %s 第%d轮「%s」：" % (s["id"], rg["turn"], "".join(rg["q"])))
            print("      标准历史 → 「%s」（%s）" % (" ".join(rg["pred"]), "对" if rg["exact"] else "错"))
            print("      自答历史 → 「%s」（%s）" % (" ".join(rm["pred"]), "对" if rm["exact"] else "错"))
            shown += 1
if shown == 0:
    print("    （本次两种历史的每一轮预测都逐字相同：说明留出集里还没触发连锁错）")
else:
    print("  本次逐轮总分没变（都是 %d/%d），但上面这 %d 轮的答案已经变了："
          % (ev_gold["turn_ok"], ev_gold["turn_total"], shown))
    print("  上一轮的错答案被写回历史后，下一轮拿到的前提就换了 —— 分数没掉不代表没被污染，")
    print("  只是因为这道题本来就没答对。真实上线必须记录「模型答的」历史并支持人工纠错。")
print()

# ============================================================
line()
print("五、单轮能力有没有被冲掉：第 28 课留出集 10 条")
line()
print()
P28 = L28.load_params(CKPT28)
space28 = Q28.build_space()
ok_new = 0
ok_old = 0
for p in te_pairs28:
    pred_new = L.generate_answer([], p["q"], space, P)
    pred_old = L28.generate_answer(p["q"], space28, P28)
    ok_new += (pred_new == p["a"])
    ok_old += (pred_old == p["a"])
print("  第 28 课原模型（问答模型28.json）：%d/10 = %.0f%%" % (ok_old, 100.0 * ok_old / 10))
print("  第 29 课新模型（多轮模型29.json） ：%d/10 = %.0f%%" % (ok_new, 100.0 * ok_new / 10))
print("  训练语料里混了 237 道第 28 课单轮题 → 学多轮的同时，单轮没有明显退化。")
print("  如果只用多轮语料训（对照实验见 day29_tune.py），单轮会掉 —— 那叫灾难性遗忘。")
```

### 9.2 真实运行输出

```text
==============================================================================
一、留出对话逐段逐轮（带完整历史 full，贪心解码）
==============================================================================

  E01（3 轮，对 1 轮）
    第1轮 [对] 历史 0 token | 土豆多少钱          标准：土豆 三斤 十元               模型：土豆 三斤 十元
    第2轮 [错] 历史 8 token | 那苹果呢           标准：六元 一斤                  模型：五元 申请 拍照 理赔
    第3轮 [错] 历史16 token | 那番茄呢           标准：五元 一斤                  模型：拍照 理赔 理赔

  E02（3 轮，对 3 轮）
    第1轮 [对] 历史 0 token | 蔬菜发霉了          标准：拍照 发给 团长 理赔            模型：拍照 发给 团长 理赔
    第2轮 [对] 历史10 token | 那苹果呢           标准：拍照 理赔                  模型：拍照 理赔
    第3轮 [对] 历史18 token | 那土豆呢           标准：拍照 理赔                  模型：拍照 理赔

  E03（3 轮，对 2 轮）
    第1轮 [对] 历史 0 token | 什么时候送货         标准：明天 上午 送到 自提点           模型：明天 上午 送到 自提点
    第2轮 [对] 历史 9 token | 那今天呢           标准：今天 晚上 七点 前 送到          模型：今天 晚上 七点 前 送到
    第3轮 [错] 历史20 token | 几点去自提点取        标准：明天 中午 十二点 后 可以 取       模型：明天 上午 送到

  E04（3 轮，对 2 轮）
    第1轮 [对] 历史 0 token | 没货了怎么办         标准：可以 补发 或者 退款            模型：可以 补发 或者 退款
    第2轮 [对] 历史10 token | 那苹果呢           标准：补发 或者 退款               模型：补发 或者 退款
    第3轮 [错] 历史19 token | 退款多久到账         标准：三个 工作日 内 原路 退回         模型：减 有 团长 团长 团长 团长 团长 团长 找 电话 团长 团长

==============================================================================
二、三把尺子：逐轮命中 / 追问命中 / 整段命中
==============================================================================

  集合     段数       逐轮命中       追问命中       整段全对         首轮命中
  ------------------------------------------------------------------------
  训练集    12       29/35 = 82.9% 17/23 = 73.9% 7/12 = 58.3% 12/12
  留出集    4        8/12 = 66.7% 4/8 = 50.0% 1/4 = 25.0%  4/4

  留出集按轮次拆开：
    第 1 轮：4/4 = 100.0%
    第 2 轮：3/4 = 75.0%
    第 3 轮：1/4 = 25.0%

  口径说明：逐轮命中 = 每一轮单独算一次；整段命中 = 一段 3 轮全对才算 1 段。
  同一份答案，逐轮能报出 8/12，整段只有 1/4 —— 汇报时必须写清用哪把尺子。

==============================================================================
三、历史管理策略对比（同一个模型，只换「喂多少历史」）
==============================================================================

  策略                         平均历史 token   逐轮命中         追问命中         整段全对         首轮
  ----------------------------------------------------------------------------------------
  full 全留                    9.2          8/12 = 67%   4/8 = 50%    1/4          4/4
  last2 最近 2 轮               9.2          8/12 = 67%   4/8 = 50%    1/4          4/4
  last1 最近 1 轮               6.1          8/12 = 67%   4/8 = 50%    0/4          4/4
  no_history 不带              0.0          6/12 = 50%   2/8 = 25%    0/4          4/4
  questions_only 只留问题        5.7          4/12 = 33%   0/8 = 0%     0/4          4/4
  budget=24 token            9.2          8/12 = 67%   4/8 = 50%    1/4          4/4
  budget=16 token            6.8          7/12 = 58%   3/8 = 38%    0/4          4/4
  budget=10 token            5.2          9/12 = 75%   5/8 = 62%    1/4          4/4

  看四行就够：
    ① full vs no_history：带完整历史时追问 4/8，不带历史 2/8 —— 历史确实在起作用。
    ② last1 省了 1/3 历史 token（9.2→6.1），但 E02 第 3 轮答错了：
       它只看得到上一轮「那苹果呢→拍照理赔」，看不到第 1 轮「蔬菜发霉了」这个理赔话题；
       full 留了 18 token 历史，靠第 1 轮认出这是理赔话题 → 答对。
       同时 last1 反而救回了 E01 第 3 轮（丢掉了第 1 轮「番茄」的干扰，答对「五元 一斤」）——
       所以逐轮仍是 8/12，但整段从 1/4 掉到 0/4：砍历史有得有失，不是单向变好。
    ③ budget=10 逐轮 9/12 反而比 full 的 8/12 高，但这是取舍：
       它救回了 E01 第 3 轮、E03 第 3 轮（长历史下被带歪的单轮题），
       却丢了 E02 第 3 轮（需要两轮历史）—— 上下文不是越多越好，也不是越短越好。
    ④ questions_only：把答案清空，模板变成 <Q> 问 <A> <EOS>，模型训练时没见过，追问 0/8。

==============================================================================
四、错误累积：历史里放标准答案 vs 放模型自己答的
==============================================================================

  历史来源                           逐轮命中         追问命中         整段全对
  ------------------------------------------------------------------
  标准答案（隔离变量）                     8/12         4/8          1/4
  模型自己答的（真实上线）                   8/12         4/8          1/4

  模型自己答错之后，错答案会被写进历史，后面的追问跟着歪。
  逐轮对照（只要预测词变了就列出来，不管对错）：
    E01 第3轮「那番茄呢」：
      标准历史 → 「拍照 理赔 理赔」（错）
      自答历史 → 「当天」（错）
  本次逐轮总分没变（都是 8/12），但上面这 1 轮的答案已经变了：
  上一轮的错答案被写回历史后，下一轮拿到的前提就换了 —— 分数没掉不代表没被污染，
  只是因为这道题本来就没答对。真实上线必须记录「模型答的」历史并支持人工纠错。

==============================================================================
五、单轮能力有没有被冲掉：第 28 课留出集 10 条
==============================================================================

  第 28 课原模型（问答模型28.json）：4/10 = 40%
  第 29 课新模型（多轮模型29.json） ：4/10 = 40%
  训练语料里混了 237 道第 28 课单轮题 → 学多轮的同时，单轮没有明显退化。
  如果只用多轮语料训（对照实验见 day29_tune.py），单轮会掉 —— 那叫灾难性遗忘。
```

### 9.3 代码拆解：读表要读出的五件事

**① 三把尺子，同一份答案三个数。**

| 尺子 | 口径 | 留出集 | 训练集 |
|---|---|---|---|
| 逐轮命中 | 12 轮里答对几轮 | 8/12 = 66.7% | 29/35 = 82.9% |
| 追问命中 | 第 2 轮起 8 轮里答对几轮 | 4/8 = 50.0% | 17/23 = 73.9% |
| 整段全对 | 一段 3 轮全对才算 1 段 | 1/4 = 25.0% | 7/12 = 58.3% |
| 首轮命中 | 每段第 1 轮（单轮题） | 4/4 | 12/12 |

汇报时必须写清用哪把尺子：**说「66.7%」和说「25%」说的可以是同一份答案。** 第 6 节手算过：每轮 66.7% 独立时，3 轮全对 ≈ 29.6%，实测 25.0%，对得上。

**② `full` vs `no_history`：历史确实在起作用，而且只对追问起作用。**

- 追问命中：`full` 4/8 vs `no_history` 2/8。
- 首轮命中两边都是 4/4——第 1 轮本来就没有历史，有没有 history 不影响。
- 不带历史时，E02 第 2 轮「那 苹果 呢」被答成「拍照 发给 团长 理赔」（把第 1 轮的长答案照抄一遍），E04 第 2 轮被答成「拍照 发给 团长 理赔」——它根本不知道自己在追问什么。

**③ `last1`：逐轮仍是 8/12，但整段从 1/4 掉到 0/4。**

`last1` 平均历史 9.2 → 6.1 token，省了约 1/3。代价是 E02 第 3 轮「那 土豆 呢」答错：它只看得到上一轮「那苹果呢 → 拍照理赔」（8 token），看不到第 1 轮「蔬菜发霉了」这个理赔话题的源头；`full` 留了 18 token，靠第 1 轮认出这是理赔话题 → 答对。

同时 `last1` 反而**救回了 E01 第 3 轮**（「那 番茄 呢」）：丢掉第 1 轮「土豆」的干扰后，它答对「五元 一斤」。所以逐轮分数没变（8/12），但整段从 1/4 变 0/4。**砍历史有得有失，不是单向变好。**

**④ `budget=10` 逐轮 9/12 比 `full` 的 8/12 还高，但不能说「越短越好」。**

它救回了 E01 第 3 轮、E03 第 3 轮——这两题都是「长历史下被带歪的单轮题」（历史为 0 token 时它们本来是答对的）；却丢了 E02 第 3 轮（需要两轮历史才能答对）。**上下文不是越多越好，也不是越短越好，是在「带歪」和「忘事」之间取舍。**

**⑤ 错误累积：分数没变，不代表没被污染。**

第四组实验：历史里放标准答案 vs 放模型自己答的。两种历史下总分完全一样（8/12、4/8、1/4），但逐轮对照发现 E01 第 3 轮的答案已经变了：

```text
E01 第3轮「那番茄呢」：
  标准历史 → 「拍照 理赔 理赔」（错）
  自答历史 → 「当天」（错）
```

为什么？因为 E01 第 2 轮模型答错了（「五元 申请 拍照 理赔」），这个错答案被写回历史，第 3 轮拿到的前提就换了，答案跟着从「拍照 理赔 理赔」变成「当天」。**这道题本来就没答对，所以总分上看不出差别——但「错滚雪球」确实发生了。** 真实上线必须记录「模型答的」历史，并支持人工纠错/重答。

**⑥ 一个必须诚实交代的口径：留出是「按整段留出」，不是「按轮留出」。**

留出 12 轮里有 6 轮（那 苹果 呢 → 六元 一斤、那 番茄 呢 → 五元 一斤、那 土豆 呢 → 拍照 理赔、什么时候 送货、那 今天 呢、那 苹果 呢 → 补发 或者 退款）在训练集的某一段里**逐字出现过**——因为追问轮的答案本身高度模板化，换个话题前缀，答案文字相同。所以「留出」保证的是**整段对话没出现过**，不是**每一轮都没见过**。第 13 节的 54 项自检专门量了这件事：重合的 6 轮 4/6，不重合的 6 轮也是 4/6——**重合没有抬高分数**，但这个口径必须自己先说清楚，别等别人问。

**⑦ 单轮没丢。** 第 28 课留出集 10 条：原模型 4/10，新模型 4/10。混进来的 237 道单轮题起了作用（对照见第 11 节）。

### 9.4 小自测

**问 1：** 同一个模型、同一份留出集，`full` 与 `last1` 的逐轮命中都是 8/12，能不能说「两种策略一样好」？

**答 1：** 不能。逐轮都是 8/12，但答对的不是同一批题：`last1` 丢了 E02 第 3 轮、救回 E01 第 3 轮；整段全对从 1/4 掉到 0/4。**逐轮分数相同 ≠ 行为相同**，还要看整段命中和具体错在哪。

**问 2：** `no_history` 逐轮 6/12 = 50%，为什么还比 `questions_only` 的 4/12 高？

**答 2：** `questions_only` 把历史里的答案清空，模板变成 `<Q> 问 <A> <EOS>`，多了「空的 `<A> <EOS>`」——训练时从没见过这种格式，模型被格式带懵，连第 2、3 轮的问题都答不出来（追问 0/8）。`no_history` 至少还是模型熟悉的单轮模板，虽然答不对追问，但能蒙对一些。

---

## 十、第 6 步：数学补课 —— 六个算式全手算

**这一步解决什么问题：** 本课所有数字背后都是同一套小学算术：加法数 token、乘法算概率、除法算命中率、对数算交叉熵。这一步把六个算式全部手算一遍，再用 `Fraction`（精确分数）和真实模型核对，**不让「0.1 + 0.2 = 0.30000000000000004」这类脏值混进来**。

**新增或改动了什么：** 新增 `day29_handcalc.py`：① token 计数；② 一段 3 轮对话的手算连乘；③ 真实模型在 E02 上的逐 token 概率连乘；④ 逐轮命中率 vs 整段命中率对照表；⑤ 截断预算逐步丢整轮；⑥ 自注意力打分对数的 n² 表。

**验证点是什么：** E01 三轮各 8 token 共 24；手算 0.9×0.8×0.9×0.8×0.7×0.9×0.8 = 0.2612736（CE 1.342187、PPL 3.8274）；真实模型 E02 整段概率 0.171970、PPL 1.1736；预算 32 丢 5 轮剩 3 轮 32 token。

### 10.1 完整可运行代码：`code/day29_handcalc.py`

```python
# -*- coding: utf-8 -*-
"""
day29_handcalc.py —— 数学补课：多轮对话里的五个算式，全部手算 + 程序核对

  一、上下文有多长：token 数怎么数（一轮 = 问 + 答 + 3 个分隔符）
  二、一段对话的概率 = 每一轮概率连乘（= 每个词概率连乘）
  三、真实模型在 E02 上的连乘：逐 token 概率 → 整段概率 → 交叉熵 → PPL
  四、逐轮命中率 ≠ 整段命中率：3 轮各 80% 全对只有 0.8³ = 51.2%
  五、截断预算怎么算：80 token 砍到 32 要丢几轮；硬切会切出什么
  六、注意力的两两打分：token 数 ×10，计算量 ×100

所有手算都用 Fraction（精确分数），打印小数时再转 float，避免 0.1+0.2 的脏值。
运行：python day29_handcalc.py
"""
import math
from fractions import Fraction

import day29_dialog as D
import day29_context as C
import day29_lm as L


def line(ch="=", n=78):
    print(ch * n)


def frac_mul(xs):
    """一串小数（用字符串转 Fraction）精确相乘"""
    p = Fraction(1)
    for x in xs:
        p *= Fraction(str(x))
    return p


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(L.CKPT29)
te = D.split_sessions("test")

# ============================================================
line()
print("一、上下文 token 数怎么数")
line()
print()
print("  公式：一轮的 token 数 = 问题词数 + 答案词数 + 3（<Q> <A> <EOS>）")
print("        当前这一问的前缀 = 前面所有轮 + 问题词数 + 2（<Q> <A>）")
print()
s = te[0]
h = []
for t, turn in enumerate(s["turns"], 1):
    pref = D.encode_turn(h, turn["q"])
    print("  %s 第%d轮「%s」" % (s["id"], t, " ".join(turn["q"])))
    print("    问题 %d 词 + 答案 %d 词 + 3 = 本轮 %d token；前缀 = 历史 %d + 问题 %d + 2 = %d token"
          % (len(turn["q"]), len(turn["a"]), C.count_turn_tokens(C.Turn(turn["q"], turn["a"])),
             C.count_history_tokens(h), len(turn["q"]), len(pref)))
    h.append(C.Turn(turn["q"], turn["a"]))
print("  三段拼起来一共 %d token（= 前面三轮各自的本轮 token 之和）"
      % C.count_history_tokens(h))
print()

# ============================================================
line()
print("二、手算：一段 3 轮对话的概率 = 每一轮连乘")
line()
print()
# 假设每轮每个答案词的概率（数字好算）
probs = [[0.9, 0.8, 0.9], [0.8, 0.7], [0.9, 0.8]]
turn_ps = [frac_mul(ps) for ps in probs]
total = frac_mul([])
for tp in turn_ps:
    total *= tp
print("  假设第 1 轮 3 个词概率 0.9 / 0.8 / 0.9：0.9×0.8×0.9 = %s = %.6f"
      % (turn_ps[0], float(turn_ps[0])))
print("  假设第 2 轮 2 个词概率 0.8 / 0.7    ：0.8×0.7 = %s = %.6f"
      % (turn_ps[1], float(turn_ps[1])))
print("  假设第 3 轮 2 个词概率 0.9 / 0.8    ：0.9×0.8 = %s = %.6f"
      % (turn_ps[2], float(turn_ps[2])))
print("  整段全对概率 = 三轮相乘 = %s = %.7f" % (total, float(total)))
ce = -math.log(float(total))
print("  交叉熵 CE = −ln(%.7f) = %.6f" % (float(total), ce))
print("  困惑度 PPL = exp(CE) = %.4f（= 1 ÷ 几何平均每题概率）" % math.exp(ce))
print()
print("  对比：只算第 1 轮（单轮）是 %.6f；加上第 2、3 轮后只剩 %.6f，"
      % (float(turn_ps[0]), float(total)))
print("  多轮整段命中天然比单轮低 —— 所以评估必须分开报「逐轮」和「整段」。")
print()

# ============================================================
line()
print("三、真实模型在 E02 上的连乘（读取 多轮模型29.json）")
line()
print()
s = te[1]   # E02：3 轮全对
h = []
grand_ce = 0.0
grand_tokens = 0
for t, turn in enumerate(s["turns"], 1):
    base = D.encode_turn(h, turn["q"])
    target_seq = turn["a"] + [D.EOS]
    turn_ce = 0.0
    ps = []
    for k, tok in enumerate(target_seq):
        pref = base + target_seq[:k]
        p, loss, _ = L.forward(pref, space, P, idx[tok])
        turn_ce += loss
        ps.append(p[idx[tok]])
    prob = math.exp(-turn_ce)
    grand_ce += turn_ce
    grand_tokens += len(target_seq)
    print("  第%d轮「%s」：%d 个目标（含 <EOS>），逐个概率 %s"
          % (t, " ".join(turn["q"]), len(target_seq),
             " / ".join("%.4f" % x for x in ps)))
    print("      CE 合计 %.6f → 本轮概率 %.6f；累计整段概率 %.6f"
          % (turn_ce, prob, math.exp(-grand_ce)))
    h.append(C.Turn(turn["q"], turn["a"]))
print("  整段 3 轮：%d 个目标，CE 合计 %.6f，整段概率 %.6f，平均 CE %.6f，PPL %.4f"
      % (grand_tokens, grand_ce, math.exp(-grand_ce), grand_ce / grand_tokens,
         math.exp(grand_ce / grand_tokens)))
print("  手算核对：exp(-%.6f) = %.6f（与连乘结果一致）" % (grand_ce, math.exp(-grand_ce)))
print()

# ============================================================
line()
print("四、逐轮命中率 ≠ 整段命中率")
line()
print()
print("  假设每一轮答对的概率都是 p，3 轮互相独立，整段全对 = p×p×p：")
print("  %-8s %-12s %-12s %-12s %-12s" % ("p", "1 轮", "2 轮", "3 轮", "4 轮"))
print("  " + "-" * 56)
for p in ("0.9", "0.8", "0.7", "0.5"):
    pf = Fraction(p)
    print("  %-8s %-12s %-12s %-12s %-12s"
          % (p, "%.4f" % float(pf), "%.4f" % float(pf ** 2),
             "%.4f" % float(pf ** 3), "%.4f" % float(pf ** 4)))
print()
print("  本课留出集实测：逐轮 8/12 = %.1f%%，按独立假设计算 3 轮整段 ≈ %.1f%%；"
      % (100.0 * 8 / 12, 100.0 * (8 / 12) ** 3))
print("  实测整段 1/4 = 25.0% —— 对得上，说明「整段命中」不是模型突然变差，是尺子更严。")
print()

# ============================================================
line()
print("五、截断预算怎么算：80 token 砍到 32 要丢几轮")
line()
print()
long_h = C.make_long_history()
costs = [C.count_turn_tokens(t) for t in long_h]
print("  8 轮长对话每轮 token：%s，合计 %d" % (costs, sum(costs)))
print("  %-12s %-10s %-10s %s" % ("预算", "丢掉轮数", "剩余轮数", "剩余 token 变化"))
print("  " + "-" * 62)
for budget in (32, 24, 16, 10):
    kept = C.manage_history(long_h, policy="budget", budget=budget)
    dropped = len(long_h) - len(kept)
    remain = C.count_history_tokens(kept)
    # 逐步丢的过程
    steps = []
    tmp = list(long_h)
    while tmp and C.count_history_tokens(tmp) > budget:
        tmp.pop(0)
        steps.append(C.count_history_tokens(tmp))
    print("  %-12s %-10d %-10d %s" % ("budget=%d" % budget, dropped, len(kept),
                                     " → ".join(str(x) for x in steps)))
print()
print("  关键：一次丢「一整轮」。如果把拼好的 token 串从左边硬切：")
print("    只剩 12 token 时 → %s" % " ".join(C.cut_mid_turn(long_h, 12)))
print("    开头是「地址 <EOS>」：既不是 <Q>，也不是完整一轮，模板坏了。")
print()

# ============================================================
line()
print("六、注意力的两两打分：token 数 ×10，计算量 ×100")
line()
print()
print("  自注意力里每个词都要和每个词打分：n 个词 → n×n 对（含自己）。")
print("  %-14s %-12s %-14s %s" % ("前缀 token 数", "打分对数", "比 10 词多", "场景"))
print("  " + "-" * 62)
for n, scene in ((10, "单轮 1 问 1 答"), (15, "2 轮对话"), (30, "3 轮对话"),
                 (85, "8 轮长历史 + 当前问"), (100, "约 10 轮"), (1000, "几十轮")):
    print("  %-14d %-12d %-14s %s"
          % (n, n * n, "%.0f 倍" % ((n * n) / 100.0) if n >= 10 else "—", scene))
print()
print("  读法：8 轮历史 85 token 的打分对数是 15 token 的 %.1f 倍；"
      % ((85 * 85) / (15 * 15)))
print("  这就是为什么真实系统一定要做「历史截断 / 摘要」—— 不是模型记不住，是算不起。")
```

### 10.2 真实运行输出

```text
==============================================================================
一、上下文 token 数怎么数
==============================================================================

  公式：一轮的 token 数 = 问题词数 + 答案词数 + 3（<Q> <A> <EOS>）
        当前这一问的前缀 = 前面所有轮 + 问题词数 + 2（<Q> <A>）

  E01 第1轮「土豆 多少钱」
    问题 2 词 + 答案 3 词 + 3 = 本轮 8 token；前缀 = 历史 0 + 问题 2 + 2 = 4 token
  E01 第2轮「那 苹果 呢」
    问题 3 词 + 答案 2 词 + 3 = 本轮 8 token；前缀 = 历史 8 + 问题 3 + 2 = 13 token
  E01 第3轮「那 番茄 呢」
    问题 3 词 + 答案 2 词 + 3 = 本轮 8 token；前缀 = 历史 16 + 问题 3 + 2 = 21 token
  三段拼起来一共 24 token（= 前面三轮各自的本轮 token 之和）

==============================================================================
二、手算：一段 3 轮对话的概率 = 每一轮连乘
==============================================================================

  假设第 1 轮 3 个词概率 0.9 / 0.8 / 0.9：0.9×0.8×0.9 = 81/125 = 0.648000
  假设第 2 轮 2 个词概率 0.8 / 0.7    ：0.8×0.7 = 14/25 = 0.560000
  假设第 3 轮 2 个词概率 0.9 / 0.8    ：0.9×0.8 = 18/25 = 0.720000
  整段全对概率 = 三轮相乘 = 20412/78125 = 0.2612736
  交叉熵 CE = −ln(0.2612736) = 1.342187
  困惑度 PPL = exp(CE) = 3.8274（= 1 ÷ 几何平均每题概率）

  对比：只算第 1 轮（单轮）是 0.648000；加上第 2、3 轮后只剩 0.261274，
  多轮整段命中天然比单轮低 —— 所以评估必须分开报「逐轮」和「整段」。

==============================================================================
三、真实模型在 E02 上的连乘（读取 多轮模型29.json）
==============================================================================

  第1轮「蔬菜 发霉 了」：5 个目标（含 <EOS>），逐个概率 0.9796 / 0.9908 / 0.9870 / 0.9942 / 0.9999
      CE 合计 0.048876 → 本轮概率 0.952299；累计整段概率 0.952299
  第2轮「那 苹果 呢」：3 个目标（含 <EOS>），逐个概率 0.7757 / 0.9263 / 0.9932
      CE 合计 0.337289 → 本轮概率 0.713703；累计整段概率 0.679658
  第3轮「那 土豆 呢」：3 个目标（含 <EOS>），逐个概率 0.7932 / 0.9774 / 0.3264
      CE 合计 1.374270 → 本轮概率 0.253024；累计整段概率 0.171970
  整段 3 轮：11 个目标，CE 合计 1.760435，整段概率 0.171970，平均 CE 0.160040，PPL 1.1736
  手算核对：exp(-1.760435) = 0.171970（与连乘结果一致）

==============================================================================
四、逐轮命中率 ≠ 整段命中率
==============================================================================

  假设每一轮答对的概率都是 p，3 轮互相独立，整段全对 = p×p×p：
  p        1 轮          2 轮          3 轮          4 轮         
  --------------------------------------------------------
  0.9      0.9000       0.8100       0.7290       0.6561      
  0.8      0.8000       0.6400       0.5120       0.4096      
  0.7      0.7000       0.4900       0.3430       0.2401      
  0.5      0.5000       0.2500       0.1250       0.0625      

  本课留出集实测：逐轮 8/12 = 66.7%，按独立假设计算 3 轮整段 ≈ 29.6%；
  实测整段 1/4 = 25.0% —— 对得上，说明「整段命中」不是模型突然变差，是尺子更严。

==============================================================================
五、截断预算怎么算：80 token 砍到 32 要丢几轮
==============================================================================

  8 轮长对话每轮 token：[9, 9, 9, 10, 11, 10, 12, 10]，合计 80
  预算           丢掉轮数       剩余轮数       剩余 token 变化
  --------------------------------------------------------------
  budget=32    5          3          71 → 62 → 53 → 43 → 32
  budget=24    6          2          71 → 62 → 53 → 43 → 32 → 22
  budget=16    7          1          71 → 62 → 53 → 43 → 32 → 22 → 10
  budget=10    7          1          71 → 62 → 53 → 43 → 32 → 22 → 10

  关键：一次丢「一整轮」。如果把拼好的 token 串从左边硬切：
    只剩 12 token 时 → 地址 <EOS> <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS>
    开头是「地址 <EOS>」：既不是 <Q>，也不是完整一轮，模板坏了。

==============================================================================
六、注意力的两两打分：token 数 ×10，计算量 ×100
==============================================================================

  自注意力里每个词都要和每个词打分：n 个词 → n×n 对（含自己）。
  前缀 token 数     打分对数         比 10 词多        场景
  --------------------------------------------------------------
  10             100          1 倍            单轮 1 问 1 答
  15             225          2 倍            2 轮对话
  30             900          9 倍            3 轮对话
  85             7225         72 倍           8 轮长历史 + 当前问
  100            10000        100 倍          约 10 轮
  1000           1000000      10000 倍        几十轮

  读法：8 轮历史 85 token 的打分对数是 15 token 的 32.1 倍；
  这就是为什么真实系统一定要做「历史截断 / 摘要」—— 不是模型记不住，是算不起。
```

### 10.3 代码拆解：每一步在算什么

**一、token 计数（加法）。** E01 三轮：第 1 轮 2 词问 + 3 词答 + 3 = 8 token，前缀 0 + 2 + 2 = 4；第 2 轮 3 + 2 + 3 = 8 token，前缀 8 + 3 + 2 = 13；第 3 轮 8 token，前缀 16 + 3 + 2 = 21。三轮合计 8 + 8 + 8 = 24 token。

**二、手算连乘（乘法 + 对数）。** 假设第 1 轮 3 个词概率 0.9 / 0.8 / 0.9：

- 第 1 轮：0.9 × 0.8 × 0.9 = 0.648 = 81/125
- 第 2 轮：0.8 × 0.7 = 0.56 = 14/25
- 第 3 轮：0.9 × 0.8 = 0.72 = 18/25
- 整段：0.648 × 0.56 × 0.72 = 20412/78125 = **0.2612736**
- 交叉熵 CE = −ln(0.2612736) = **1.342187**
- 困惑度 PPL = e^1.342187 = **3.8274**

为什么用 `Fraction`？`Fraction("0.9")` 存的是 9/10，乘出来是精确分数，打印时再转小数，不会出现浮点误差。**手算课的标准做法：先精确算，再转小数。**

**三、真实模型 E02 的连乘。** E02 是留出集里 3 轮全对的那一段：

| 轮 | 问题 | 目标个数（含 `<EOS>`） | 逐个概率 | 本轮概率 | 累计整段概率 |
|---|---|---|---|---|---|
| 1 | 蔬菜 发霉 了 | 5 | 0.9796 / 0.9908 / 0.9870 / 0.9942 / 0.9999 | 0.952299 | 0.952299 |
| 2 | 那 苹果 呢 | 3 | 0.7757 / 0.9263 / 0.9932 | 0.713703 | 0.679658 |
| 3 | 那 土豆 呢 | 3 | 0.7932 / 0.9774 / 0.3264 | 0.253024 | 0.171970 |

整段 11 个目标，CE 合计 1.760435 → 整段概率 e^(−1.760435) = **0.171970**；平均 CE = 1.760435 ÷ 11 = 0.160040 → PPL = e^0.160040 = **1.1736**。

注意第 3 轮最后一个概率只有 **0.3264**——那是猜 `<EOS>` 的概率。模型虽然答对了，但对「该不该停笔」只有三成把握。**答对 ≠ 有信心。**

**四、逐轮命中 ≠ 整段命中。** p = 0.9 时 3 轮 0.7290，4 轮 0.6561；p = 0.8 时 3 轮 0.5120；p = 0.5 时 4 轮只剩 0.0625。留出集逐轮 8/12 = 66.7%，(0.667)³ ≈ 29.6%，实测整段 25.0%。

**五、截断预算。** 8 轮每轮 [9, 9, 9, 10, 11, 10, 12, 10]，合计 80：

| 预算 | 丢掉轮数 | 剩余轮数 | 剩余 token 变化 |
|---|---|---|---|
| 32 | 5 | 3 | 71 → 62 → 53 → 43 → 32 |
| 24 | 6 | 2 | 71 → 62 → 53 → 43 → 32 → 22 |
| 16 | 7 | 1 | … → 22 → 10 |
| 10 | 7 | 1 | … → 22 → 10 |

「剩余 token 变化」那一列就是 `while` 循环每转一圈的数：71 = 80 − 9，62 = 71 − 9，……每丢一轮减一次。硬切 12 token 得到的开头是「地址 `<EOS>`」，模板坏了。

**六、自注意力 n²。** 10 词 100 对、15 词 225 对、30 词 900 对、85 词 7225 对、100 词 10000 对、1000 词 100 万对。8 轮历史 85 token 的打分对数是 15 token（2 轮）的 **32.1 倍**。

### 10.4 小自测

**问 1：** 一段 2 轮对话，每轮答案（含 `<EOS>`）的概率是 0.9、0.8 和 0.8、0.7，整段概率、CE、PPL 各是多少？

**答 1：** 0.9 × 0.8 × 0.8 × 0.7 = 0.4032；CE = −ln(0.4032) = 0.908323；PPL = e^0.908323 = 2.4802（= 1 ÷ 0.4032）。

**问 2：** 为什么「平均 CE」要除以目标个数，而不是除以轮数？

**答 2：** 交叉熵是对「每一个被猜的词」算的。E02 三轮共 11 个目标（含 `<EOS>`），CE 合计 1.760435 是 11 个词加起来的总损失，平均到每个词要除以 11 才是 0.160040；除以轮数 3 得到的是「每轮平均损失」，口径不同，PPL 也不能那样算。

---

## 十一、第 7 步：三个对照实验 —— 什么真的有用

**这一步解决什么问题：** 正题模型是「混合语料 + lr 0.02 + 60 轮 + 热启动」训出来的。哪一项是真的有用、哪一项只是碰巧？用同一套代码每次只改一个变量，把因果看清楚。

**新增或改动了什么：** 新增 `day29_tune.py`，三个实验：

1. **无关历史越加越多**（只推理，不重训）：在 4 道单轮题前面塞 0 / 1 / 2 / 3 / 5 轮不相关的历史，看答对几题。
2. **微调学习率**：0.05 / 0.02 / 0.01，各 10 轮，从第 28 课存档热启动，看单轮能力保不保得住。
3. **语料配比**：只训多轮 170 题 × 20 轮 vs 混合 407 题 × 60 轮（正题）。

**验证点是什么：** 无关历史 k=0 时 4/4，k=1 起直接 0/4；lr=0.05 把单轮打到 3/10、多轮逐轮 2/12，lr=0.02/0.01 保住 4/10 与 4/12；只训多轮单轮留出掉到 2/10。

### 11.1 完整可运行代码：`code/day29_tune.py`

```python
# -*- coding: utf-8 -*-
"""
day29_tune.py —— 三个对照实验：无关历史、微调学习率、语料配比

正题模型（多轮模型29.json）是「混合语料 + lr 0.02 + 60 轮 + 热启动」训出来的。
这一节用同一套代码改一个变量，看清「什么真的有用、什么会帮倒忙」：

  实验 1  无关历史越加越多（推理时，不重训）
          在单轮问题前面塞 0 / 1 / 2 / 3 / 5 轮不相关的历史 → 看答对几题
  实验 2  微调学习率：0.05 / 0.02 / 0.01（各 10 轮，从第 28 课存档热启动）
          看：学多轮的同时，第 28 课单轮能力保不保得住
  实验 3  语料配比：只训多轮 20 轮 vs 混合语料（正题）
          看：不混单轮会发生什么 —— 灾难性遗忘

运行：python day29_tune.py   （约 4 分钟；实验 2/3 现场重训）
"""
import copy
import os
import time

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")
CKPT29 = os.path.join(HERE, "多轮模型29.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
tr = D.split_sessions("train")
te = D.split_sessions("test")
tr_pairs28 = Q28.split_pairs("train")
te_pairs28 = Q28.split_pairs("test")
rows28 = Q28.samples(tr_pairs28)
rows_d = D.samples(tr)
rows_all = rows28 + rows_d
P_main = L.load_params(CKPT29)


def eval_all(P):
    """返回 (单轮留出命中, 多轮逐轮命中, 多轮追问命中, 多轮整段命中)"""
    ok28 = sum(1 for p in te_pairs28
               if L.generate_answer([], p["q"], space, P) == p["a"])
    ev = L.eval_sessions(te, space, P, policy="full")
    return ok28, ev["turn_ok"], ev["follow_ok"], ev["session_ok"]


# ============================================================
line()
print("实验 1：无关历史越加越多（推理时，同一个模型，不重训）")
line()
print()
UNRELATED = [
    C.Turn(D.toks("多少/起送"), D.toks("满/三十/免/运费")),
    C.Turn(D.toks("要/运费/吗"), D.toks("满/三十/免/运费")),
    C.Turn(D.toks("满减/活动/有/吗"), D.toks("满/三十/减/五元")),
    C.Turn(D.toks("怎么/取消/订单"), D.toks("截单/前/可以/取消")),
    C.Turn(D.toks("自提点/在/哪"), D.toks("小区/东门/超市/门口")),
]
first_turns = [s["turns"][0] for s in te]
print("  测试题：4 段留出对话的第 1 轮（都是单轮问题，本来 4/4 全对）")
print("  %-12s %-14s %-10s %s" % ("塞几轮无关历史", "前缀平均 token", "答对", "说明"))
print("  " + "-" * 60)
for k in (0, 1, 2, 3, 5):
    hist = UNRELATED[:k]
    ok, tot_tok = 0, 0
    for turn in first_turns:
        pred = L.generate_answer(hist, turn["q"], space, P_main)
        ok += (pred == turn["a"])
        tot_tok += C.count_context_tokens(hist, turn["q"])
    print("  %-12d %-14.1f %-10s %s"
          % (k, tot_tok / len(first_turns), "%d/4" % ok,
             "无历史" if k == 0 else "前缀被拉长 %d token" % (C.count_history_tokens(hist))))
print()
print("  读法：前缀平均从 4.5 token 涨到 54.5 token，模型要在一堆无关话题里找「当前这句」。")
print("  实测：只要塞 1 轮无关历史（9 token），4/4 就掉成 0/4 —— 不是「越长越差」的渐变，")
print("  是「多了一个不相关的话题」本身就足以把答案带偏。这就是要截断/做摘要的理由。")
print()

# ============================================================
line()
print("实验 2：微调学习率 0.05 / 0.02 / 0.01（各 10 轮，热启动，混合 407 题）")
line()
print()
P0 = L.make_params(warm=True)
base_ok28, base_turn, base_follow, base_sess = eval_all(P0)
print("  热启动、还没再训：单轮留出 %d/10，多轮逐轮 %d/12" % (base_ok28, base_turn))
print()
print("  %-8s %-12s %-14s %-14s %-14s %-12s %s"
      % ("学习率", "混合训练损失", "单轮留出", "多轮逐轮", "多轮追问", "整段", "耗时"))
print("  " + "-" * 84)
for lr in (0.05, 0.02, 0.01):
    t0 = time.time()
    P_lr, hist = L.train_rows(rows_all, space, P0=copy.deepcopy(P0), epochs=10, lr=lr)
    ok28, turn, follow, sess = eval_all(P_lr)
    l28, _ = L.eval_rows(rows28, space, P_lr)
    print("  %-8.2f %-12.4f %-14s %-14s %-14s %-12s %.0f 秒"
          % (lr, hist[-1], "%d/10" % ok28, "%d/12" % turn, "%d/8" % follow,
             "%d/4" % sess, time.time() - t0))
print()
print("  读法：lr=0.05 对「已经训好的模型」太大：10 轮就把单轮留出从 4/10 打到 3/10，")
print("  多轮逐轮从 4/12 打到 2/12；lr=0.02 / 0.01 保住了 4/10 与 4/12。")
print("  注意 10 轮只是短跑：三个学习率下多轮追问都还是 0/8、整段 0/4 —— 热启动时模型还不会")
print("  用历史，10 轮不够它学会；正题用 0.02 跑 60 轮才到 8/12、追问 4/8、整段 1/4。")
print()

# ============================================================
line()
print("实验 3：语料配比 —— 只训多轮 20 轮 vs 混合语料（正题 60 轮）")
line()
print()
t0 = time.time()
P_multi, hist_m = L.train_rows(rows_d, space, P0=copy.deepcopy(P0), epochs=20, lr=0.02)
ok28_m, turn_m, follow_m, sess_m = eval_all(P_multi)
dt = time.time() - t0
ok28_main, turn_main, follow_main, sess_main = eval_all(P_main)
print("  %-26s %-14s %-14s %-14s %-12s %s"
      % ("训练语料", "单轮留出", "多轮逐轮", "多轮追问", "整段", "训练损失"))
print("  " + "-" * 88)
print("  %-26s %-14s %-14s %-14s %-12s %.4f"
      % ("只训多轮 170 题 × 20 轮", "%d/10" % ok28_m, "%d/12" % turn_m,
         "%d/8" % follow_m, "%d/4" % sess_m, hist_m[-1]))
main_loss, _ = L.eval_rows(rows_all, space, P_main)
print("  %-26s %-14s %-14s %-14s %-12s %.4f"
      % ("混合 407 题 × 60 轮（正题）", "%d/10" % ok28_main, "%d/12" % turn_main,
         "%d/8" % follow_main, "%d/4" % sess_main, main_loss))
print("  （只训多轮耗时 %.0f 秒）" % dt)
print()
print("  读法：只训多轮 20 轮，单轮留出从 4/10 掉到 2/10 —— 模型把力气全花在多轮上，")
print("  第 28 课学的单轮模板被压下去了，这就是「灾难性遗忘」（catastrophic forgetting）。")
print("  把 237 道单轮题混回去（407 题 × 60 轮），单轮保持 4/10，多轮也照样学得会。")
print("  诚实说明：这两行有两个变量同时不同（语料配比 + 训练轮数 20 vs 60），")
print("  不能把全部差距都算在「配比」头上；但「只训多轮 → 单轮掉到 2/10」这个方向是清楚的。")
```

### 11.2 真实运行输出

```text
==============================================================================
实验 1：无关历史越加越多（推理时，同一个模型，不重训）
==============================================================================

  测试题：4 段留出对话的第 1 轮（都是单轮问题，本来 4/4 全对）
  塞几轮无关历史      前缀平均 token     答对         说明
  ------------------------------------------------------------
  0            4.5            4/4        无历史
  1            13.5           0/4        前缀被拉长 9 token
  2            23.5           0/4        前缀被拉长 19 token
  3            34.5           0/4        前缀被拉长 30 token
  5            54.5           0/4        前缀被拉长 50 token

  读法：前缀平均从 4.5 token 涨到 54.5 token，模型要在一堆无关话题里找「当前这句」。
  实测：只要塞 1 轮无关历史（9 token），4/4 就掉成 0/4 —— 不是「越长越差」的渐变，
  是「多了一个不相关的话题」本身就足以把答案带偏。这就是要截断/做摘要的理由。

==============================================================================
实验 2：微调学习率 0.05 / 0.02 / 0.01（各 10 轮，热启动，混合 407 题）
==============================================================================

  热启动、还没再训：单轮留出 4/10，多轮逐轮 4/12

  学习率      混合训练损失       单轮留出           多轮逐轮           多轮追问           整段           耗时
  ------------------------------------------------------------------------------------
  0.05     0.7208       3/10           2/12           0/8            0/4          50 秒
  0.02     0.5987       4/10           4/12           0/8            0/4          49 秒
  0.01     0.7185       4/10           4/12           0/8            0/4          49 秒

  读法：lr=0.05 对「已经训好的模型」太大：10 轮就把单轮留出从 4/10 打到 3/10，
  多轮逐轮从 4/12 打到 2/12；lr=0.02 / 0.01 保住了 4/10 与 4/12。
  注意 10 轮只是短跑：三个学习率下多轮追问都还是 0/8、整段 0/4 —— 热启动时模型还不会
  用历史，10 轮不够它学会；正题用 0.02 跑 60 轮才到 8/12、追问 4/8、整段 1/4。

==============================================================================
实验 3：语料配比 —— 只训多轮 20 轮 vs 混合语料（正题 60 轮）
==============================================================================

  训练语料                       单轮留出           多轮逐轮           多轮追问           整段           训练损失
  ----------------------------------------------------------------------------------------
  只训多轮 170 题 × 20 轮          2/10           5/12           2/8            0/4          0.4704
  混合 407 题 × 60 轮（正题）        4/10           8/12           4/8            1/4          0.0620
  （只训多轮耗时 59 秒）

  读法：只训多轮 20 轮，单轮留出从 4/10 掉到 2/10 —— 模型把力气全花在多轮上，
  第 28 课学的单轮模板被压下去了，这就是「灾难性遗忘」（catastrophic forgetting）。
  把 237 道单轮题混回去（407 题 × 60 轮），单轮保持 4/10，多轮也照样学得会。
  诚实说明：这两行有两个变量同时不同（语料配比 + 训练轮数 20 vs 60），
  不能把全部差距都算在「配比」头上；但「只训多轮 → 单轮掉到 2/10」这个方向是清楚的。
```

### 11.3 代码拆解：三个结论

**① 无关历史：不是「越长越差」的渐变，是「多一轮就崩」。**

| 塞几轮无关历史 | 前缀平均 token | 答对 |
|---|---|---|
| 0 | 4.5 | 4/4 |
| 1 | 13.5 | 0/4 |
| 2 | 23.5 | 0/4 |
| 3 | 34.5 | 0/4 |
| 5 | 54.5 | 0/4 |

只要塞 **1 轮**无关历史（9 token），4/4 就掉成 0/4。为什么这么脆？因为这几道题（「土豆多少钱」「蔬菜发霉了」）在训练语料里都是**作为第 1 轮**出现的，前面从来没有挂过别的历史。模型学到的规律是「前缀开头是什么话题，就答什么」，你突然在前面塞一段「多少起送 → 满三十免运费」，它就把当前问题当成对上一轮的追问，答歪了。

**现实启示：** 真实系统里用户经常换话题（「对了，还有个事……」），如果不做**话题切换检测 / 历史清理**，模型会被前面无关的对话一直带偏。截断/摘要不是为了省 token 才做，是为了防带偏。

**② 学习率：微调要用小步。**

| 学习率 | 混合训练损失 | 单轮留出 | 多轮逐轮 | 多轮追问 | 整段 |
|---|---|---|---|---|---|
| 0.05 | 0.7208 | 3/10 | 2/12 | 0/8 | 0/4 |
| 0.02 | 0.5987 | 4/10 | 4/12 | 0/8 | 0/4 |
| 0.01 | 0.7185 | 4/10 | 4/12 | 0/8 | 0/4 |

热启动还没再训时：单轮 4/10、多轮逐轮 4/12。lr=0.05 只跑 10 轮，单轮就掉到 3/10、多轮逐轮掉到 2/12——步子太大，把第 28 课学好的东西冲掉了；0.02 / 0.01 保住了 4/10 与 4/12。

**注意 10 轮只是短跑：** 三个学习率下多轮追问都是 0/8、整段 0/4——热启动时模型还不会用历史，10 轮不够它学会。正题用 0.02 跑 60 轮才到逐轮 8/12、追问 4/8、整段 1/4。**别拿 10 轮的结论去否定 60 轮的正题，也别拿正题的 60 轮去替 10 轮的对照背锅。**

**③ 语料配比：只训多轮，单轮会掉。**

| 训练语料 | 单轮留出 | 多轮逐轮 | 多轮追问 | 整段 | 训练损失 |
|---|---|---|---|---|---|
| 只训多轮 170 题 × 20 轮 | 2/10 | 5/12 | 2/8 | 0/4 | 0.4704 |
| 混合 407 题 × 60 轮（正题） | 4/10 | 8/12 | 4/8 | 1/4 | 0.0620 |

只训多轮，单轮留出从 4/10 掉到 2/10——模型把力气全花在多轮上，第 28 课学的单轮模板被压下去了，这就是**灾难性遗忘**（catastrophic forgetting）。把 237 道单轮题混回去，单轮保持 4/10，多轮也照样学得会。

**诚实说明：** 这两行有两个变量同时不同（语料配比 + 训练轮数 20 vs 60），不能把全部差距都算在「配比」头上；但「只训多轮 → 单轮掉到 2/10」这个方向是清楚的。

### 11.4 小自测

**问 1：** 实验 1 里为什么「不带历史」的 4 道题本来能全对，塞了无关历史反而全错？

**答 1：** 因为那 4 道题在训练数据里都是「第 1 轮」（前缀里没有任何历史）。模型学到的是「看到 `<Q> 问题 <A>` 就直接答」；前面突然多了一段 `<Q> 别的问题 <A> 别的答案 <EOS>`，它就从「单轮模式」被切到了「追问模式」，拿上一轮的话题去答当前的问题。

**问 2：** 为什么正题用 60 轮，而实验 2 只跑 10 轮？

**答 2：** 实验 2 的目的是比「学习率」这一个变量，10 轮已经能看出 lr=0.05 把单轮从 4/10 打到 3/10 的差别，而且三个学习率各 10 轮只需约 50 秒一次；如果各跑 60 轮，要十几分钟，且结论方向不会变。**对照实验的原则：只改一个变量，其余够用就好。**

---

## 十二、第 8 步：八个坑 —— 哪些报错、哪些不报错却更危险

**这一步解决什么问题：** 多轮对话的坑分三类：A 会直接抛异常的（好事，马上知道）；B 不报错但悄悄答歪的（最坑）；C 数字对、结论错的口径坑。这一步把八个坑逐个复现。

**新增或改动了什么：** 新增 `day29_errors.py`：

| 编号 | 坑 | 类型 | 一句话 |
|---|---|---|---|
| 坑 1 | 换会话忘了清空 history | 静默 | 上一位顾客的话题串到下一位 |
| 坑 2 | 按 token 硬切历史 | 静默 | 把某一轮拦腰砍断，模板坏了 |
| 坑 3 | 只留问题不留答案（questions_only） | 静默 | 追问全错 |
| 坑 4 | 把模型自己答错的答案写回 history | 静默 | 错会滚雪球 |
| 坑 5 | 词表外的词被 `forward` 静默跳过 | 静默 / 直接查 KeyError | 模型当没看见 |
| 坑 6 | 拿逐轮命中报喜 | 口径 | 逐轮 66.7%，整段只有 25% |
| 坑 7 | 历史不是越长越好 | 静默 | 长历史把会答的单轮题带歪 |
| 坑 8 | 轮与轮之间忘了 `<EOS>` | 静默 / 策略名写错抛 ValueError | 模板和训练时不一样 |

**验证点是什么：** 同一句「那 苹果 呢」带不同历史答出四种结果；硬切后回答为空；`questions_only` 追问 0/8；错答案写回历史后答「拍照 理赔 理赔」；`idx['西瓜']` 抛 KeyError 但 `forward` 静默跳过；漏 `<EOS>` 答成复读；`policy='last3'` 抛 ValueError。

### 12.1 完整可运行代码：`code/day29_errors.py`

```python
# -*- coding: utf-8 -*-
"""
day29_errors.py —— 八个坑：串台、拦腰截断、丢答案、错滚雪球、OOV、口径、长历史、缺分隔符

本课的坑分三类：
  A. 会直接抛异常的（好事，马上知道）：
     坑 5  直接查词表 idx["西瓜"] → KeyError
     坑 8  传了不认识的策略名 → ValueError
  B. 不报错、但悄悄答歪的（最坑）：
     坑 1  换会话忘了清空 history → 上一位顾客的话题串到下一位
     坑 2  按 token 硬切历史 → 把某一轮拦腰砍断，模板坏了
     坑 3  只留问题不留答案（questions_only）→ 追问全错
     坑 4  把模型自己答错的答案写回 history → 错会滚雪球
     坑 5  词表外的词在 forward 里被静默跳过 → 模型当没看见
     坑 7  历史不是越长越好 → 19 token 历史把会答的单轮题带歪
     坑 8  轮与轮之间忘了 <EOS> → 模板跟训练时不一样，模型懵
  C. 口径错（数字对、结论错）：
     坑 6  拿逐轮命中报喜（66.7%），整段命中只有 25%

运行：python day29_errors.py   （约 10 秒）
"""
import os

import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT29 = os.path.join(HERE, "多轮模型29.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(CKPT29)
te = D.split_sessions("test")
tr = D.split_sessions("train")


def gen_prefix(seq, max_new=12):
    """按给定 token 前缀贪心生成（用来喂「故意弄坏」的模板）"""
    seq = list(seq)
    out = []
    for _ in range(max_new):
        probs, _, _ = L.forward(seq, space, P)
        c = max(range(L.V), key=lambda i: probs[i])
        w = inv[c]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
line()
print("坑 1：换会话忘了清空 history —— 上一位顾客的话题串台")
line()
print()
q_apple = D.toks("那/苹果/呢")
h_price = [C.Turn(D.toks("苹果/价格"), D.toks("苹果/六元/一斤"))]
h_damage = [C.Turn(D.toks("蔬菜/发霉/了"), D.toks("拍照/发给/团长/理赔"))]
h_store = [C.Turn(D.toks("能/放/几天"), D.toks("放/冰箱/两天/内/吃完"))]
for name, hist in (("不带历史（新会话该有的样子）", []),
                   ("带着上一位的价格话题", h_price),
                   ("带着上一位的坏果话题", h_damage),
                   ("带着上一位的保存话题", h_store)):
    ans = L.generate_answer(hist, q_apple, space, P)
    print("  %-26s + 「%s」 → %s" % (name, " ".join(q_apple), " ".join(ans) if ans else "（空）"))
print()
print("  同一句「那苹果呢」，带着不同历史会答出不同东西 —— 这就是串台。")
print("  上线做法：一个用户/一个会话一个 history，新会话必须 history = []。")
print()

# ============================================================
line()
print("坑 2：按 token 硬切历史 —— 把某一轮拦腰砍断")
line()
print()
long_h = C.make_long_history()
good_h = C.manage_history(long_h, policy="budget", budget=16)
bad_prefix = C.cut_mid_turn(long_h, 12) + [D.Q_TOK] + D.toks("那/退款/呢") + [D.A_TOK]
good_prefix = D.encode_turn(good_h, D.toks("那/退款/呢"))
print("  正确做法（budget=16，一次丢一整轮）：")
print("    前缀：%s" % " ".join(good_prefix))
print("    回答：%s" % " ".join(gen_prefix(good_prefix)))
print()
print("  错误做法（cut_mid_turn 硬切只剩 12 token）：")
print("    前缀：%s" % " ".join(bad_prefix))
print("    回答：%s" % " ".join(gen_prefix(bad_prefix)))
print()
print("  硬切后开头是「地址 <EOS>」，既不是 <Q> 也不是完整一轮，模型从没见过这种模板。")
print()

# ============================================================
line()
print("坑 3：只留问题不留答案（questions_only）—— 追问全错")
line()
print()
ev_q = L.eval_sessions(te, space, P, policy="questions_only")
print("  留出集逐轮 %d/%d，追问 %d/%d（正常 full 是 8/12、追问 4/8）"
      % (ev_q["turn_ok"], ev_q["turn_total"], ev_q["follow_ok"], ev_q["follow_total"]))
h1 = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
print("  拼出来的前缀长这样：%s" % " ".join(D.encode_turn(C.manage_history(h1, policy="questions_only"), D.toks("那/土豆/呢"))))
print("  多了 <A> <EOS> 这种「空答案」，训练时从没见过 → 模型直接懵。")
print()

# ============================================================
line()
print("坑 4：把模型自己答错的答案写回 history —— 错会滚雪球")
line()
print()
s = te[1]   # E02：第 1 轮对，第 2 轮 gold 拍照 理赔
h_ok = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
        C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
h_bad = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
         C.Turn(s["turns"][1]["q"], D.toks("六元/一斤"))]   # 人为把第 2 轮答错成价格
q3 = s["turns"][2]["q"]
a_ok = L.generate_answer(h_ok, q3, space, P)
a_bad = L.generate_answer(h_bad, q3, space, P)
print("  E02 第 3 轮问题：%s" % " ".join(q3))
print("  历史里放正确答案（拍照 理赔） → 模型答：%s（%s）"
      % (" ".join(a_ok), "对" if a_ok == s["turns"][2]["a"] else "错"))
print("  历史里放错误答案（六元 一斤） → 模型答：%s（%s）"
      % (" ".join(a_bad), "对" if a_bad == s["turns"][2]["a"] else "错"))
print("  上一轮答错会被写进历史，下一轮拿着错前提继续答 —— 所以真实系统要能「纠错/重答」。")
print()

# ============================================================
line()
print("坑 5：词表外的词 —— 直接查报 KeyError，forward 里却被静默跳过")
line()
print()
try:
    idx["西瓜"]
except Exception as e:
    print("  直接查 idx['西瓜']：%s: %s" % (type(e).__name__, e))
print()
h_price = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
q_ok = D.toks("那/苹果/呢")
q_oov = D.toks("那/西瓜/呢")
a_ok = L.generate_answer(h_price, q_ok, space, P)
a_oov = L.generate_answer(h_price, q_oov, space, P)
print("  带历史问「%s」 → %s" % (" ".join(q_ok), " ".join(a_ok)))
print("  带历史问「%s」 → %s" % (" ".join(q_oov), " ".join(a_oov)))
print("  不报错、不警告：forward 里 `if w in space` 把「西瓜」当没看见。")
print("  上线前必须做 OOV 检查：用户的话里有没有词表外的词？有就兜底话术/转人工。")
print()

# ============================================================
line()
print("坑 6：拿逐轮命中报喜 —— 逐轮 66.7%，整段只有 25%")
line()
print()
ev = L.eval_sessions(te, space, P, policy="full")
print("  逐轮命中：%d/%d = %.1f%%" % (ev["turn_ok"], ev["turn_total"], ev["turn_acc"]))
print("  整段命中：%d/%d = %.1f%%（一段 3 轮全对才算 1 段）"
      % (ev["session_ok"], ev["session_total"], ev["session_acc"]))
print("  训练集逐轮 %.1f%% vs 留出集逐轮 %.1f%% —— 训练集数字不能对外报。"
      % (L.eval_sessions(tr, space, P)["turn_acc"], ev["turn_acc"]))
print()

# ============================================================
line()
print("坑 7：历史不是越长越好 —— 长历史把会答的单轮题带歪")
line()
print()
for s in te:
    if s["id"] == "E04":
        q3 = s["turns"][2]["q"]
        gold = s["turns"][2]["a"]
        h_full = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
                  C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
        a_full = L.generate_answer(h_full, q3, space, P)
        a_none = L.generate_answer([], q3, space, P)
        print("  E04 第 3 轮「%s」，标准答案：%s" % (" ".join(q3), " ".join(gold)))
        print("    不带历史（前缀 %d token）：%s（%s）"
              % (C.count_context_tokens([], q3), " ".join(a_none), "对" if a_none == gold else "错"))
        print("    带 2 轮历史（前缀 %d token）：%s（%s）"
              % (C.count_context_tokens(h_full, q3), " ".join(a_full), "对" if a_full == gold else "错"))
print("  这道题本来就是第 28 课的单轮题，模型会答；塞进 19 token 历史反而答成乱码。")
print("  原因：前缀太长，注意力被摊薄（第 24 课「加权被平均」的同类现象）。")
print()

# ============================================================
line()
print("坑 8：轮与轮之间忘了 <EOS> —— 模板和训练时不一样")
line()
print()
s = te[1]
h2 = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
      C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
q3 = s["turns"][2]["q"]
good_pref = D.encode_turn(h2, q3)
bad_pref = []
for t in h2:
    bad_pref += [D.Q_TOK] + list(t.q) + [D.A_TOK] + list(t.a)      # 故意不加 <EOS>
bad_pref += [D.Q_TOK] + list(q3) + [D.A_TOK]
print("  正确前缀：%s" % " ".join(good_pref))
print("  回答：%s" % " ".join(gen_prefix(good_pref)))
print()
print("  漏 <EOS> 的前缀：%s" % " ".join(bad_pref))
print("  回答：%s" % " ".join(gen_prefix(bad_pref)))
print()
print("  每一轮都必须用 <EOS> 收尾，模板必须和训练时逐字符一致（第 28 课「模板一致性」的延续）。")
print()
try:
    C.manage_history(h2, policy="last3")
except Exception as e:
    print("  附：策略名写错（policy='last3'）会直接报错：%s: %s" % (type(e).__name__, e))
print("  会报错的坑不可怕；真正危险的是 1/2/3/4/5/7/8 这些静默坑和 6 号口径坑。")
```

### 12.2 真实运行输出

```text
==============================================================================
坑 1：换会话忘了清空 history —— 上一位顾客的话题串台
==============================================================================

  不带历史（新会话该有的样子）             + 「那 苹果 呢」 → 拍照 发给 团长 理赔
  带着上一位的价格话题                 + 「那 苹果 呢」 → 拍照 地址
  带着上一位的坏果话题                 + 「那 苹果 呢」 → 拍照 理赔
  带着上一位的保存话题                 + 「那 苹果 呢」 → 两天 内 吃完

  同一句「那苹果呢」，带着不同历史会答出不同东西 —— 这就是串台。
  上线做法：一个用户/一个会话一个 history，新会话必须 history = []。

==============================================================================
坑 2：按 token 硬切历史 —— 把某一轮拦腰砍断
==============================================================================

  正确做法（budget=16，一次丢一整轮）：
    前缀：<Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS> <Q> 那 退款 呢 <A>
    回答：拍照

  错误做法（cut_mid_turn 硬切只剩 12 token）：
    前缀：地址 <EOS> <Q> 自提点 在 哪 <A> 小区 东门 超市 门口 <EOS> <Q> 那 退款 呢 <A>
    回答：

  硬切后开头是「地址 <EOS>」，既不是 <Q> 也不是完整一轮，模型从没见过这种模板。

==============================================================================
坑 3：只留问题不留答案（questions_only）—— 追问全错
==============================================================================

  留出集逐轮 4/12，追问 0/8（正常 full 是 8/12、追问 4/8）
  拼出来的前缀长这样：<Q> 番茄 多少钱 一斤 <A> <EOS> <Q> 那 土豆 呢 <A>
  多了 <A> <EOS> 这种「空答案」，训练时从没见过 → 模型直接懵。

==============================================================================
坑 4：把模型自己答错的答案写回 history —— 错会滚雪球
==============================================================================

  E02 第 3 轮问题：那 土豆 呢
  历史里放正确答案（拍照 理赔） → 模型答：拍照 理赔（对）
  历史里放错误答案（六元 一斤） → 模型答：拍照 理赔 理赔（错）
  上一轮答错会被写进历史，下一轮拿着错前提继续答 —— 所以真实系统要能「纠错/重答」。

==============================================================================
坑 5：词表外的词 —— 直接查报 KeyError，forward 里却被静默跳过
==============================================================================

  直接查 idx['西瓜']：KeyError: '西瓜'

  带历史问「那 苹果 呢」 → 三斤
  带历史问「那 西瓜 呢」 → 五元 一斤
  不报错、不警告：forward 里 `if w in space` 把「西瓜」当没看见。
  上线前必须做 OOV 检查：用户的话里有没有词表外的词？有就兜底话术/转人工。

==============================================================================
坑 6：拿逐轮命中报喜 —— 逐轮 66.7%，整段只有 25%
==============================================================================

  逐轮命中：8/12 = 66.7%
  整段命中：1/4 = 25.0%（一段 3 轮全对才算 1 段）
  训练集逐轮 82.9% vs 留出集逐轮 66.7% —— 训练集数字不能对外报。

==============================================================================
坑 7：历史不是越长越好 —— 长历史把会答的单轮题带歪
==============================================================================

  E04 第 3 轮「退款 多久 到账」，标准答案：三个 工作日 内 原路 退回
    不带历史（前缀 5 token）：三个 工作日 内 原路 退回（对）
    带 2 轮历史（前缀 24 token）：减 有 团长 团长 团长 团长 团长 团长 找 电话 团长 团长（错）
  这道题本来就是第 28 课的单轮题，模型会答；塞进 19 token 历史反而答成乱码。
  原因：前缀太长，注意力被摊薄（第 24 课「加权被平均」的同类现象）。

==============================================================================
坑 8：轮与轮之间忘了 <EOS> —— 模板和训练时不一样
==============================================================================

  正确前缀：<Q> 蔬菜 发霉 了 <A> 拍照 发给 团长 理赔 <EOS> <Q> 那 苹果 呢 <A> 拍照 理赔 <EOS> <Q> 那 土豆 呢 <A>
  回答：拍照 理赔

  漏 <EOS> 的前缀：<Q> 蔬菜 发霉 了 <A> 拍照 发给 团长 理赔 <Q> 那 苹果 呢 <A> 拍照 理赔 <Q> 那 土豆 呢 <A>
  回答：拍照 理赔 拍照 理赔 理赔 或者 退款

  每一轮都必须用 <EOS> 收尾，模板必须和训练时逐字符一致（第 28 课「模板一致性」的延续）。

  附：策略名写错（policy='last3'）会直接报错：ValueError: 未知策略：last3
  会报错的坑不可怕；真正危险的是 1/2/3/4/5/7/8 这些静默坑和 6 号口径坑。
```

### 12.3 代码拆解：三个静默坑最值得记住

**坑 1 串台：同一句「那 苹果 呢」，带不同历史四个答案。**

| 带的历史 | 模型答 |
|---|---|
| 不带历史（新会话该有的样子） | 拍照 发给 团长 理赔 |
| 上一位的价格话题（苹果价格 → 苹果六元一斤） | 拍照 地址 |
| 上一位的坏果话题（蔬菜发霉了 → 拍照发给团长理赔） | 拍照 理赔 |
| 上一位的保存话题（能放几天 → 放冰箱两天内吃完） | 两天 内 吃完 |

**上线做法：一个用户 / 一个会话一个 history，新会话必须 `history = []`。** 如果把 history 做成全局变量，上一位顾客问「那苹果呢」，模型会答出上一位的话题——这在客服系统里是事故。

**坑 4 滚雪球：** E02 第 3 轮「那 土豆 呢」，标准答案「拍照 理赔」。历史里放正确答案 → 模型答「拍照 理赔」（对）；人为把第 2 轮答案改成错误的价格「六元 一斤」→ 模型答「拍照 理赔 理赔」（错）。**上一轮答错会被写回历史，下一轮拿着错前提继续答**，所以真实系统要能纠错/重答，并且日志里要能分清「哪句是用户说的、哪句是模型说的」。

**坑 7 长历史带歪单轮题：** E04 第 3 轮「退款 多久 到账」，标准答案「三个 工作日 内 原路 退回」。

- 不带历史（前缀 5 token）→「三个 工作日 内 原路 退回」（对）。
- 带 2 轮历史（前缀 24 token，其中历史 19 token）→「减 有 团长 团长 团长 团长 团长 团长 找 电话 团长 团长」（错，复读）。

这道题本来就是第 28 课的单轮题，模型明明会答；塞进 19 token 历史反而答成乱码。原因：前缀太长，注意力被摊薄（第 24 课「加权被平均」的同类现象）。**这也是为什么真实产品要做「历史摘要」而不是「把聊天记录全塞进去」。**

**坑 8 漏 `<EOS>`：** 正确前缀（每轮结尾都有 `<EOS>`）→ 回答「拍照 理赔」；漏掉轮间 `<EOS>` → 回答「拍照 理赔 拍照 理赔 理赔 或者 退款」（把两轮答案连在一起复读）。第 28 课「模板必须逐字符一致」的铁律，在多轮里变成了「**轮与轮之间的 `<EOS>` 一个都不能少**」。

**坑 5 的完整口径：** 直接查 `idx['西瓜']` 抛 `KeyError: '西瓜'`（会报错的坑不可怕）；但 `forward` 里 `X = [space[w] for w in prefix if w in space]` 会静默把「西瓜」丢掉——所以带历史问「那 西瓜 呢」得到「五元 一斤」，和不带「西瓜」只问「那 呢」的结果一模一样。**上线前必须做 OOV 检查：用户的话里有没有词表外的词？有就兜底话术或转人工。**

### 12.4 小自测

**问 1：** 下面哪种坑最危险：`idx['西瓜']` 抛 KeyError，还是 `forward` 静默跳过「西瓜」？

**答 1：** 静默跳过更危险。KeyError 当场报错、马上能修；静默跳过时程序照常运行、照常吐出一个看似正常的答案（「五元 一斤」），没人知道模型根本没看见「西瓜」二字，错误会一路流到用户面前。

**问 2：** 坑 6 里「逐轮 66.7%，整段 25%」哪个才是「多轮能力」的主指标？

**答 2：** 主指标是整段全对（1/4 = 25%），因为多轮对话的用户体验是「整段聊完能不能都对」；逐轮 66.7% 是辅助指标，用来看「错在哪一轮」。两个都要报，但**不能只报逐轮**。

---

## 十三、第 9 步：自检 54 项 + 实验报告

**这一步解决什么问题：** 课文里的每个数字都是实跑出来的，但改一行代码、换一个种子，数字就会变。这一步把课文里的关键断言全部写成「自动检查」：对不上就报 FAIL，全部对得上才打印「54 项全通过」。再把所有关键数字汇总成一份可以直接转发的实验报告。

**新增或改动了什么：** 新增 `day29_check.py`（54 项，分五组：语料与词表 14 / 上下文工具箱 11 / 模型与存档 10 / 评估三把尺子 12 / 手算与八个坑 7）和 `day29_report.py`（生成 `code/多轮对话报告.md`，74 行 / 2684 字符）。

**验证点是什么：** 54 / 54 项通过；报告 74 行，含配置、三把尺子、留出逐段逐轮、八种策略、无关历史、六条结论。

### 13.1 完整可运行代码：`code/day29_check.py`

```python
# -*- coding: utf-8 -*-
"""
day29_check.py —— 本课自检清单（54 项）：数字、公式、代码、结论逐条核对

为什么要有这个脚本？
  课文里的每个数字都是实跑出来的，但改一行代码、换一个种子，数字就会变。
  这个脚本把课文里的关键断言全部写成「自动检查」：
  对不上就报 FAIL，全部对得上才打印「54 项全通过」。

运行：python day29_check.py   （约 25 秒，只读存档 多轮模型29.json，不重训）
"""
import math
import os

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")
CKPT29 = os.path.join(HERE, "多轮模型29.json")

passed = 0
total = 0


def check(name, cond, detail=""):
    global passed, total
    total += 1
    if cond:
        passed += 1
        print("  [PASS] %-44s %s" % (name, detail))
    else:
        print("  [FAIL] %-44s %s" % (name, detail))


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(CKPT29)
P28 = L28.load_params(CKPT28)
st = D.stats()
tr = D.split_sessions("train")
te = D.split_sessions("test")

# ============================================================
line()
print("一、语料与词表（14 项）")
line()
check("对话 16 段 = 训练 12 + 留出 4",
      st["n_all"] == 16 and st["n_train"] == 12 and st["n_test"] == 4,
      "%d = %d + %d" % (st["n_all"], st["n_train"], st["n_test"]))
check("训练 35 轮 / 留出 12 轮", st["turns_train"] == 35 and st["turns_test"] == 12,
      "%d / %d" % (st["turns_train"], st["turns_test"]))
check("训练追问 23 轮 / 留出追问 8 轮",
      st["n_follow_train"] == 23 and st["n_follow"] - st["n_follow_train"] == 8,
      "%d / %d" % (st["n_follow_train"], st["n_follow"] - st["n_follow_train"]))
check("词表 134 个 = 第 28 课 132 + 新词 2", len(words) == 134 and len(words) - len(Q28.load_qa()[1]) == 2)
check("老词编号不变（<Q>=0，零钱=131）", idx["<Q>"] == 0 and idx["零钱"] == 131)
check("新词追加在末尾（呢=132，那=133）", idx["呢"] == 132 and idx["那"] == 133)
missing = [w for s in sessions for t in s["turns"] for w in t["q"] + t["a"] if w not in idx]
check("词表覆盖：缺失 0 个词", len(missing) == 0, str(len(missing)))
tr_ids = {s["id"] for s in tr}
te_ids = {s["id"] for s in te}
check("训练/留出会话编号不重叠", not (tr_ids & te_ids))
tr_lines = {tuple(t["q"] + t["a"]) for s in tr for t in s["turns"]}
te_lines = [tuple(t["q"] + t["a"]) for s in te for t in s["turns"]]
overlap = [x for x in te_lines if x in tr_lines]
check("留出 12 轮里有 6 轮与训练轮逐字相同（整段留出，不是逐轮留出）",
      len(overlap) == 6, "%d / 12" % len(overlap))
check("留出 4 段每段都是 3 轮", all(len(s["turns"]) == 3 for s in te))
rows = D.samples(tr)
rows_all = D.samples(tr, mask_question=False)
check("多轮填空题 170 道（mask）", len(rows) == 170, str(len(rows)))
check("不 mask 时 644 道", len(rows_all) == 644, str(len(rows_all)))
rows28 = Q28.samples(Q28.split_pairs("train"))
check("混合语料 407 道 = 237 + 170", len(rows28) + len(rows) == 407,
      "%d + %d = %d" % (len(rows28), len(rows), len(rows28) + len(rows)))
check("词向量 134 个 × 16 维", len(space) == 134 and all(len(v) == 16 for v in space.values()))

# ============================================================
line()
print("二、上下文工具箱（11 项）")
line()
long_h = C.make_long_history()
check("长对话 8 轮 = 80 token", len(long_h) == 8 and C.count_history_tokens(long_h) == 80,
      "%d 轮 / %d token" % (len(long_h), C.count_history_tokens(long_h)))
q_ref = ["那", "退款", "呢"]
check("8 轮历史 + 当前问 → 前缀 85 token", C.count_context_tokens(long_h, q_ref) == 85,
      str(C.count_context_tokens(long_h, q_ref)))
kept_full = C.manage_history(long_h, policy="full")
check("full 留 8 轮 80 token",
      len(kept_full) == 8 and C.count_history_tokens(kept_full) == 80)
kept_l1 = C.manage_history(long_h, policy="last", n=1)
kept_l2 = C.manage_history(long_h, policy="last", n=2)
check("last1 留 1 轮 10 token", len(kept_l1) == 1 and C.count_history_tokens(kept_l1) == 10,
      "%d 轮 / %d token" % (len(kept_l1), C.count_history_tokens(kept_l1)))
check("last2 留 2 轮 22 token", len(kept_l2) == 2 and C.count_history_tokens(kept_l2) == 22,
      "%d 轮 / %d token" % (len(kept_l2), C.count_history_tokens(kept_l2)))
kept_b32 = C.manage_history(long_h, policy="budget", budget=32)
kept_b16 = C.manage_history(long_h, policy="budget", budget=16)
check("budget=32 留 3 轮 32 token",
      len(kept_b32) == 3 and C.count_history_tokens(kept_b32) == 32,
      "%d 轮 / %d token" % (len(kept_b32), C.count_history_tokens(kept_b32)))
check("budget=16 留 1 轮 10 token",
      len(kept_b16) == 1 and C.count_history_tokens(kept_b16) == 10,
      "%d 轮 / %d token" % (len(kept_b16), C.count_history_tokens(kept_b16)))
kept_q = C.manage_history(long_h, policy="questions_only")
check("questions_only 8 轮 50 token",
      len(kept_q) == 8 and C.count_history_tokens(kept_q) == 50,
      "%d 轮 / %d token" % (len(kept_q), C.count_history_tokens(kept_q)))
cut = C.cut_mid_turn(long_h, 12)
check("硬切 12 token：开头是「地址」不是 <Q>", cut[0] == "地址" and cut[0] != D.Q_TOK,
      " ".join(cut[:4]))
before = list(long_h)
C.manage_history(long_h, policy="budget", budget=10)
check("manage_history 不改原历史", long_h == before)
valerr = False
try:
    C.manage_history(long_h, policy="last3")
except ValueError:
    valerr = True
check("未知策略 last3 抛 ValueError", valerr)

# ============================================================
line()
print("三、模型与存档（10 项）")
line()
check("出口 134 = 3 特殊 + 131 真词", L.V == 134 and L.V - 3 == 131)
P0 = L.make_params(warm=True)
check("参数 5430 = block 3152 + 词表头 2278", L.count_params(P0) == 5430,
      "block 3152 + 词表头 %d" % (134 * 16 + 134))
check("热启动：Wg 前 132 行 == 第 28 课存档",
      all(P0["Wg"][i] == P28["Wg"][i] for i in range(132)))
check("热启动：block 参数 == 第 28 课存档",
      all(P0[k] == P28[k] for k in ("Wq", "Wk", "Wv", "Wo", "W1", "b1", "W2", "b2")))
h1 = [C.Turn(D.toks("土豆/多少钱"), D.toks("土豆/三斤/十元"))]
pref = D.encode_turn(h1, D.toks("那/苹果/呢"))
check("E01 第 2 轮前缀 13 token", len(pref) == 13, str(len(pref)))
init_loss = sum(L.forward(pf, space, P0, tg)[1] for pf, tg in (rows28 + rows)) / 407
check("热启动训练前损失 1.9793", abs(init_loss - 1.9793) < 0.0002, "%.4f" % init_loss)
P_reload = L.load_params(CKPT29)
check("存档读回一致（10 个键，Wg 134×16）",
      len(P) == 10 and len(P["Wg"]) == 134 and all(P[k] == P_reload[k] for k in P))
check("E01 第 2 轮贪心答「五元 申请 拍照 理赔」（错，本课核心错例）",
      L.generate_answer(h1, D.toks("那/苹果/呢"), space, P) == ["五元", "申请", "拍照", "理赔"])
_, _, cache = L.forward(pref, space, P, idx["六元"])
G = L.backward(cache, P)
check("一次反向梯度总长度 > 0", math.sqrt(sum(v * v for row in G["Wg"] for v in row)) > 0)
rel_new = {}
for w in D.NEW_WORDS:
    c = idx[w]
    d = math.sqrt(sum((P["Wg"][c][k] - P0["Wg"][c][k]) ** 2 for k in range(16)))
    rel_new[w] = 100.0 * d / math.sqrt(sum(v * v for v in P0["Wg"][c]))
check("新词 Wg 行训练后变化 <2%（那 1.68% / 呢 0.68%）",
      all(v < 2.0 for v in rel_new.values()),
      " / ".join("%s %.2f%%" % (w, rel_new[w]) for w in D.NEW_WORDS))

# ============================================================
line()
print("四、评估三把尺子（12 项）")
line()
ev_full = L.eval_sessions(te, space, P, policy="full")
check("留出 full：逐轮 8/12", ev_full["turn_ok"] == 8 and ev_full["turn_total"] == 12)
check("留出 full：追问 4/8", ev_full["follow_ok"] == 4 and ev_full["follow_total"] == 8)
check("留出 full：整段 1/4", ev_full["session_ok"] == 1 and ev_full["session_total"] == 4)
check("留出 full：首轮 4/4", ev_full["first_ok"] == 4 and ev_full["first_total"] == 4)
check("按轮次：4/4、3/4、1/4",
      ev_full["by_turn"] == {1: (4, 4), 2: (3, 4), 3: (1, 4)})
ev_none = L.eval_sessions(te, space, P, policy="no_history")
check("no_history：逐轮 6/12、追问 2/8", ev_none["turn_ok"] == 6 and ev_none["follow_ok"] == 2,
      "%d/12, 追问 %d/8" % (ev_none["turn_ok"], ev_none["follow_ok"]))
ev_l1 = L.eval_sessions(te, space, P, policy="last", n=1)
check("last1：逐轮 8/12 但整段 0/4", ev_l1["turn_ok"] == 8 and ev_l1["session_ok"] == 0,
      "整段 %d/4" % ev_l1["session_ok"])
ev_q = L.eval_sessions(te, space, P, policy="questions_only")
check("questions_only：逐轮 4/12、追问 0/8", ev_q["turn_ok"] == 4 and ev_q["follow_ok"] == 0)
ev_b10 = L.eval_sessions(te, space, P, policy="budget", budget=10)
check("budget=10：逐轮 9/12（高于 full）", ev_b10["turn_ok"] == 9 and ev_b10["follow_ok"] == 5,
      "%d/12, 追问 %d/8" % (ev_b10["turn_ok"], ev_b10["follow_ok"]))
ev_tr = L.eval_sessions(tr, space, P, policy="full")
check("训练集：逐轮 29/35、整段 7/12", ev_tr["turn_ok"] == 29 and ev_tr["session_ok"] == 7,
      "%d/35, 整段 %d/12" % (ev_tr["turn_ok"], ev_tr["session_ok"]))
te_pairs28 = Q28.split_pairs("test")
ok_new = sum(1 for p in te_pairs28 if L.generate_answer([], p["q"], space, P) == p["a"])
ok_old = sum(1 for p in te_pairs28 if L28.generate_answer(p["q"], Q28.build_space(), P28) == p["a"])
check("第 28 课留出集：新旧模型都是 4/10", ok_new == 4 and ok_old == 4, "%d / %d" % (ok_old, ok_new))
ov_ok = sum(1 for r in ev_full["records"] if tuple(r["q"] + r["gold"]) in tr_lines and r["exact"])
ov_tot = sum(1 for r in ev_full["records"] if tuple(r["q"] + r["gold"]) in tr_lines)
un_ok = ev_full["turn_ok"] - ov_ok
un_tot = ev_full["turn_total"] - ov_tot
check("重合 6 轮 4/6 vs 不重合 6 轮 4/6（重合没抬分）",
      (ov_ok, ov_tot, un_ok, un_tot) == (4, 6, 4, 6),
      "%d/%d vs %d/%d" % (ov_ok, ov_tot, un_ok, un_tot))

# ============================================================
line()
print("五、手算与八个坑（7 项）")
line()
s = te[1]   # E02
h = []
grand_ce = 0.0
ntok = 0
for t in s["turns"]:
    base = D.encode_turn(h, t["q"])
    ts = t["a"] + [D.EOS]
    for k, tok in enumerate(ts):
        _, loss_k, _ = L.forward(base + ts[:k], space, P, idx[tok])
        grand_ce += loss_k
        ntok += 1
    h.append(C.Turn(t["q"], t["a"]))
p_e02 = math.exp(-grand_ce)
check("E02 整段 11 个目标、概率 0.171970",
      ntok == 11 and abs(p_e02 - 0.171970) < 1e-6, "%d 目标 / %.6f" % (ntok, p_e02))
check("E02 PPL 1.1736", abs(math.exp(grand_ce / ntok) - 1.1736) < 0.0002,
      "%.4f" % math.exp(grand_ce / ntok))
hand = 0.9 * 0.8 * 0.9 * 0.8 * 0.7 * 0.9 * 0.8
check("手算连乘 0.2612736", abs(hand - 0.2612736) < 1e-9, "%.7f" % hand)
check("(8/12)^3 = 29.6%", abs((8 / 12) ** 3 - 0.296296) < 0.0001, "%.4f" % ((8 / 12) ** 3))
keyerr = False
try:
    idx["西瓜"]
except KeyError:
    keyerr = True
check("idx['西瓜'] 抛 KeyError", keyerr)
h_price = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
a1 = L.generate_answer(h_price, D.toks("那/苹果/呢"), space, P)
a2 = L.generate_answer(h_price, D.toks("那/西瓜/呢"), space, P)
a3 = L.generate_answer(h_price, D.toks("那/呢"), space, P)
check("OOV「西瓜」被静默跳过（那 西瓜 呢 == 那 呢）", a2 == a3 and a1 != a2,
      "西瓜→%s / 苹果→%s" % (" ".join(a2), " ".join(a1)))
a_dmg = L.generate_answer([C.Turn(D.toks("蔬菜/发霉/了"), D.toks("拍照/发给/团长/理赔"))],
                          D.toks("那/苹果/呢"), space, P)
check("串台：不同历史同一句答出不同结果", a1 != a_dmg,
      "价格历史→%s / 坏果历史→%s" % (" ".join(a1), " ".join(a_dmg)))

line()
print("结果：%d / %d 项通过" % (passed, total))
line()
```

### 13.2 真实运行输出

```text
==============================================================================
一、语料与词表（14 项）
==============================================================================
  [PASS] 对话 16 段 = 训练 12 + 留出 4                       16 = 12 + 4
  [PASS] 训练 35 轮 / 留出 12 轮                            35 / 12
  [PASS] 训练追问 23 轮 / 留出追问 8 轮                         23 / 8
  [PASS] 词表 134 个 = 第 28 课 132 + 新词 2                 
  [PASS] 老词编号不变（<Q>=0，零钱=131）                         
  [PASS] 新词追加在末尾（呢=132，那=133）                         
  [PASS] 词表覆盖：缺失 0 个词                                 0
  [PASS] 训练/留出会话编号不重叠                                 
  [PASS] 留出 12 轮里有 6 轮与训练轮逐字相同（整段留出，不是逐轮留出）           6 / 12
  [PASS] 留出 4 段每段都是 3 轮                               
  [PASS] 多轮填空题 170 道（mask）                            170
  [PASS] 不 mask 时 644 道                               644
  [PASS] 混合语料 407 道 = 237 + 170                       237 + 170 = 407
  [PASS] 词向量 134 个 × 16 维                             
==============================================================================
二、上下文工具箱（11 项）
==============================================================================
  [PASS] 长对话 8 轮 = 80 token                           8 轮 / 80 token
  [PASS] 8 轮历史 + 当前问 → 前缀 85 token                    85
  [PASS] full 留 8 轮 80 token                          
  [PASS] last1 留 1 轮 10 token                         1 轮 / 10 token
  [PASS] last2 留 2 轮 22 token                         2 轮 / 22 token
  [PASS] budget=32 留 3 轮 32 token                     3 轮 / 32 token
  [PASS] budget=16 留 1 轮 10 token                     1 轮 / 10 token
  [PASS] questions_only 8 轮 50 token                  8 轮 / 50 token
  [PASS] 硬切 12 token：开头是「地址」不是 <Q>                    地址 <EOS> <Q> 自提点
  [PASS] manage_history 不改原历史                         
  [PASS] 未知策略 last3 抛 ValueError                      
==============================================================================
三、模型与存档（10 项）
==============================================================================
  [PASS] 出口 134 = 3 特殊 + 131 真词                       
  [PASS] 参数 5430 = block 3152 + 词表头 2278              block 3152 + 词表头 2278
  [PASS] 热启动：Wg 前 132 行 == 第 28 课存档                   
  [PASS] 热启动：block 参数 == 第 28 课存档                     
  [PASS] E01 第 2 轮前缀 13 token                         13
  [PASS] 热启动训练前损失 1.9793                              1.9793
  [PASS] 存档读回一致（10 个键，Wg 134×16）                      
  [PASS] E01 第 2 轮贪心答「五元 申请 拍照 理赔」（错，本课核心错例）          
  [PASS] 一次反向梯度总长度 > 0                                
  [PASS] 新词 Wg 行训练后变化 <2%（那 1.68% / 呢 0.68%）          那 1.68% / 呢 0.68%
==============================================================================
四、评估三把尺子（12 项）
==============================================================================
  [PASS] 留出 full：逐轮 8/12                              
  [PASS] 留出 full：追问 4/8                               
  [PASS] 留出 full：整段 1/4                               
  [PASS] 留出 full：首轮 4/4                               
  [PASS] 按轮次：4/4、3/4、1/4                              
  [PASS] no_history：逐轮 6/12、追问 2/8                    6/12, 追问 2/8
  [PASS] last1：逐轮 8/12 但整段 0/4                        整段 0/4
  [PASS] questions_only：逐轮 4/12、追问 0/8                
  [PASS] budget=10：逐轮 9/12（高于 full）                   9/12, 追问 5/8
  [PASS] 训练集：逐轮 29/35、整段 7/12                         29/35, 整段 7/12
  [PASS] 第 28 课留出集：新旧模型都是 4/10                        4 / 4
  [PASS] 重合 6 轮 4/6 vs 不重合 6 轮 4/6（重合没抬分）             4/6 vs 4/6
==============================================================================
五、手算与八个坑（7 项）
==============================================================================
  [PASS] E02 整段 11 个目标、概率 0.171970                    11 目标 / 0.171970
  [PASS] E02 PPL 1.1736                               1.1736
  [PASS] 手算连乘 0.2612736                               0.2612736
  [PASS] (8/12)^3 = 29.6%                             0.2963
  [PASS] idx['西瓜'] 抛 KeyError                         
  [PASS] OOV「西瓜」被静默跳过（那 西瓜 呢 == 那 呢）                  西瓜→五元 一斤 / 苹果→三斤
  [PASS] 串台：不同历史同一句答出不同结果                             价格历史→三斤 / 坏果历史→拍照 理赔
==============================================================================
结果：54 / 54 项通过
==============================================================================
```

### 13.3 完整可运行代码：`code/day29_report.py`

```python
# -*- coding: utf-8 -*-
"""
day29_report.py —— 把本课所有关键数字汇总成一份实验报告

生成：code/多轮对话报告.md（约 85 行）
内容包括：
  一、配置（语料 / 词表 / 参数 / 训练超参）
  二、训练与留出：三把尺子
  三、留出对话逐段逐轮
  四、历史管理策略对比（八种）
  五、无关历史实验（只推理，不重训）
  六、结论（6 条）

运行：python day29_report.py   （读取 多轮模型29.json，约 25 秒）
"""
import os

import day28_qa as Q28
import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT29 = os.path.join(HERE, "多轮模型29.json")
OUT = os.path.join(HERE, "多轮对话报告.md")


def pct(a, b):
    return "%.1f%%" % (100.0 * a / b)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(CKPT29)
tr = D.split_sessions("train")
te = D.split_sessions("test")
st = D.stats()
rows28 = Q28.samples(Q28.split_pairs("train"))
rows_d = D.samples(tr)
rows_all = rows28 + rows_d
loss_all, ppl_all = L.eval_rows(rows_all, space, P)
loss_d, ppl_d = L.eval_rows(rows_d, space, P)

ev_tr = L.eval_sessions(tr, space, P, policy="full")
ev_te = L.eval_sessions(te, space, P, policy="full")

POLICIES = [
    ("full 全留", dict(policy="full")),
    ("last2 最近 2 轮", dict(policy="last", n=2)),
    ("last1 最近 1 轮", dict(policy="last", n=1)),
    ("no_history 不带", dict(policy="no_history")),
    ("questions_only 只留问题", dict(policy="questions_only")),
    ("budget=24 token", dict(policy="budget", budget=24)),
    ("budget=16 token", dict(policy="budget", budget=16)),
    ("budget=10 token", dict(policy="budget", budget=10)),
]
pol_rows = []
for name, kw in POLICIES:
    ev = L.eval_sessions(te, space, P, **kw)
    avg_hist = sum(r["hist_tokens"] for r in ev["records"]) / len(ev["records"])
    pol_rows.append((name, avg_hist, ev))

UNRELATED = [
    C.Turn(D.toks("多少/起送"), D.toks("满/三十/免/运费")),
    C.Turn(D.toks("要/运费/吗"), D.toks("满/三十/免/运费")),
    C.Turn(D.toks("满减/活动/有/吗"), D.toks("满/三十/减/五元")),
    C.Turn(D.toks("怎么/取消/订单"), D.toks("截单/前/可以/取消")),
    C.Turn(D.toks("自提点/在/哪"), D.toks("小区/东门/超市/门口")),
]
first_turns = [s["turns"][0] for s in te]
unrel_rows = []
for k in (0, 1, 2, 3, 5):
    hist = UNRELATED[:k]
    ok = sum(1 for t in first_turns if L.generate_answer(hist, t["q"], space, P) == t["a"])
    unrel_rows.append((k, ok))

lines = []
lines.append("# 多轮对话实验报告（第 29 课）")
lines.append("")
lines.append("## 一、配置")
lines.append("")
lines.append("- 对话语料：%d 段 = 训练 %d 段（%d 轮）+ 留出 %d 段（%d 轮）" % (
    st["n_all"], st["n_train"], st["turns_train"], st["n_test"], st["turns_test"]))
lines.append("- 词表：%d 个出口（%d 个真词 + `<Q>` `<A>` `<EOS>`）= 第 28 课 132 + 新词「那」「呢」" % (
    len(words), len(words) - 3))
lines.append("- 训练填空题：%d 道 = 第 28 课单轮 %d + 第 29 课多轮 %d（只给当前轮答案出题）" % (
    len(rows_all), len(rows28), len(rows_d)))
lines.append("- 可训练参数：%d 个（block 3152 + 词表头 %d）" % (
    L.count_params(P), L.V * L.DIM + L.V))
lines.append("- 起点：热启动自 问答模型28.json（132 行词表头原样搬来，新词 2 行随机）")
lines.append("- 超参：学习率 0.02，60 轮，梯度裁剪 5.0，种子 %d，贪心解码" % L.SEED)
lines.append("")
lines.append("## 二、训练与留出：三把尺子")
lines.append("")
lines.append("| 指标 | 训练集（12 段 35 轮） | 留出集（4 段 12 轮） |")
lines.append("|---|---|---|")
lines.append("| 逐轮命中 | %d/%d = %s | %d/%d = %s |" % (
    ev_tr["turn_ok"], ev_tr["turn_total"], pct(ev_tr["turn_ok"], ev_tr["turn_total"]),
    ev_te["turn_ok"], ev_te["turn_total"], pct(ev_te["turn_ok"], ev_te["turn_total"])))
lines.append("| 追问命中（第 2 轮起） | %d/%d = %s | %d/%d = %s |" % (
    ev_tr["follow_ok"], ev_tr["follow_total"], pct(ev_tr["follow_ok"], ev_tr["follow_total"]),
    ev_te["follow_ok"], ev_te["follow_total"], pct(ev_te["follow_ok"], ev_te["follow_total"])))
lines.append("| 整段全对 | %d/%d = %s | %d/%d = %s |" % (
    ev_tr["session_ok"], ev_tr["session_total"], pct(ev_tr["session_ok"], ev_tr["session_total"]),
    ev_te["session_ok"], ev_te["session_total"], pct(ev_te["session_ok"], ev_te["session_total"])))
lines.append("| 首轮命中 | %d/%d | %d/%d |" % (
    ev_tr["first_ok"], ev_tr["first_total"], ev_te["first_ok"], ev_te["first_total"]))
lines.append("| 407 道混合题平均损失 | %.4f（PPL %.2f） | — |" % (loss_all, ppl_all))
lines.append("| 170 道多轮题平均损失 | %.4f（PPL %.2f） | — |" % (loss_d, ppl_d))
lines.append("")
lines.append("留出集按轮次：第 1 轮 4/4、第 2 轮 3/4、第 3 轮 1/4。")
lines.append("")
lines.append("## 三、留出对话逐段逐轮（带完整历史，贪心解码）")
lines.append("")
lines.append("| 段 | 轮 | 问题 | 历史 token | 标准答案 | 模型答案 | 对错 |")
lines.append("|---|---|---|---|---|---|---|")
for r in ev_te["records"]:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    lines.append("| %s | %d | %s | %d | %s | %s | %s |" % (
        r["sid"], r["turn"], " ".join(r["q"]), r["hist_tokens"], " ".join(r["gold"]),
        ans, "对" if r["exact"] else "错"))
lines.append("")
lines.append("## 四、历史管理策略对比（同一个模型，只换喂多少历史）")
lines.append("")
lines.append("| 策略 | 平均历史 token | 逐轮命中 | 追问命中 | 整段全对 | 首轮 |")
lines.append("|---|---|---|---|---|---|")
for name, avg_hist, ev in pol_rows:
    lines.append("| %s | %.1f | %d/%d = %s | %d/%d = %s | %d/%d | %d/%d |" % (
        name, avg_hist, ev["turn_ok"], ev["turn_total"], pct(ev["turn_ok"], ev["turn_total"]),
        ev["follow_ok"], ev["follow_total"], pct(ev["follow_ok"], ev["follow_total"]),
        ev["session_ok"], ev["session_total"], ev["first_ok"], ev["first_total"]))
lines.append("")
lines.append("## 五、无关历史实验（4 道单轮题，推理时塞不相关历史）")
lines.append("")
lines.append("| 塞几轮无关历史 | 答对 |")
lines.append("|---|---|")
for k, ok in unrel_rows:
    lines.append("| %d | %d/4 |" % (k, ok))
lines.append("")
lines.append("## 六、结论")
lines.append("")
lines.append("1. 多轮不是换模型：block 3152 一字未改，只扩词表（132→134）、换模板（多轮拼接）、加一个 history 列表。")
lines.append("2. 历史真的在起作用：带完整历史追问 %d/8，不带历史 %d/8；但「越多越好」不成立（last1 整段 0/4，budget=10 逐轮 9/12 高于 full 的 8/12）。" % (
    ev_te["follow_ok"], pol_rows[3][2]["follow_ok"]))
lines.append("3. 逐轮命中 %s ≠ 整段命中 %s：3 轮每轮 80%% 全对只有 0.8³=51.2%%，汇报必须写清尺子。" % (
    pct(ev_te["turn_ok"], ev_te["turn_total"]), pct(ev_te["session_ok"], ev_te["session_total"])))
lines.append("4. 留出是按整段留出，不是按轮留出：留出 12 轮里 6 轮与训练某轮逐字相同（追问轮模板化），重合 6 轮 4/6 与不重合 6 轮 4/6 持平。")
lines.append("5. 模板必须逐字符一致：questions_only（答案清空）追问 0/8；漏掉轮间 `<EOS>` 会答成「拍照 理赔 拍照 理赔 理赔 或者 退款」。")
lines.append("6. 上线三件套：新会话必须清空 history（防串台）、一次丢一整轮（防拦腰截断）、词表外词要兜底（forward 会静默跳过）。")
lines.append("")
lines.append("—— 生成时间：2026-12-16，脚本 day29_report.py")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("已写入 %s（%d 行 / %d 字符）" % (OUT, len(lines), len("\n".join(lines))))
```

### 13.4 真实运行输出

```text
已写入 C:\Users\Administrator\WorkBuddy AI\spaces\2026_12_07_08-51-40\code\多轮对话报告.md（74 行 / 2684 字符）
```

### 13.5 代码拆解：自检里三条最值得看

**① 「留出 12 轮里有 6 轮与训练轮逐字相同」被写成了检查项。** 这不是 bug，是口径：留出是「整段留出」，追问轮的答案文字高度模板化，换个话题前缀答案一样。自检同时量了「重合 6 轮 4/6 vs 不重合 6 轮 4/6」——重合没有抬高分数。**把对自己不利的口径也写进自检，别人才信你的数字。**

**② 「新词 Wg 行训练后变化 <2%」（那 1.68% / 呢 0.68%）也是检查项。** 它对应第 8 节拆解④：新词靠输入侧向量起作用，不靠输出侧打分。数字变了就说明训练逻辑动过。

**③ 「E01 第 2 轮贪心答『五元 申请 拍照 理赔』」被钉死成检查项。** 这是本课最典型的错例（带价格历史问「那 苹果 呢」答成混搭）。以后谁改了语料或种子，这条会第一个报 FAIL，提醒你课文里的错例分析要同步改。

### 13.6 报告里六条结论（摘自 `code/多轮对话报告.md`）

1. 多轮不是换模型：block 3152 一字未改，只扩词表（132→134）、换模板（多轮拼接）、加一个 history 列表。
2. 历史真的在起作用：带完整历史追问 4/8，不带历史 2/8；但「越多越好」不成立（last1 整段 0/4，budget=10 逐轮 9/12 高于 full 的 8/12）。
3. 逐轮命中 66.7% ≠ 整段命中 25.0%：3 轮每轮 80% 全对只有 0.8³ = 51.2%，汇报必须写清尺子。
4. 留出是按整段留出，不是按轮留出：留出 12 轮里 6 轮与训练某轮逐字相同，重合 6 轮 4/6 与不重合 6 轮 4/6 持平。
5. 模板必须逐字符一致：questions_only（答案清空）追问 0/8；漏掉轮间 `<EOS>` 会答成「拍照 理赔 拍照 理赔 理赔 或者 退款」。
6. 上线三件套：新会话必须清空 history（防串台）、一次丢一整轮（防拦腰截断）、词表外词要兜底（forward 会静默跳过）。

---

## 十四、今日作业

三题，从「读结果」到「手算」到「改代码」，预计 25 分钟。做完可以运行 `code/_hw29_check.py` 对答案。

**作业 1（读结果，8 分钟）：** 不重训、不改任何代码，用 `day29_lm.py` 里现成的函数回答：

- 对留出集 E02 第 3 轮「那 土豆 呢」（标准答案「拍照 理赔」），分别用 `policy="full"` 和 `policy="last", n=1` 让模型答一遍：各看到多少历史 token？各答什么？为什么 `last1` 会错？

**作业 2（手算，7 分钟）：** 一段 3 轮对话，每轮两个答案词（含 `<EOS>`）的概率分别是：

- 第 1 轮：0.9、0.8
- 第 2 轮：0.8、0.7
- 第 3 轮：0.9、0.6

求：① 整段全对的概率；② 交叉熵 CE；③ 困惑度 PPL。④ 另外：如果每一轮答对的概率都是 75%，4 轮全对（整段命中）的概率是多少？

**作业 3（改代码，10 分钟）：** 打开 `day29_context.py` 的 `make_long_history()`，在 8 轮后面再加第 9 轮：

```python
("退款/多久/到账", "三个/工作日/内/原路/退回"),
```

重跑 `python day29_context.py`。回答：第 9 轮占多少 token？9 轮合计多少 token？`budget=32 / 24 / 16 / 10` 各剩几轮、多少 token？

### 作业答案（先自己做完再看）

**作业 1 答案：**

| 策略 | 历史 token | 模型答 | 对错 |
|---|---|---|---|
| `full` | 18 | 拍照 理赔 | 对 |
| `last1` | 8 | 五元 申请 拍照 理赔 | 错 |

原因：`last1` 只看得到第 2 轮「那苹果呢 → 拍照理赔」（8 token），看不到第 1 轮「蔬菜发霉了」这个理赔话题的源头；`full` 留了 18 token（第 1 轮 10 + 第 2 轮 8），靠第 1 轮认出这是理赔话题 → 答对。

**作业 2 答案：**

- 第 1 轮 0.9 × 0.8 = 0.720000；第 2 轮 0.8 × 0.7 = 0.560000；第 3 轮 0.9 × 0.6 = 0.540000
- ① 整段概率 = 0.72 × 0.56 × 0.54 = **0.217728**
- ② CE = −ln(0.217728) = **1.524509**
- ③ PPL = e^1.524509 = 1 ÷ 0.217728 = **4.5929**
- ④ 0.75⁴ = **0.31640625 ≈ 31.64%**

**作业 3 答案：** 第 9 轮 = 3 词问 + 5 词答 + 3 个分隔符 = **11 token**；9 轮合计 80 + 11 = **91 token**。预算结果：`budget=32` 剩 2 轮 / 21 token；`budget=24` 剩 2 轮 / 21 token；`budget=16` 剩 1 轮 / 11 token；`budget=10` 剩 0 轮 / 0 token（最后一轮单独就 11 token，超过 10，所以全丢光——**预算太小时宁可全丢，也不能塞一轮装不下的**）。

### 作业复核脚本：`code/_hw29_check.py`

```python
# -*- coding: utf-8 -*-
"""
_hw29_check.py —— 第 29 课今日作业答案复核（3 题）

作业 1：同一个模型，E02 第 3 轮在 full 与 last1 下分别答什么、看到多少历史 token
作业 2：手算连乘（0.9/0.8、0.8/0.7、0.9/0.6）→ 整段概率 / CE / PPL；逐轮 75% 时 4 轮整段概率
作业 3：给长对话加第 9 轮「退款 多久 到账 → 三个 工作日 内 原路 退回」后，总 token 与各预算剩余

运行：PYTHONPATH=code python code/_hw29_check.py   （或在 code/ 目录下 python _hw29_check.py）
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import day29_dialog as D
import day29_context as C
import day29_lm as L

space = D.build_space()
P = L.load_params(L.CKPT29)
te = D.split_sessions("test")
s = te[1]   # E02

print("作业 1：E02 第 3 轮「那 土豆 呢」，标准答案「拍照 理赔」")
for name, kw in (("full", dict(policy="full")), ("last1", dict(policy="last", n=1))):
    rs = L.run_session(s, space, P, **kw)
    r = rs[2]
    print("  %-6s 历史 %2d token | 模型答：%-16s | %s"
          % (name, r["hist_tokens"], " ".join(r["pred"]), "对" if r["exact"] else "错"))
print("  原因：last1 只看得到第 2 轮「那苹果呢→拍照理赔」（8 token），看不到第 1 轮「蔬菜发霉了」这个理赔话题；")
print("        full 留了 18 token（第 1 轮 10 + 第 2 轮 8），认出理赔话题 → 对。")
print()

print("作业 2：手算")
p = 0.9 * 0.8 * 0.8 * 0.7 * 0.9 * 0.6
print("  第 1 轮 0.9×0.8 = 0.720000；第 2 轮 0.8×0.7 = 0.560000；第 3 轮 0.9×0.6 = 0.540000")
print("  整段概率 = 0.72 × 0.56 × 0.54 = %.6f" % p)
print("  交叉熵 CE = −ln(%.6f) = %.6f" % (p, -math.log(p)))
print("  困惑度 PPL = exp(CE) = %.4f（= 1 ÷ 0.217728）" % (1 / p))
print("  逐轮命中 75%% 时 4 轮整段全对 = 0.75^4 = %.8f = %.2f%%" % (0.75 ** 4, 100 * 0.75 ** 4))
print()

print("作业 3：给 8 轮长对话加第 9 轮「退款 多久 到账 → 三个 工作日 内 原路 退回」")
h2 = C.make_long_history() + [C.Turn(D.toks("退款/多久/到账"), D.toks("三个/工作日/内/原路/退回"))]
print("  第 9 轮 = 3 词问 + 5 词答 + 3 个分隔符 = %d token" % C.count_turn_tokens(h2[-1]))
print("  9 轮合计 = 80 + %d = %d token" % (C.count_turn_tokens(h2[-1]), C.count_history_tokens(h2)))
for b in (32, 24, 16, 10):
    k = C.manage_history(h2, policy="budget", budget=b)
    print("  budget=%2d → 剩 %d 轮 / %d token" % (b, len(k), C.count_history_tokens(k)))
```

```text
作业 1：E02 第 3 轮「那 土豆 呢」，标准答案「拍照 理赔」
  full   历史 18 token | 模型答：拍照 理赔            | 对
  last1  历史  8 token | 模型答：五元 申请 拍照 理赔      | 错
  原因：last1 只看得到第 2 轮「那苹果呢→拍照理赔」（8 token），看不到第 1 轮「蔬菜发霉了」这个理赔话题；
        full 留了 18 token（第 1 轮 10 + 第 2 轮 8），认出理赔话题 → 对。

作业 2：手算
  第 1 轮 0.9×0.8 = 0.720000；第 2 轮 0.8×0.7 = 0.560000；第 3 轮 0.9×0.6 = 0.540000
  整段概率 = 0.72 × 0.56 × 0.54 = 0.217728
  交叉熵 CE = −ln(0.217728) = 1.524509
  困惑度 PPL = exp(CE) = 4.5929（= 1 ÷ 0.217728）
  逐轮命中 75% 时 4 轮整段全对 = 0.75^4 = 0.31640625 = 31.64%

作业 3：给 8 轮长对话加第 9 轮「退款 多久 到账 → 三个 工作日 内 原路 退回」
  第 9 轮 = 3 词问 + 5 词答 + 3 个分隔符 = 11 token
  9 轮合计 = 80 + 11 = 91 token
  budget=32 → 剩 2 轮 / 21 token
  budget=24 → 剩 2 轮 / 21 token
  budget=16 → 剩 1 轮 / 11 token
  budget=10 → 剩 0 轮 / 0 token
```

---

## 十五、自测（6 题，含报错排查）

**第 1 题（概念）** 「多轮对话模型记得上一句」这句话到底对不对？如果对，记忆存在哪里？

**答案：** 不严谨。模型参数里没有任何地方存「上一句」——每次调用都是独立的前向计算。所谓「记得」，是代码里有一个 `history` 列表存着前面几轮的 `Turn(q, a)`，每轮回答前用 `encode_turn(history, q)` 把它重新拼进前缀喂给模型。**记忆在代码里，不在模型里。**

**第 2 题（计算）** 一段对话第 1 轮：问题 2 词、答案 3 词；第 2 轮：问题 3 词、答案 2 词。问：第 2 轮的前缀有多少 token？整段（两轮）存进历史有多少 token？

**答案：** 第 1 轮本轮 = 2 + 3 + 3 = 8 token；第 2 轮前缀 = 历史 8 + 当前问题 3 + 2（`<Q>` `<A>`）= 13 token。整段 = 第 1 轮 8 + 第 2 轮（3 + 2 + 3 = 8）= 16 token。

**第 3 题（报错排查）** 运行下面代码报错：

```python
C.manage_history(h, policy="last3")
# ValueError: 未知策略：last3
```

为什么报错？怎么改？

**答案：** `manage_history` 只认 `full / no_history / last / questions_only / budget` 五种策略名。「最近 3 轮」不是一种策略，是 `last` 策略加参数 `n=3`。改成 `C.manage_history(h, policy="last", n=3)`。这个错会当场抛异常，是「好坑」；真正危险的是不报错的坑（硬切、漏 `<EOS>`、OOV 静默跳过）。

**第 4 题（报错排查）** 运行下面两行，第一行报错、第二行不报错，为什么？

```python
idx["西瓜"]                        # KeyError: '西瓜'
L.generate_answer(h, ["那", "西瓜", "呢"], space, P)   # 正常返回「五元 一斤」
```

**答案：** 第一行直接用中括号查字典，键不存在就抛 `KeyError`。第二行里「西瓜」在 `forward` 中遇到 `X = [space[w] for w in prefix if w in space]`，被 `if w in space` 静默过滤掉，模型看到的实际是「那 呢」，所以不报错、照常返回一个看似正常的答案。上线前要自己做 OOV 检查。

**第 5 题（判断）** 某同学汇报：「我们的多轮对话模型准确率 66.7%，训练集 82.9%，效果不错。」指出至少两处口径问题。

**答案：** ① 66.7% 是留出集**逐轮**命中，同一份答案**整段全对**只有 25.0%（1/4），多轮的主指标应是整段命中，必须两个都报；② 82.9% 是训练集成绩，不能当效果对外报，只能报留出集；③ 还应说明留出 12 轮里有 6 轮与训练轮逐字重合（虽然实测重合/不重合都是 4/6）。

**第 6 题（判断）** 有人说：「`budget=10` 逐轮 9/12 比 `full` 的 8/12 高，所以历史越短越好，最好全部清空。」这句话错在哪？

**答案：** ① `budget=10` 只是逐轮高 1 轮，整段仍是 1/4，并没有全面胜出；② 它救回的是「长历史下被带歪的单轮题」，丢的是「需要两轮历史才答对的 E02 第 3 轮」——是取舍不是全面变好；③ 如果「越短越好」，那 `no_history`（历史 0 token）应该最好，但实测只有 6/12、追问 2/8、整段 0/4。**正确说法：上下文不是越多越好，也不是越短越好。**

---

## 十六、本课小结与掌握清单

**一句话：** 模型没有记忆，多轮 = 每轮把历史按模板重新喂一遍；扩词表（132→134）、加两行新词向量（邻居平均）、热启动接着训（5430 参数、407 题、60 轮），得到留出集逐轮 8/12 = 66.7%、追问 4/8 = 50.0%、整段 1/4 = 25.0%、单轮保持 4/10。上下文管理的三件事是**存好、拼对、砍准**；评估要报**逐轮 + 整段**两把尺子；上线要防**串台、硬切、OOV 静默跳过**。

**掌握清单（能逐条说清再打勾）：**

- [ ] 为什么说「模型没有记忆，记忆在代码的 history 列表里」
- [ ] 模板 `<Q> 问1 <A> 答1 <EOS> <Q> 问2 <A> 答2 <EOS>` 每一段的作用（缺 `<EOS>` 会怎样）
- [ ] 词表为什么必须「只追加、不改中间」（132→134，老词编号 0～131 不变）
- [ ] 新词向量为什么用「老邻居平均」，为什么只用训练语料统计邻居
- [ ] 170 道 vs 644 道（掩码 vs 不掩码）差在哪
- [ ] token 计数公式：一轮 = 问 + 答 + 3；前缀 = 历史 + 当前问 + 2
- [ ] 多轮概率为什么是条件概率连乘（链式法则）；整段 0.2612736 怎么手算出来
- [ ] 逐轮 8/12 = 66.7% 与整段 1/4 = 25.0% 的关系（(8/12)³ ≈ 29.6%）
- [ ] `full` 追问 4/8 vs `no_history` 2/8：历史在起作用
- [ ] `last1` 为什么逐轮还是 8/12 但整段掉到 0/4
- [ ] `budget=10` 逐轮 9/12 为什么不能说「越短越好」
- [ ] `questions_only` 为什么追问 0/8（空 `<A> <EOS>` 训练时没见过）
- [ ] 错误累积：为什么 gold 与 self 总分相同但 E01 第 3 轮答案变了
- [ ] 留出 12 轮里 6 轮与训练轮逐字重合的口径怎么解释
- [ ] 无关历史实验：为什么塞 1 轮就从 4/4 掉到 0/4
- [ ] 学习率 0.05 为什么把单轮从 4/10 打到 3/10；为什么 10 轮只是短跑
- [ ] 灾难性遗忘：只训多轮单轮 2/10；混合 407 题单轮保持 4/10
- [ ] 八个坑里哪五个是静默坑、哪两个会抛异常（KeyError / ValueError）
- [ ] 是否亲手跑过 `python day29_train.py` 并看到 `多轮模型29.json` 被写出（114794 字节）
- [ ] 是否跑过 `python day29_check.py` 看到「54 / 54 项通过」
- [ ] 是否打开过 `code/多轮对话报告.md` 看过完整实验单

**下一站预告：** 多轮对话解决了「记得上一句」，但模型仍然只会「说」，不会「办事」——查订单、查物流、改地址都得真去调函数。下一课 NLP 入门⑭ **工具调用（Function Calling）入门**：让模型输出一条结构化的指令（JSON），程序解析后调用本地函数，再把结果拼回上下文——多轮 + 工具，就是一个小助手的雏形。