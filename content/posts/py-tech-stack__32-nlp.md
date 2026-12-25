---
title: "第32课｜综合实战：把整条 NLP 线串成一个小助手"
url: "/py-tech-stack/32-nlp/"
slug: "32-nlp"
date: 2026-12-17T00:00:10+08:00
description: "本课定位：NLP 入门⑯ 收官项目。前面 16 课学了分词、TF-IDF、朴素贝叶斯、TextRank、聚类、共现向量、word2vec、注意力、Transformer、生成、问答、多轮、工具调用、Agent —— 这一…"
categories:
  - Python技术栈
tags:
  - NLP
  - Python技术栈
lesson: 32
---

> 本课定位：**[NLP](/py-tech-stack/35-web/) 入门⑯ 收官项目**。前面 16 课学了分词、[TF-IDF](/py-tech-stack/17-tf-idf/)、[朴素贝叶斯](/py-tech-stack/18/)、[TextRank](/py-tech-stack/19-textrank/)、聚类、共现向量、[word2vec](/py-tech-stack/23-word2vec/)、注意力、[Transformer](/py-tech-stack/25-transformer/)、生成、问答、多轮、工具调用、Agent —— 这一课不学新算法，只干一件事：**把它们组装成一个真能用的「社区团购小助手」**。一个入口、四条出路、19 条混合消息批量验收、报告和 JSON 自动落盘。
> 学习约 60 分钟。数学只用到「分数相乘」「对数」「除法」，全部摊开手算，数学弱不用怕。

---

## 一、生活化引入：医院导诊台，不是一个医生包治百病

去大医院看病，进门第一个遇到的不是专家，是**导诊台**的护士。她只问你几句话：

- 「哪里不舒服？」——头疼 → 神经内科；牙疼 → 口腔科；不知道挂哪个 → 帮你问清楚再来。
- 「就是来问问体检的事」→ 体检中心。
- 「找人」→ 挂号处。

导诊台自己**不看病**，它只做一件事：**把你分到对的科室**。分对了，后面每个科室各干各的专长；分错了，内科医生拿着牙疼的病人只能干瞪眼。

这一课要做的「小助手」就是导诊台：

| 医院 | 小助手 |
|---|---|
| 导诊护士 | 路由 `route(text)`：看一句话该往哪条路走 |
| 神经内科 | 办事专线：查价格 / 库存 / 运费 / 订单（第 30、31 课的 Agent） |
| 体检中心 | 反馈专线：一条留言 → 分词 → 情感 → 关键词 → 找相似 → 归堆（第 16、17、18、20 课） |
| 挂号处 | 反问澄清：话没说全，问清楚再办 |
| 大厅告示牌 | 闲聊兜底：告诉你能干什么 |

先推翻四个误解，免得越学越糊涂：

1. **「项目 = 写更多新代码」** —— 错。本课新写的「胶水代码」只占一小半，大部分是把前面课的脚本 `import` 进来直接用。**会复用，才叫会做项目。**
2. **「AI 助手就是一个大模型从头答到尾」** —— 错。真实系统是**流水线 + 分流**：该规则办的用规则（100% 稳），该统计的用统计（90% 可接受），该模型的才上模型。本课的小助手一条大模型都没调，照样把 19 条消息里的 18 条办对了。
3. **「流程越多越高级」** —— 错。每多一道工序，成功率就多乘一个小数：每步 0.95，串三步只剩 0.857。**能合并的别硬拆，能用规则别上模型。**
4. **「跑通 = 做完」** —— 错。跑通只是开始。还要有**标准答案（评测集）**、**验收指标**、**落盘产物**、**对照实验**、**回归自检**。这一课会把这些全部做出来。

---

## 二、整条线地图：前面 16 课，每课在这台机器里站哪个岗

先把「家底」盘清楚。这张表是本课的骨架，也是 NLP 入门整条线的收束：

| 课次 | 学的本事 | 在小助手里站什么岗 | 用到的文件 |
|---|---|---|---|
| 第 16 课 | 清洗 + 词典 + 正向最大匹配 + 停用词 | 反馈专线第 ① 道工序「分词」 | `day16_clean.py` |
| 第 17 课 | TF-IDF + 余弦相似度 | 反馈专线第 ③ 道「关键词」、第 ④ 道「相似检索」 | `day17_data.py` / `day17_tfidf.py` |
| 第 18 课 | 朴素贝叶斯情感分类 | 反馈专线第 ② 道「判好评/差评」 | `day18_data.py` / `day18_train.py` / `day18_predict.py` |
| 第 19 课 | TextRank 关键词图 | （备选）本课关键词用 TF-IDF，TextRank 留作对照 | `day19_data.py` |
| 第 20 课 | 层次聚类 + 平均连接 | 反馈专线第 ⑤ 道「归堆」：6 堆主题 | `day20_data.py` / `day20_cluster.py` |
| 第 21～27 课 | 共现向量、词向量、注意力、Transformer、文本生成 | **模型层**：本课没接进主流程（理由见下） | — |
| 第 28～29 课 | 指令微调问答、多轮对话 | **备选问答线**：本课没接进主流程（理由见下） | — |
| 第 30 课 | 4 个本地工具 + `call_tool` 分发器 | 办事专线「手」：查价格/库存/运费/订单 | `day30_data.py` / `day30_tools.py` |
| 第 31 课 | 多步 Agent：planner + 循环 + 账本 | 办事专线「大脑 + 循环」 | `day31_data.py` / `day31_planner.py` / `day31_agent.py` |

**为什么第 21～29 课不接进主流程？** 不是它们没用，而是三条很实在的工程理由：

| 候选 | 它的真实水平（前面课实测） | 接进来会怎样 | 结论 |
|---|---|---|---|
| 第 28 课问答模型 | 留出集整句答对 4/10 = 40% | 用户问「土豆多少钱」，它四成答对六成胡说，比查表差远了 | 不接；有价格表就用查表 |
| 第 29 课多轮模型 | 留出逐轮 8/12 = 66.7% | 不会查真实价格，改价目表就答错（第 30 课实测） | 不接；办事走工具 |
| 第 23～27 课向量/Transformer/生成 | 16 维词向量分类 70% < NB 90%；生成模型 PPL 3.89 | 小语料上打不过轻量方案，还慢 | 不接；留给「有大数据时」 |

> 记住：**工程选型看「够用 + 稳 + 便宜」，不看「听起来高级」。** 这也是本课第一考点：会做减法，比会堆技术更难。

---

## 三、本课要搭的东西：一眼看全貌

```
                用户一句话（19 条混合消息里的任意一条）
                              │
                              ▼
               ┌──────────── 前台：route(text) ────────────┐
               │  规则 1 订单 → 2 查下X → 3 比价 → 4 总价   │
               │  → 5 库存 → 6 反问 → 7 反馈 → 8 兜底       │
               └───────┬──────────┬──────────┬──────────────┘
                       │          │          │
             task      │ feedback │ clarify  │ chat
                       ▼          ▼          ▼          ▼
        ┌──────────────────┐ ┌──────────────────┐ ┌────────┐ ┌────────┐
        │ 办事专线          │ │ 反馈专线          │ │ 反问   │ │ 兜底   │
        │ build_task()     │ │ ① 分词 tokenize18 │ │ 缺什么 │ │ 告诉   │
        │   ↓              │ │ ② 情感 NB         │ │ 问什么 │ │ 能干   │
        │ day31 run_task   │ │ ③ 关键词 TF-IDF   │ └────────┘ │ 什么   │
        │   ↓              │ │ ④ 相似 余弦 Top3  │            └────────┘
        │ 查价格/库存/运费  │ │ ⑤ 归堆 6 堆       │
        │ /订单（多步）     │ │                  │
        └────────┬─────────┘ └────────┬─────────┘
                 │                    │
                 └──────────┬─────────┘
                            ▼
             统一记录 rec = {id, input, route, intent, why, reply, detail}
                            │
              ┌─────────────┴──────────────┐
              ▼                            ▼
        助手记录.json（给程序）        助手报告.md（给人）
```

---

## 四、构建顺序路线表：每一步都能单独跑、单独验

| 步 | 解决什么 | 新增/改动 | 验证点 | 预计耗时 |
|---|---|---|---|---|
| 第 0 步 | 先定「一句话进、一条记录出」的接口 | 统一记录 7 个字段 | 能说出每个字段谁来填 | 5 分钟 |
| 第 1 步 | 先有「考题和标准答案」 | `day32_data.py`：19 条混合消息 + gold | 跑出 8/8/1/2 的分布 | 8 分钟 |
| 第 2 步 | 一句话该往哪走 | `day32_router.py`：8 条规则按序判断 | 19/19 路由全对 | 12 分钟 |
| 第 3 步 | 留言怎么变成「结论」 | `day32_feedback.py`：五道工序 + 6 堆 | 025 输出 4 词 / 差评 / 0.9989 / 0.6628 / 堆1 | 15 分钟 |
| 第 4 步 | 人话怎么变成「任务」 | `day32_task.py`：REQUIRED + build_task | 8/8 办事端到端通过 | 10 分钟 |
| 第 5 步 | 把四条路装进一个入口 | `day32_assistant.py`：handle + batch + 落盘 | 19 条批量跑出 4 个指标 + 2 个文件 | 12 分钟 |
| 第 6 步 | 数字从哪来、为什么这么设计 | `day32_handcalc.py` + `day32_compare.py` | 手算对上程序；六组对照看清取舍 | 15 分钟 |
| 第 7 步 | 哪里会翻车 | `day32_errors.py`：8 个坑 | 每个坑都能说出「错在哪 + 怎么修」 | 10 分钟 |
| 第 8 步 | 怎么证明它没坏 | `day32_check.py` + 作业复核 | 50/50 项通过；3 条作业通过 | 8 分钟 |

> 记住：**顺序是「先接口 → 再考题 → 再零件 → 再总装 → 再验收 → 再复盘」。** 别一上来就写 `handle()` 大函数，写到一半发现字段对不上，全部返工。

---

## 五、英语小灶：本课会撞见的 15 个词

| 英文 | 读音（近似） | 大白话 | 在本课指什么 |
|---|---|---|---|
| route | 「入特」 | 路由、分路 | 决定一句话走哪条专线 |
| router | 「入特儿」 | 路由器、导诊台 | `day32_router.py` |
| intent | 「因-腾特」 | 意图 | 用户到底想办哪件事（5 种） |
| clarify | 「克-拉-瑞-法爱」 | 澄清、问清楚 | 信息不全时反问，不硬编 |
| fallback | 「佛-欧-拜克」 | 退路、兜底 | 兜底话术 / 失败换商品 |
| dispatch | 「迪斯-派吃」 | 调度、分发 | `handle()` 把请求分给四条线 |
| pipeline | 「派普-来恩」 | 流水线 | 反馈专线的五道工序 |
| sentiment | 「森-提-门特」 | 情感、态度 | 好评 / 差评 |
| keyword | 「基-沃德」 | 关键词 | TF-IDF 挑出的 Top3 |
| similarity | 「西米-拉瑞提」 | 相似度 | 余弦相似度 0～1 |
| threshold | 「斯瑞-守德」 | 阈值、门槛 | 低于它就不硬归堆 |
| cluster | 「克拉-斯特」 | 簇、堆 | 6 堆主题 |
| leak | 「里克」 | 泄漏 | 训练集里考自己，分数虚高 |
| baseline | 「贝斯-来恩」 | 基线、对照 | 六组对照实验 |
| end-to-end | 「恩德-图-恩德」 | 端到端 | 从一句话到最终回答全对才算对 |
| regression | 「瑞-格瑞-审」 | 回归 | 改完规则把老用例再跑一遍 |

---

## 六、第 0 步：先把接口定死（5 分钟）

写项目最怕「各写各的」：路由返回一个样，办事返回另一个样，写报告时到处 `if`。所以第一步不是写功能，是**定一条统一记录**：

| 字段 | 谁填 | 内容 | 例子 |
|---|---|---|---|
| `id` | 调用方 | 消息编号 | `"M04"` |
| `input` | 调用方 | 原话 | `"帮我查下西瓜的价格…"` |
| `route` | 路由 | 四条出路之一 | `"task"` |
| `intent` | 路由 | 办事意图（其他为 `None`） | `"with_retry"` |
| `why` | 路由 | 为什么这么判（给人看） | `"规则 2：查下 西瓜（备选 番茄）+ 地址 小区"` |
| `reply` | 专线 | 最终回复（一句话） | `"查价格(番茄)=番茄 五元 一斤；…"` |
| `detail` | 专线 | 结构化细节（给程序/报告用） | `{"tools": [...], "n_steps": 4, ...}` |

**为什么要有 `why` 字段？** 出问题时，你能一眼看到「它为什么走这条路」，而不是对着一句错回复猜半天。第 31 课叫「trace 轨迹」，这里叫 `why`，一个意思：**让机器的判断可解释**。

**为什么 `reply` 和 `detail` 分开？** `reply` 是给用户看的「人话」，`detail` 是给程序看的「料」。报告要统计工具链、相似度、堆号，都从 `detail` 取，不用去解析人话。

> 记住：**接口定死，后面每一步只往里填东西，不来回改形状。** 这是所有项目的第 0 步。

---

## 七、第 1 步：先出考题，再写答案（`day32_data.py`，8 分钟）

这一步解决什么问题：**没有标准答案，你根本不知道助手对不对。** 所以先造 19 条混合消息，每条都带「应该怎么处理」。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_data.py —— 第 32 课（收官项目）的「原料仓」

收官项目：一个入口、三条专线的「社区团购小助手」
    用户说一句话
        │
        ├── 办事（查价格/库存/运费/订单）→ 第 31 课的多步 Agent（复用 4 个工具）
        ├── 反馈（夸/骂/建议）           → 第 16/17/18/20 课的分析流水线
        └── 闲聊 / 缺参数（反问澄清）     → 兜底话术
本文件只放「原料」，不写逻辑：
    ① MESSAGES  19 条混合消息（8 办事 + 8 反馈 + 1 缺参数 + 2 闲聊），每条带「标准答案」
    ② CLUSTER_NAMES  第 20 课 6 堆的人工主题名（机器只给堆号，名字是人起的）
    ③ get_message()  按编号取消息
运行：python day32_data.py   （体检打印，不写文件）
"""
from collections import Counter

# ============================================================
# ① 19 条混合消息（评测集）
#    gold_route : task / feedback / clarify / chat
#    gold_intent: 办事线的意图（对应 day31_data.PLANS 的 5 种）
#    gold_label : 反馈线的好评/差评（办事/闲聊为 None）
#    gold_tools : 办事线「应该依次调用哪几个工具」
#    gold_num   : 反馈留言在 40 条语料里的编号（用来对照真实标签）
# ============================================================
MESSAGES = [
    # ---------- 办事线 8 条（5 种意图各来一遍 + 留出说法） ----------
    {"id": "M01", "text": "我要买土豆送到乡下，一共要多少钱？还有货吗？",
     "gold_route": "task", "gold_intent": "cost_and_stock",
     "gold_tools": ["查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "价格 + 库存 + 运费 三件事"},
    {"id": "M02", "text": "苹果和鸡蛋哪个便宜？",
     "gold_route": "task", "gold_intent": "cheapest",
     "gold_tools": ["查价格", "查价格"], "gold_label": None, "gold_num": None,
     "note": "比价：查两次价格"},
    {"id": "M03", "text": "番茄还有货吗？",
     "gold_route": "task", "gold_intent": "stock_check",
     "gold_tools": ["查库存"], "gold_label": None, "gold_num": None,
     "note": "只查库存，一步办完"},
    {"id": "M04", "text": "帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？",
     "gold_route": "task", "gold_intent": "with_retry",
     "gold_tools": ["查价格", "查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "西瓜不在表里 → 失败后换番茄重试"},
    {"id": "M05", "text": "订单 A1024 到哪了？送到公司运费多少？",
     "gold_route": "task", "gold_intent": "order_and_freight",
     "gold_tools": ["查订单", "算运费"], "gold_label": None, "gold_num": None,
     "note": "查订单 + 算运费"},
    {"id": "M06", "text": "鸡蛋送到乡下多少钱？有货吗？",
     "gold_route": "task", "gold_intent": "cost_and_stock",
     "gold_tools": ["查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "换了商品的同款问法（留出）"},
    {"id": "M07", "text": "土豆和番茄谁便宜？",
     "gold_route": "task", "gold_intent": "cheapest",
     "gold_tools": ["查价格", "查价格"], "gold_label": None, "gold_num": None,
     "note": "换了商品顺序的比价（留出）"},
    {"id": "M08", "text": "订单 A1025 到哪了？小区要运费吗？",
     "gold_route": "task", "gold_intent": "order_and_freight",
     "gold_tools": ["查订单", "算运费"], "gold_label": None, "gold_num": None,
     "note": "换了订单号与地址（留出）"},

    # ---------- 缺参数：有话想办，但没说是哪个商品/订单 → 应该反问 ----------
    {"id": "M09", "text": "送到小区要运费吗？",
     "gold_route": "clarify", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "有运费意图但没说商品或订单号"},

    # ---------- 反馈线 8 条（直接取自 40 条标注留言，真假标签都有） ----------
    {"id": "M10", "text": "包装结实，苹果一个没压坏，放心。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "025",
     "note": "第 18 课那条判错的（「没压坏」塌成「压坏」）"},
    {"id": "M11", "text": "退款到账了吗？昨天申请的退款到现在没动静。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "011",
     "note": "售后催促"},
    {"id": "M12", "text": "蔬菜新鲜，分量足，实惠。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "016",
     "note": "夸新鲜"},
    {"id": "M13", "text": "自提点太远了，能不能换一个近一点的自提点？",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "005",
     "note": "抱怨自提点"},
    {"id": "M14", "text": "团长回复很快，服务很好，点赞！",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "007",
     "note": "夸团长服务"},
    {"id": "M15", "text": "水果发霉了，质量太差，投诉。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "033",
     "note": "质量投诉"},
    {"id": "M16", "text": "强烈建议增加无接触配送，小区门口就行。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "012",
     "note": "建议类，带「小区」二字但不是办事"},
    {"id": "M17", "text": "今天的蔬菜很新鲜，谢谢团长，下次还买。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "003",
     "note": "带「谢谢」但不是纯寒暄"},

    # ---------- 闲聊兜底 2 条 ----------
    {"id": "M18", "text": "你好，在吗？",
     "gold_route": "chat", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "分词结果为空 → 走兜底"},
    {"id": "M19", "text": "谢谢啦",
     "gold_route": "chat", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "只有一个礼貌词、句子很短 → 走兜底"},
]

# ============================================================
# ② 6 堆的人工主题名（堆号由 day20 的层次聚类在第 34 轮喊停决定）
#    机器只负责「谁和谁一堆」，名字是人看完成员之后起的
# ============================================================
CLUSTER_NAMES = {
    1: "包装破损·退款补发",
    2: "价格品质·水果蔬菜",
    3: "团长服务·缺货",
    4: "配送时效",
    5: "自提点",
    6: "新鲜蔬菜",
}

ROUTE_NAMES = {
    "task": "办事线",
    "feedback": "反馈线",
    "clarify": "反问澄清",
    "chat": "闲聊兜底",
}


def get_message(mid):
    """按编号取一条消息；没有就报 KeyError（和字典取值一个规矩）"""
    for m in MESSAGES:
        if m["id"] == mid:
            return m
    raise KeyError("没有这条消息：%s" % mid)


def route_counts():
    """数一数每条路各有几条消息（体检用）"""
    return Counter(m["gold_route"] for m in MESSAGES)


if __name__ == "__main__":
    print("混合消息 %d 条：%s" % (
        len(MESSAGES),
        " / ".join("%s %d" % (ROUTE_NAMES[k], v) for k, v in route_counts().items())))
    print("办事意图分布：%s" % dict(Counter(
        m["gold_intent"] for m in MESSAGES if m["gold_route"] == "task")))
    print("反馈真假分布：%s" % dict(Counter(
        m["gold_label"] for m in MESSAGES if m["gold_route"] == "feedback")))
    print()
    for m in MESSAGES:
        extra = ""
        if m["gold_route"] == "task":
            extra = " → %s（%s）" % (m["gold_intent"], "→".join(m["gold_tools"]))
        elif m["gold_route"] == "feedback":
            extra = " → %s（语料 %s）" % (m["gold_label"], m["gold_num"])
        print("  %s [%-8s] %s%s" % (m["id"], m["gold_route"], m["text"], extra))
```
```

输出：

```text
```text
混合消息 19 条：办事线 8 / 反问澄清 1 / 反馈线 8 / 闲聊兜底 2
办事意图分布：{'cost_and_stock': 2, 'cheapest': 2, 'stock_check': 1, 'with_retry': 1, 'order_and_freight': 2}
反馈真假分布：{'好评': 5, '差评': 3}

  M01 [task    ] 我要买土豆送到乡下，一共要多少钱？还有货吗？ → cost_and_stock（查价格→查库存→算运费）
  M02 [task    ] 苹果和鸡蛋哪个便宜？ → cheapest（查价格→查价格）
  M03 [task    ] 番茄还有货吗？ → stock_check（查库存）
  M04 [task    ] 帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？ → with_retry（查价格→查价格→查库存→算运费）
  M05 [task    ] 订单 A1024 到哪了？送到公司运费多少？ → order_and_freight（查订单→算运费）
  M06 [task    ] 鸡蛋送到乡下多少钱？有货吗？ → cost_and_stock（查价格→查库存→算运费）
  M07 [task    ] 土豆和番茄谁便宜？ → cheapest（查价格→查价格）
  M08 [task    ] 订单 A1025 到哪了？小区要运费吗？ → order_and_freight（查订单→算运费）
  M09 [clarify ] 送到小区要运费吗？
  M10 [feedback] 包装结实，苹果一个没压坏，放心。 → 好评（语料 025）
  M11 [feedback] 退款到账了吗？昨天申请的退款到现在没动静。 → 差评（语料 011）
  M12 [feedback] 蔬菜新鲜，分量足，实惠。 → 好评（语料 016）
  M13 [feedback] 自提点太远了，能不能换一个近一点的自提点？ → 差评（语料 005）
  M14 [feedback] 团长回复很快，服务很好，点赞！ → 好评（语料 007）
  M15 [feedback] 水果发霉了，质量太差，投诉。 → 差评（语料 033）
  M16 [feedback] 强烈建议增加无接触配送，小区门口就行。 → 好评（语料 012）
  M17 [feedback] 今天的蔬菜很新鲜，谢谢团长，下次还买。 → 好评（语料 003）
  M18 [chat    ] 你好，在吗？
  M19 [chat    ] 谢谢啦
```
```

拆开看这份「原料仓」：

1. **19 条 = 8 办事 + 8 反馈 + 1 反问 + 2 闲聊**。这不是随便凑的数：每条路都要有，而且办事线 5 种意图每种至少 1 条（`cost_and_stock` 2、`cheapest` 2、`stock_check` 1、`with_retry` 1、`order_and_freight` 2）。
2. **`gold_route` / `gold_intent` / `gold_tools` / `gold_label` 四个标准答案**：
   - 办事看 `gold_tools`（该依次调哪几个工具）；
   - 反馈看 `gold_label`（真实好评/差评，取自第 18 课的 40 条标注语料）；
   - 反问、闲聊只要看 `gold_route`。
3. **故意放进一条「模型会判错」的留言（M10 = 语料 025）**。标准答案是好评，第 18 课朴素贝叶斯判成差评（「没压坏」被停用词和单字过滤塌成「压坏」）。**评测集里必须保留已知的错例** —— 只挑模型会做的题，验收就是自欺欺人。
4. **办事线的留出说法**：M06「鸡蛋送到乡下多少钱？有货吗？」、M07「土豆和番茄谁便宜？」、M08「订单 A1025 到哪了？小区要运费吗？」—— 商品、订单号、地址都换过，测路由是不是只会背 M01～M05。
5. **`get_message("M99")` 会抛 `KeyError`**：查不到就当场报错，不返回 `None`。这跟第 5 课字典取值的规矩一样：**不知道就炸，别让错误往下游流。**

---

## 八、第 2 步：前台导诊（`day32_router.py`，12 分钟）

这一步解决什么问题：**一句话该交给谁。** 用 8 条规则按固定顺序问下来，谁先命中就归谁。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_router.py —— 第 32 课·第 1 站：前台导诊（意图路由）

一句话要往哪条路走？路由只看「字面线索」，按固定顺序一条条问：
    规则 1  有订单号 + 订单/到哪   → 办事：order_and_freight（还必须有地址）
    规则 2  「查下 X 的…」         → 办事：with_retry（X 查不到就换另一个商品）
    规则 3  两个商品 + 便宜/比价    → 办事：cheapest
    规则 4  商品 + 库存词 + 价格词  → 办事：cost_and_stock（必须有地址）
    规则 5  商品 + 库存词          → 办事：stock_check
    规则 6  有办事词但缺参数        → 反问澄清 clarify（绝不硬编）
    规则 7  分词后还有词            → 反馈 feedback
    规则 8  其余                    → 闲聊 chat

为什么顺序不能乱？
    「订单 A1025 到哪了？小区要运费吗？」里既有「订单」又有「运费」，
    先问订单就是 order_and_freight；先问运费就会变成「缺商品」的反问。
    规则路由的本质 = 先问最具体的，再问最含糊的。

运行：python day32_router.py   （把 19 条消息的路由结果打出来）
"""
import day30_data as D30
from day18_data import tokenize18

PRODUCTS = list(D30.PRICE)       # ["番茄", "土豆", "苹果", "鸡蛋"]
ADDRS = list(D30.FREIGHT)        # ["小区", "公司", "乡下"]
ORDER_IDS = list(D30.ORDERS)     # ["A1024", "A1025", "A1026"]

STOCK_WORDS = ("还有货", "有货吗", "有货", "还有吗", "库存", "还剩", "还有多少")
PRICE_WORDS = ("多少钱", "价格", "几元", "多贵", "一共要多少", "要多少")
FREIGHT_WORDS = ("运费", "送到", "邮费")
CHEAP_WORDS = ("便宜", "比价", "谁贵", "哪个贵")
POLITE = {"谢谢", "点赞", "辛苦", "你好", "您好"}
# 评价词：一出现就说明这是「留言反馈」而不是「办事请求」
# （「苹果很新鲜，价格便宜，满意。」里有「价格」二字，但人家是在夸，不是在问价）
EVAL_WORDS = ("新鲜", "满意", "实惠", "好吃", "点赞", "太差", "发霉", "投诉",
              "压坏", "放心", "很快", "很好", "不错", "便宜")


def first_in(text, words):
    """在 text 里找 words 中最先出现的那个词；一个都没有返回 None"""
    best = None
    for w in words:
        i = text.find(w)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, w)
    return best[1] if best else None


def find_products(text):
    """找出句子里提到的商品，按在句中出现的先后排序"""
    hits = [(text.find(p), p) for p in PRODUCTS if p in text]
    hits.sort()
    return [p for _, p in hits]


def find_addr(text):
    """找出地址（小区 / 公司 / 乡下），多个取最先出现的"""
    return first_in(text, ADDRS)


def find_order(text):
    """找订单号：订单号是大写字母+数字，用户可能打成小写，统一转大写再找"""
    up = text.upper()
    hits = [(up.find(o), o) for o in ORDER_IDS if o in up]
    hits.sort()
    return hits[0][1] if hits else None


def has_any(text, words):
    """句子里有没有 words 中的任意一个"""
    return any(w in text for w in words)


def route(text):
    """
    一句话 → 路由结果字典：
        route   task / feedback / clarify / chat
        intent  办事线的 5 种意图之一（其余为 None）
        params  抽出来的参数（商品 / 地址 / 订单号…）
        why     为什么这么判（给人看的一句话）
        tokens  分词结果（反馈线直接用）
    """
    t = (text or "").strip()
    if not t:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "空消息，没法判断要干什么", "tokens": []}

    order = find_order(t)
    addr = find_addr(t)
    prods = find_products(t)
    stock_hit = has_any(t, STOCK_WORDS)
    price_hit = has_any(t, PRICE_WORDS)
    freight_hit = has_any(t, FREIGHT_WORDS)

    # ---- 规则 1：订单（最具体，先问它）----
    if order and ("订单" in t or "单号" in t or "到哪" in t):
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"order_id": order},
                    "why": "查到订单号 %s，但没说送到哪个地址（小区/公司/乡下）" % order,
                    "tokens": []}
        return {"route": "task", "intent": "order_and_freight",
                "params": {"order_id": order, "addr": addr},
                "why": "规则 1：有订单号 %s + 地址 %s" % (order, addr), "tokens": []}

    # ---- 规则 2：「查下 X 的…」：X 可能是表里没有的商品，走 with_retry ----
    if "查下" in t and "的" in t:
        i = t.find("查下") + 2
        j = t.find("的", i)
        bad = t[i:j].strip() if j > i else ""
        others = [p for p in prods if p != bad]
        if bad and others:
            if not addr:
                return {"route": "clarify", "intent": None,
                        "params": {"bad_product": bad, "product": others[0]},
                        "why": "想查 %s，但没说送到哪个地址" % bad, "tokens": []}
            return {"route": "task", "intent": "with_retry",
                    "params": {"bad_product": bad, "product": others[0], "addr": addr,
                               "fallback_product": others[0]},
                    "why": "规则 2：查下 %s（备选 %s）+ 地址 %s" % (bad, others[0], addr),
                    "tokens": []}

    # ---- 规则 3：两个商品 + 便宜/比价 → 比价 ----
    if len(prods) >= 2 and has_any(t, CHEAP_WORDS):
        return {"route": "task", "intent": "cheapest",
                "params": {"product": prods[0], "product2": prods[1]},
                "why": "规则 3：提到 %s 和 %s + 比价词" % (prods[0], prods[1]), "tokens": []}

    # ---- 规则 4：商品 + 库存词 + 价格词 → 总价与库存 ----
    if prods and stock_hit and price_hit:
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"product": prods[0]},
                    "why": "想算 %s 的总价，但没说送到哪个地址" % prods[0], "tokens": []}
        return {"route": "task", "intent": "cost_and_stock",
                "params": {"product": prods[0], "addr": addr},
                "why": "规则 4：商品 %s + 库存词 + 价格词 + 地址 %s" % (prods[0], addr),
                "tokens": []}

    # ---- 规则 5：商品 + 库存词（没问价）→ 只查库存 ----
    if prods and stock_hit:
        return {"route": "task", "intent": "stock_check",
                "params": {"product": prods[0]},
                "why": "规则 5：商品 %s + 库存词，没问价" % prods[0], "tokens": []}

    # ---- 规则 6：有办事的词，但缺关键参数 → 反问，不硬编 ----
    # 守卫：如果句子里有「评价词」且能切出关键词，那它其实是留言（在夸/在骂），不是办事
    tokens = tokenize18(t)
    is_opinion = has_any(t, EVAL_WORDS) and bool(tokens)
    if (freight_hit or price_hit or stock_hit or "查" in t) and not is_opinion:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址）",
                "tokens": []}

    # ---- 规则 7：能切出有信息量的词 → 反馈 ----
    if tokens:
        if len(tokens) <= 1 and tokens[0] in POLITE and len(t) <= 8:
            return {"route": "chat", "intent": None, "params": {},
                    "why": "只切出一个礼貌词「%s」且句子很短 → 当寒暄" % tokens[0],
                    "tokens": tokens}
        return {"route": "feedback", "intent": None, "params": {},
                "why": "规则 7：切出 %d 个关键词（%s）" % (len(tokens), " ".join(tokens)),
                "tokens": tokens}

    # ---- 规则 8：兜底 ----
    return {"route": "chat", "intent": None, "params": {},
            "why": "没有办事线索，也切不出关键词 → 兜底话术", "tokens": tokens}


if __name__ == "__main__":
    import day32_data as D
    print("=" * 70)
    print("19 条消息的路由结果（对照 gold_route）")
    print("=" * 70)
    ok = 0
    for m in D.MESSAGES:
        r = route(m["text"])
        good = r["route"] == m["gold_route"] and (
            m["gold_intent"] is None or r["intent"] == m["gold_intent"])
        ok += good
        print("%s %s [%s] → %-8s %-16s %s" % (
            "✓" if good else "×", m["id"], m["gold_route"],
            r["route"], r["intent"] or "-", m["text"]))
        print("       为什么：%s" % r["why"])
    print()
    print("路由正确：%d / %d" % (ok, len(D.MESSAGES)))
```
```

输出：

```text
```text
======================================================================
19 条消息的路由结果（对照 gold_route）
======================================================================
✓ M01 [task] → task     cost_and_stock   我要买土豆送到乡下，一共要多少钱？还有货吗？
       为什么：规则 4：商品 土豆 + 库存词 + 价格词 + 地址 乡下
✓ M02 [task] → task     cheapest         苹果和鸡蛋哪个便宜？
       为什么：规则 3：提到 苹果 和 鸡蛋 + 比价词
✓ M03 [task] → task     stock_check      番茄还有货吗？
       为什么：规则 5：商品 番茄 + 库存词，没问价
✓ M04 [task] → task     with_retry       帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？
       为什么：规则 2：查下 西瓜（备选 番茄）+ 地址 小区
✓ M05 [task] → task     order_and_freight 订单 A1024 到哪了？送到公司运费多少？
       为什么：规则 1：有订单号 A1024 + 地址 公司
✓ M06 [task] → task     cost_and_stock   鸡蛋送到乡下多少钱？有货吗？
       为什么：规则 4：商品 鸡蛋 + 库存词 + 价格词 + 地址 乡下
✓ M07 [task] → task     cheapest         土豆和番茄谁便宜？
       为什么：规则 3：提到 土豆 和 番茄 + 比价词
✓ M08 [task] → task     order_and_freight 订单 A1025 到哪了？小区要运费吗？
       为什么：规则 1：有订单号 A1025 + 地址 小区
✓ M09 [clarify] → clarify  -                送到小区要运费吗？
       为什么：有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址）
✓ M10 [feedback] → feedback -                包装结实，苹果一个没压坏，放心。
       为什么：规则 7：切出 4 个关键词（包装 苹果 压坏 放心）
✓ M11 [feedback] → feedback -                退款到账了吗？昨天申请的退款到现在没动静。
       为什么：规则 7：切出 4 个关键词（退款 到账 退款 没动静）
✓ M12 [feedback] → feedback -                蔬菜新鲜，分量足，实惠。
       为什么：规则 7：切出 4 个关键词（蔬菜 新鲜 分量 实惠）
✓ M13 [feedback] → feedback -                自提点太远了，能不能换一个近一点的自提点？
       为什么：规则 7：切出 3 个关键词（自提点 太远 自提点）
✓ M14 [feedback] → feedback -                团长回复很快，服务很好，点赞！
       为什么：规则 7：切出 6 个关键词（团长 回复 很快 服务 很好 点赞）
✓ M15 [feedback] → feedback -                水果发霉了，质量太差，投诉。
       为什么：规则 7：切出 5 个关键词（水果 发霉 质量 太差 投诉）
✓ M16 [feedback] → feedback -                强烈建议增加无接触配送，小区门口就行。
       为什么：规则 7：切出 5 个关键词（建议 无接触 配送 小区 门口）
✓ M17 [feedback] → feedback -                今天的蔬菜很新鲜，谢谢团长，下次还买。
       为什么：规则 7：切出 3 个关键词（蔬菜 新鲜 团长）
✓ M18 [chat] → chat     -                你好，在吗？
       为什么：没有办事线索，也切不出关键词 → 兜底话术
✓ M19 [chat] → chat     -                谢谢啦
       为什么：没有办事线索，也切不出关键词 → 兜底话术

路由正确：19 / 19
```
```

### 8.1 八条规则，排成一张表

| 规则 | 命中条件 | 去向 | 抽出什么参数 | 例子 |
|---|---|---|---|---|
| 1 | 有订单号 + 「订单/单号/到哪」 | `order_and_freight` | `order_id`、`addr`（缺地址 → 反问） | M05、M08 |
| 2 | 含「查下」+「的」 | `with_retry` | `bad_product`、`product`、`addr`、`fallback_product` | M04 |
| 3 | 两个商品 + 便宜/比价/谁贵 | `cheapest` | `product`、`product2`（按出现先后） | M02、M07 |
| 4 | 商品 + 库存词 + 价格词 | `cost_and_stock` | `product`、`addr`（缺地址 → 反问） | M01、M06 |
| 5 | 商品 + 库存词（没问价） | `stock_check` | `product` | M03 |
| 6 | 有运费/价格/库存/查，但信息不全 | `clarify`（反问） | 无 | M09 |
| 7 | 分词后还有词 | `feedback` | `tokens` | M10～M17 |
| 8 | 其余 | `chat`（兜底） | 无 | M18、M19 |

### 8.2 为什么顺序不能乱：M05 的两副面孔

看 M05：「**订单 A1024 到哪了？送到公司运费多少？**」这句话里同时有「订单」「公司」「运费」三个线索。

- 按现在的顺序：规则 1 先问订单 → 认出 `A1024` + `公司` → `order_and_freight` ✓
- 如果先问「运费」：规则 6 看到「运费」就以为缺商品 → `clarify` ✗

第 6 步的对照实验会实测：把订单规则挪到后面，**19 条里错 2 条（M05、M08），路由掉到 17/19**。

> 记住：**规则路由是单行道，最具体的规则必须排最前面。** 判断「具体」的标准：能抽出更多参数、更不容易误伤的，排前面。

### 8.3 四个值得学的写法

1. **`first_in(text, words)` 按「最先出现的位置」选，不是按列表顺序选。**
   M07「土豆和番茄谁便宜？」里，`PRODUCTS` 列表顺序是 `["番茄","土豆",...]`，如果按列表顺序取，会得到「番茄、土豆」；按出现位置取，才是「土豆、番茄」。`find_products` 先收集 `(位置, 商品)` 再 `sort()`，就是为了保住用户说的先后。
2. **订单号统一转大写再找。** `find_order` 用 `text.upper()` 再比 `A1024`，这样用户打「订单 a1024 到哪了」也认得。第 7 步的坑 4 会演示：如果先过一遍 `clean_text()`（它会把字母转小写），订单号就变成 `a1024`，查表直接查不到。
3. **「查下 X 的…」用字符串切片，不用正则。**
   ```python
   i = t.find("查下") + 2
   j = t.find("的", i)
   bad = t[i:j].strip() if j > i else ""
   ```
   `find("查下")` 给出「查」字的位置，`+2` 跳过「查下」两个字，`find("的", i)` 从那里往后找「的」。切出来的 `bad = "西瓜"` 哪怕不在价格表里也没关系 —— 第 31 课的 `with_retry` 本来就准备了「查不到就换番茄」的退路。
4. **规则 6 的守卫：`is_opinion`。** 这是写本课代码时真实踩到的坑：
   - 「苹果很新鲜，**价格**便宜，满意。」是**夸**，但句子里有「价格」二字，规则 6 会把它当成问价 → 误判成反问；
   - 加上守卫「有评价词（新鲜/满意/实惠/便宜…）且能切出关键词 → 不算办事」，它就正确走反馈了；
   - 同时 M09「送到小区要运费吗？」没有任何评价词 → 照样反问，**没有把该拦的放跑**。
   第 7 步的坑 8 会专门演示这个「办事词和评价词打架」的现场。

### 8.4 规则路由的天花板在哪

规则路由的好处是**透明、可打印、零成本、100% 可复现**。坏处是**词表一定会撞车、不会举一反三**：

| 用户说 | 规则路由 | 人一眼就懂的问题 |
|---|---|---|
| 「我要退款」 | 走反馈，判差评（坑 1） | 用户是想办事，不是想被登记 |
| 「苹果多少钱」 | 反问（因为能力清单里没有「只查价」这一条） | 该查价格，或者至少说清「只查价还没学会」 |
| 「今儿个土豆啥价」 | 反问（「啥价」不在价格词表） | 口语变体规则覆盖不到 |

**怎么办？** 两条路：一是把词表当「配置」持续补（加「啥价/咋卖/几块」）；二是当句子花样太多时，才值得让第 30 课的模型来当路由。**先用规则把 80% 拿下，再考虑模型** —— 这是工程上的默认顺序。

---

## 九、第 3 步：反馈专线（`day32_feedback.py`，15 分钟）

这一步解决什么问题：**一条留言进来，自动给出五个结论** —— 切出哪些词、好评还是差评、关键词是哪三个、最像哪三条老留言、该归到哪一堆。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_feedback.py —— 第 32 课·第 2 站：反馈专线（一条留言的五道工序）

把一条留言丢进来，依次过五道工序，全部复用前面课的老零件：
    ① 分词     tokenize18（第 16 课清洗 + 第 18 课扩展词典）
    ② 情感     day18 朴素贝叶斯（30 条训练、10 条测试，留出 9/10）
    ③ 关键词   day17 TF-IDF（语料 40 条的 idf，词只认 70 词词表）
    ④ 相似检索 余弦相似度（第 17 课）找 40 条里最像的 3 条
    ⑤ 主题堆   第 20 课层次聚类第 34 轮喊停的 6 堆 → 看它「平均最像哪一堆」

五道工序都是「读」：不改任何文件、不训练任何新东西。
运行：python day32_feedback.py   （体检 + 分析 025 那条）
"""
import math
from collections import Counter

import day18_data as D18
import day18_predict as P18
import day18_train as T18
import day20_data as D20
import day20_cluster as C20
from day17_data import doc_freq, compute_idf
from day17_tfidf import compute_tf, compute_tfidf

HERE_STOP_AT = 34            # 第 20 课定的：合到第 34 轮喊停 → 6 堆


def snapshot(history, n, stop_after):
    """把合并历史重放一遍，合到第 stop_after 轮就停，返回当前所有堆（成员下标）"""
    clusters = [[i] for i in range(n)]
    for step, d, left, right, merged in history:
        if step > stop_after:
            break
        for idx in [c for c in clusters if c == left or c == right]:
            clusters.remove(idx)
        clusters.append(merged)
    return clusters


class FeedbackAnalyzer:
    """反馈专线：初始化一次，之后每条留言都能 analyze()"""

    def __init__(self):
        # ---------- 语料 40 条（编号、原文、标签）----------
        self.rows = D18.load_corpus()
        self.text_of = {num: text for num, text, _ in self.rows}
        self.label_of = {num: label for num, _, label in self.rows}

        # ---------- ② 情感模型：30 条训练（固定种子 42，和第 18 课完全一样）----------
        train_rows, self.test_rows = D18.split_data(self.rows)
        self.nb = T18.train(train_rows)

        # ---------- ③④ 向量：复用第 20 课的 40×70 TF-IDF 矩阵 ----------
        m = D20.build_matrix()
        self.nums = m["nums"]          # 40 个编号
        self.docs = m["docs"]          # 40 条分词
        self.vocab = m["vocab"]        # 70 个词
        self.vectors = m["vectors"]    # 40 行 × 70 列
        idf = compute_idf(doc_freq(self.docs), len(self.docs))
        self.idf = idf

        # ---------- ⑤ 聚类：第 20 课层次聚类，第 34 轮喊停 ----------
        n = len(self.nums)
        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                d = D20.distance(self.vectors[i], self.vectors[j])
                dist[i][j] = d
                dist[j][i] = d
        self.history = C20.agglomerate(dist, n, link="average")
        raw = snapshot(self.history, n, HERE_STOP_AT)
        # 排序规则写死：条数多的在前；条数相同按「最小成员下标」排 → 每次运行堆号不变
        raw.sort(key=lambda c: (-len(c), c[0]))
        self.clusters = raw                       # [[下标...], ...] 6 堆
        self.cluster_of = {}                      # 语料下标 → 堆号 1..6
        for k, members in enumerate(raw, 1):
            for i in members:
                self.cluster_of[i] = k
        self.cluster_info = {}                    # 堆号 → 条数 / 好评数 / 差评数 / 成员编号
        for k, members in enumerate(raw, 1):
            nums = [self.nums[i] for i in members]
            cnt = Counter(self.label_of[x] for x in nums)
            self.cluster_info[k] = {"size": len(nums), "好评": cnt["好评"], "差评": cnt["差评"],
                                    "nums": nums}

    # ---------- 工具：余弦（第 17 课原样）----------
    @staticmethod
    def cosine(a, b):
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        if na == 0 or nb == 0:
            return 0.0
        return sum(x * y for x, y in zip(a, b)) / (na * nb)

    def analyze(self, text):
        """一条留言 → 五道工序的结果字典"""
        # ① 分词
        tokens = D18.tokenize18(text)

        # ② 情感（和 day18_predict 同一个函数）
        label, good_score, bad_score, _ = P18.predict(self.nb, text)

        # ③ 关键词：tf 的分母用「这条的全部词数」；词不在 70 词词表里就没有 idf
        tf = compute_tf(tokens)
        row = compute_tfidf(tf, self.idf)
        keywords = sorted([(w, s) for w, s in row.items() if s > 0],
                          key=lambda kv: -kv[1])[:3]

        # ④ 相似检索：把这条也铺成 70 维向量，和 40 条逐条算余弦
        vec = [row.get(w, 0.0) for w in self.vocab]
        sims = [self.cosine(vec, v) for v in self.vectors]
        order = sorted(range(len(sims)), key=lambda i: -sims[i])
        similar = [{"num": self.nums[i], "sim": sims[i],
                    "label": self.label_of[self.nums[i]],
                    "text": self.text_of[self.nums[i]]} for i in order[:3]]

        # ⑤ 主题堆：对每一堆算「和堆内成员的平均相似度」，取最高的那堆
        cluster_id, cluster_avg = None, 0.0
        if any(vec):                                    # 空向量不进堆（全是 0 没法定）
            best = None
            for k, members in enumerate(self.clusters, 1):
                avg = sum(sims[i] for i in members) / len(members)
                if best is None or avg > best[0] + 1e-12:
                    best = (avg, k)
            cluster_avg, cluster_id = best

        return {
            "text": text, "tokens": tokens,
            "sentiment": label, "good_score": good_score, "bad_score": bad_score,
            "keywords": keywords, "vector": vec, "similar": similar,
            "cluster": cluster_id, "cluster_avg": cluster_avg,
            "cluster_name": D.CLUSTER_NAMES.get(cluster_id, "未归类"),
            "cluster_size": self.cluster_info[cluster_id]["size"] if cluster_id else 0,
        }


# 延迟导入数据表（放这里避免和类定义绕在一起）
import day32_data as D  # noqa: E402


if __name__ == "__main__":
    A = FeedbackAnalyzer()
    print("语料 %d 条 ｜ 训练 %d / 测试 %d ｜ 词表 %d" % (
        len(A.rows), len(A.rows) - len(A.test_rows), len(A.test_rows), len(A.vocab)))
    print()
    print("6 堆（第 34 轮喊停，按条数排序）：")
    for k in range(1, 7):
        info = A.cluster_info[k]
        print("  堆%d %-12s %2d 条（好评 %2d / 差评 %2d）：%s" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            ",".join(info["nums"])))
    print()
    demo = "包装结实，苹果一个没压坏，放心。"
    r = A.analyze(demo)
    print("分析示例：%s" % demo)
    print("  分词  ：%s" % " ".join(r["tokens"]))
    print("  情感  ：%s（好评 %.3f / 差评 %.3f）" % (r["sentiment"], r["good_score"], r["bad_score"]))
    print("  关键词：%s" % " / ".join("%s %.4f" % (w, s) for w, s in r["keywords"]))
    print("  相似  ：%s" % " / ".join("%s %.4f" % (s["num"], s["sim"]) for s in r["similar"]))
    print("  主题堆：堆%d %s（平均相似度 %.4f，共 %d 条）" % (
        r["cluster"], r["cluster_name"], r["cluster_avg"], r["cluster_size"]))
```
```

输出：

```text
```text
语料 40 条 ｜ 训练 30 / 测试 10 ｜ 词表 70

6 堆（第 34 轮喊停，按条数排序）：
  堆1 包装破损·退款补发    11 条（好评  2 / 差评  9）：025,006,037,017,030,008,038,011,040,002,029
  堆2 价格品质·水果蔬菜     9 条（好评  7 / 差评  2）：019,010,033,036,015,013,024,020,027
  堆3 团长服务·缺货       6 条（好评  3 / 差评  3）：007,021,004,026,032,035
  堆4 配送时效          6 条（好评  4 / 差评  2）：012,009,031,028,014,022
  堆5 自提点           4 条（好评  1 / 差评  3）：018,001,005,034
  堆6 新鲜蔬菜          4 条（好评  3 / 差评  1）：023,039,003,016

分析示例：包装结实，苹果一个没压坏，放心。
  分词  ：包装 苹果 压坏 放心
  情感  ：差评（好评 -18.078 / 差评 -17.085）
  关键词：放心 0.9989 / 压坏 0.8976 / 苹果 0.7699
  相似  ：025 1.0000 / 006 0.6628 / 037 0.6335
  主题堆：堆1 包装破损·退款补发（平均相似度 0.2702，共 11 条）
```
```

### 9.1 五道工序，每一道都来自前面某一课

| 工序 | 干什么 | 来自哪课 | 复用的函数 | 025 的实际结果 |
|---|---|---|---|---|
| ① 分词 | 清洗 + 正向最大匹配 + 过滤单字/停用词 | 第 16、18 课 | `tokenize18` | `包装 苹果 压坏 放心`（4 个词） |
| ② 情感 | 先验 + 各词 log 概率相加，谁大判谁 | 第 18 课 | `T18.train` + `P18.predict` | 好评 -18.078 / 差评 -17.085 → **差评**（判错） |
| ③ 关键词 | TF × IDF，取前 3 | 第 17 课 | `compute_tf` / `compute_tfidf` | 放心 0.9989 / 压坏 0.8976 / 苹果 0.7699 |
| ④ 相似检索 | 和 40 条逐条算余弦，取前 3 | 第 17 课 | `cosine` | 025 1.0000 / 006 0.6628 / 037 0.6335 |
| ⑤ 归堆 | 和 6 堆各算「平均相似度」，取最高 | 第 20 课 | `agglomerate` + `snapshot(34)` | 堆1 包装破损·退款补发（平均 0.2702） |

> 记住：**项目不是把课重讲一遍，是把课里的函数原样接起来。** 五道工序一行新算法都没有。

### 9.2 为什么要 `FeedbackAnalyzer` 这个类

如果写成 5 个散装函数，每来一条留言就要：读 40 条 CSV → 切分 → 训练 NB → 建 40×70 矩阵 → 跑 39 轮聚类 → 才算一条。19 条消息就要重复 19 遍，慢不说，还容易「这条用 A 词典那条用 B 词典」。

`FeedbackAnalyzer()` 在 `__init__` 里把**只跟语料有关**的东西算一次（NB 模型、词表、40 个向量、6 堆成员），之后每条留言只做 `analyze()` 里的轻活。这就是「**重的活初始化做一次，轻的活每条做**」。

```python
_FB = None          # day32_assistant.py 里：全局只建一次
def get_feedback():
    global _FB
    if _FB is None:
        _FB = FeedbackAnalyzer()
    return _FB
```

### 9.3 三个细节，看懂了才算真懂

**细节 1：`snapshot()` 是「重放」合并历史。**
第 20 课的 `agglomerate()` 一次把 39 轮合并全跑完，只返回历史记录。我们要的是「第 34 轮时场上有哪 6 堆」，所以拿历史记录**从头重放**，放到第 34 轮就停：

```python
for step, d, left, right, merged in history:
    if step > stop_after:
        break
    ...
```

**细节 2：堆号必须排死，不然每次运行名字会乱。**
`raw.sort(key=lambda c: (-len(c), c[0]))`：先按条数从多到少；条数相同的（堆3 和堆4 都是 6 条）按「最小成员下标」排。这样堆1 永远是那 11 条，堆3 永远是团长服务那 6 条，课文里的数字才每次对得上。**任何会「打乱顺序」的地方，都要显式写死排序规则。**

**细节 3：6 堆是按「用词」分的，不是按「态度」分的。**
看体检输出：

| 堆 | 主题名（人起的） | 条数 | 好评 | 差评 | 读法 |
|---|---|---|---|---|---|
| 堆1 | 包装破损·退款补发 | 11 | 2 | 9 | 混着 017、025 两条好评 |
| 堆2 | 价格品质·水果蔬菜 | 9 | 7 | 2 | 以好评为主，但混着 033、036 差评 |
| 堆3 | 团长服务·缺货 | 6 | 3 | 3 | 一半一半 |
| 堆4 | 配送时效 | 6 | 4 | 2 | 夸准时和骂太慢在一堆 |
| 堆5 | 自提点 | 4 | 1 | 3 | 主要是抱怨太远 |
| 堆6 | 新鲜蔬菜 | 4 | 3 | 1 | 主要是夸新鲜 |

堆1 里「包装破了要退款」和「包装很好放心」挨在一起，因为**它们都用了「包装」「苹果」这些词** —— 聚类只看用词像不像，不懂「破了」是骂、「放心」是夸。所以：**堆号只能当「主题标签」，不能当「情感标签」**。第 6 步实验 6 会实测：拿堆号多数票去猜好评差评，只有 29/40 = 72.5%，远不如 NB 的 90%。

### 9.4 手算跟着走一遍：025 的五道工序

留言：**「包装结实，苹果一个没压坏，放心。」**

| 工序 | 一步一步 | 结果 |
|---|---|---|
| ① 分词 | 清洗 → `包装 结实 苹果 一个 没 压坏 放心` → 单字和停用词（一个、没）过滤 | `包装 / 苹果 / 压坏 / 放心` |
| ② 情感 | 好评：-0.629 + (-3.885) + (-4.290) + (-4.984) + (-4.290) = -18.078；差评：-0.762 + (-3.777) + (-3.489) + (-4.182) + (-4.875) = -17.085 | 差评领先 0.993 → 判**差评**（错） |
| ③ 关键词 | 「放心」tf = 1/4 = 0.25，df = 2 → idf = ln(40/2)+1 = 3.9957 → 0.25×3.9957 = 0.9989 | 放心 0.9989 排第 1 |
| ④ 相似 | 和 006 点积 1.677052 ÷ (1.709023×1.480562) = 0.662784 | 006 0.6628 排第 2 |
| ⑤ 归堆 | 堆1 的 11 个成员相似度相加 ÷ 11 = 0.270202；堆2 只有 0.0207、堆3 和堆6 是 0.0000 | 归**堆1** |

**为什么 025 判错，助手还照常输出？** 因为模型判错是**已知的、可接受的**（90% 不是 100%）。助手的职责不是「永远对」，而是**把判断依据一起交出来**：`好评 -18.078 / 差评 -17.085` 两个分数都打印，人一看「只差 0.993」就知道这条不稳，该人工复核。

> 记住：**上线不是要求模型 100% 对，而是要求「错的时候看得出来」。** 分数、相似度、堆号全放进 `detail`，就是给人复核用的。

### 9.5 一个必须说破的「假高分」

评测集里的 8 条反馈留言，本来就在 40 条语料里。所以 `analyze()` 找相似时，Top1 必然是自己，相似度 1.0000。**这不是检索能力强，这是抄答案。** 真实新留言的相似度只有 0.45～0.74（第 6 步实验 5 实测）。课文里所有涉及「新留言」的地方（作业 2、实验 5、坑 6）都换成语料外的新句子，就是为了不被这个假高分骗到。

---

## 十、第 4 步：办事专线（`day32_task.py`，10 分钟）

这一步解决什么问题：**第 31 课的入口是一条已经拆好的任务字典，可用户只会说人话。** 本步把路由抽出来的参数，装成第 31 课认识的形状，再交给 `run_task()` 去跑。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_task.py —— 第 32 课·第 3 站：办事专线（自然语言 → 任务 → 多步 Agent）

第 31 课的入口是「一条已经拆好的任务字典」（TASKS 里那 5 条）：
    {"id":"T1","intent":"cost_and_stock","product":"土豆","addr":"乡下",...}
现实里用户不会递字典，只会说人话：
    「我要买土豆送到乡下，一共要多少钱？还有货吗？」
本文件干两件事：
    ① build_task()：把路由抽出来的参数，装成第 31 课认识的「任务字典」
    ② run_task_text()：交给 day31_agent.run_task 跑，再把答案拼成人话
不重写规划器、不重写循环、不重写工具 —— 全部复用。
运行：python day32_task.py   （把 8 条办事消息跑一遍）
"""
import day31_agent as A31
import day31_data as D31
import day32_router as R

# 每种意图「必须带哪些参数」，缺一个就交不出差（和 day31_data.PLANS 一一对应）
REQUIRED = {
    "cost_and_stock": ["product", "addr"],
    "cheapest": ["product", "product2"],
    "stock_check": ["product"],
    "with_retry": ["bad_product", "product", "addr"],
    "order_and_freight": ["order_id", "addr"],
}


def build_task(mid, r):
    """
    路由结果 r（route == "task"）→ 第 31 课格式的任务字典。
    参数不够就抛 ValueError —— 宁可当场报错，也不要带着半截参数去跑工具。
    """
    intent = r["intent"]
    if intent not in REQUIRED:
        raise ValueError("不认识的意图：%s" % intent)
    params = dict(r["params"])
    missing = [k for k in REQUIRED[intent] if k not in params]
    if missing:
        raise ValueError("%s 缺少参数：%s" % (intent, missing))

    task = {"id": mid, "intent": intent, "q": r.get("text", "")}
    task.update(params)
    if intent == "with_retry" and "fallback_product" not in task:
        task["fallback_product"] = task["product"]     # 失败时的退路：换回正常商品
    return task


def run_task_text(mid, r, max_steps=8, max_retry=1):
    """自然语言（经路由）→ 跑完多步 Agent → 返回结果字典"""
    task = build_task(mid, r)
    res = A31.run_task(task, max_steps=max_steps, max_retry=max_retry)
    reply = "；".join(res["answer"]) if res["answer"] else "（没查到可用信息）"
    return {"task": task, "res": res, "reply": reply}


if __name__ == "__main__":
    import day32_data as D
    print("=" * 72)
    print("8 条办事消息 → 任务字典 → 第 31 课 Agent 跑完")
    print("=" * 72)
    ok = 0
    for m in D.MESSAGES:
        if m["gold_route"] != "task":
            continue
        r = R.route(m["text"])
        out = run_task_text(m["id"], r)
        res = out["res"]
        tools = [t["tool"] for t in res["trace"] if t["kind"] == "call"]
        good = res["stop_by"] == "finish" and tools == m["gold_tools"]
        ok += good
        print("%s %s [%s] 共 %d 步，停于 %s" % (
            "✓" if good else "×", m["id"], out["task"]["intent"],
            res["n_steps"], res["stop_by"]))
        print("     工具链：%s" % " → ".join(tools))
        print("     回答  ：%s" % out["reply"])
    print()
    print("办事端到端通过：%d / 8" % ok)
```
```

输出：

```text
```text
========================================================================
8 条办事消息 → 任务字典 → 第 31 课 Agent 跑完
========================================================================
✓ M01 [cost_and_stock] 共 3 步，停于 finish
     工具链：查价格 → 查库存 → 算运费
     回答  ：查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下 运费 十元
✓ M02 [cheapest] 共 2 步，停于 finish
     工具链：查价格 → 查价格
     回答  ：查价格(苹果)=苹果 六元 一斤；查价格(鸡蛋)=鸡蛋 八元 一斤
✓ M03 [stock_check] 共 1 步，停于 finish
     工具链：查库存
     回答  ：查库存(番茄)=番茄 还剩 十份
✓ M04 [with_retry] 共 4 步，停于 finish
     工具链：查价格 → 查价格 → 查库存 → 算运费
     回答  ：查价格(番茄)=番茄 五元 一斤；查库存(番茄)=番茄 还剩 十份；算运费(小区)=小区 免 运费
✓ M05 [order_and_freight] 共 2 步，停于 finish
     工具链：查订单 → 算运费
     回答  ：查订单(A1024)=订单 A1024 已 发货；算运费(公司)=公司 运费 五元
✓ M06 [cost_and_stock] 共 3 步，停于 finish
     工具链：查价格 → 查库存 → 算运费
     回答  ：查价格(鸡蛋)=鸡蛋 八元 一斤；查库存(鸡蛋)=鸡蛋 还剩 五份；算运费(乡下)=乡下 运费 十元
✓ M07 [cheapest] 共 2 步，停于 finish
     工具链：查价格 → 查价格
     回答  ：查价格(土豆)=土豆 三斤 十元；查价格(番茄)=番茄 五元 一斤
✓ M08 [order_and_freight] 共 2 步，停于 finish
     工具链：查订单 → 算运费
     回答  ：查订单(A1025)=订单 A1025 已 签收；算运费(小区)=小区 免 运费

办事端到端通过：8 / 8
```
```

### 10.1 一张「必填参数表」管住所有意图

```python
REQUIRED = {
    "cost_and_stock": ["product", "addr"],
    "cheapest": ["product", "product2"],
    "stock_check": ["product"],
    "with_retry": ["bad_product", "product", "addr"],
    "order_and_freight": ["order_id", "addr"],
}
```

它和 `day31_data.PLANS` 是一一对应的：`PLANS` 说「每种意图要调哪几个工具、参数从哪来」，`REQUIRED` 说「交任务前必须带齐哪些键」。缺一个就在 `build_task` 里当场 `raise ValueError` —— **宁可现在报错，也不要带着半截参数去跑工具**。第 7 步的坑 3 会演示「不校验硬跑」的后果：任务少了 `addr`，工具收到字面量 `"addr"` 去查运费，失败后 planner 跳过这一步，最后 `stop_by=finish`、答案只有 2 段 —— **看着成功，其实少了一段运费**。

### 10.2 M04 的完整轨迹：为什么 4 步只答 3 段

M04：「帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？」

| 步 | 大脑决定 | 办事单 | 结果 | 账本 memory |
|---|---|---|---|---|
| 1 | 第 1/4 步：查价格 | `查价格(西瓜)` | ✗ 没有这个商品：西瓜（执行阶段失败） | 不入账 |
| 2 | 上一步失败，按备选改成 `查价格(番茄)` 重试 | `查价格(番茄)` | ✓ 番茄 五元 一斤 | +1 段 |
| 3 | 第 3/4 步：查库存 | `查库存(番茄)` | ✓ 番茄 还剩 十份 | +1 段 |
| 4 | 第 4/4 步：算运费 | `算运费(小区)` | ✓ 小区 免 运费 | +1 段 |
| 5 | 4 步全成功 → finish 收尾 | — | 拼 3 段答案 | 3 段 |

所以 M04 `n_steps=4`、`stop_by=finish`、答案 3 段。**失败的那一步进了 trace（给人看），没进 memory（给答案用）** —— 这就是第 31 课「两本账」的实战样子。

### 10.3 八条办事消息的验收口径

「端到端通过」要同时满足三个条件，缺一不算：

1. `route == "task"` 且 `intent == gold_intent`（路由判对意图）；
2. `tools == gold_tools`（工具链完全一致，顺序也对）；
3. `stop_by == "finish"`（正常收尾，不是步数用尽被截断）。

实测 8/8：M01 3 步、M02 2 步、M03 1 步、M04 4 步、M05 2 步、M06 3 步、M07 2 步、M08 2 步，合计 19 次工具调用。

> 记住：**验收口径要写死成「同时满足哪几条」，不能只写「差不多对」。** 只对工具、不对意图，或者被截断也算过，都是放水。

---

## 十一、第 5 步：总调度（`day32_assistant.py`，12 分钟）

这一步解决什么问题：**把四条路装进一个入口 `handle(mid, text)`，批量跑 19 条、算 4 个指标、写 2 个文件。**

```python
```python
# -*- coding: utf-8 -*-
"""
day32_assistant.py —— 第 32 课·第 4 站：总调度（一个入口、四条出路）

    handle(mid, text)
        │
        ├─ ① 路由  day32_router.route(text)           前台导诊
        │
        ├─ task     → day32_task.run_task_text(...)   办事专线（第 31 课 Agent）
        ├─ feedback → FeedbackAnalyzer.analyze(...)   反馈专线（第 16/17/18/20 课）
        ├─ clarify  → 反问话术（缺什么问什么）
        └─ chat     → 兜底话术（告诉用户能干什么）

    batch()  19 条混合消息跑一遍 → 对照标准答案算四个指标 → 写文件
        code/助手报告.md     给人看
        code/助手记录.json   给程序看（下一课/别的系统可以直接读）

运行：
    python day32_assistant.py                批量跑 19 条，写报告
    python day32_assistant.py --ask "番茄还有货吗？"   单条问答
"""
import json
import os
import sys
import time

import day32_data as D
import day32_router as R
import day32_task as TK
from day32_feedback import FeedbackAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))

FEEDBACK_REPLY = ("已登记为【%s】（好评 %.3f / 差评 %.3f）；"
                  "关键词：%s；最像：%s；归入 堆%s %s")
CLARIFY_REPLY = ("想帮您办，但还缺信息：%s。请补充商品名（番茄/土豆/苹果/鸡蛋）、"
                 "地址（小区/公司/乡下）或订单号（A1024…）。")
CHAT_REPLY = ("您好！我可以帮您：① 查价格/库存/运费/订单"
              "（例：土豆送到乡下多少钱？还有货吗？）② 登记留言反馈（直接说您想说的话）。")
EMPTY_REPLY = "（空消息）请说一句话，我才能知道您要办什么。"

_FB = None          # 反馈专线只初始化一次（训练 NB + 聚类要一点时间）


def get_feedback():
    global _FB
    if _FB is None:
        _FB = FeedbackAnalyzer()
    return _FB


def handle(mid, text):
    """核心入口：一句话 → 一条统一格式的记录"""
    r = R.route(text)
    rec = {"id": mid, "input": text, "route": r["route"], "intent": r["intent"],
           "why": r["why"], "reply": "", "detail": {}}

    if not (text or "").strip():
        rec["reply"] = EMPTY_REPLY
        return rec

    if r["route"] == "task":
        out = TK.run_task_text(mid, r)
        rec["reply"] = out["reply"]
        rec["detail"] = {"task": out["task"],
                         "n_steps": out["res"]["n_steps"],
                         "stop_by": out["res"]["stop_by"],
                         "tools": [t["tool"] for t in out["res"]["trace"] if t["kind"] == "call"],
                         "answer": out["res"]["answer"]}
    elif r["route"] == "feedback":
        fb = get_feedback().analyze(text)
        sim_txt = " ".join("%s(%.3f)" % (s["num"], s["sim"]) for s in fb["similar"])
        kw_txt = " / ".join("%s %.3f" % (w, s) for w, s in fb["keywords"]) or "（无）"
        rec["reply"] = FEEDBACK_REPLY % (
            fb["sentiment"], fb["good_score"], fb["bad_score"], kw_txt, sim_txt,
            fb["cluster"] if fb["cluster"] else "-", fb["cluster_name"])
        rec["detail"] = {k: fb[k] for k in (
            "tokens", "sentiment", "good_score", "bad_score", "keywords",
            "similar", "cluster", "cluster_name", "cluster_avg")}
    elif r["route"] == "clarify":
        rec["reply"] = CLARIFY_REPLY % r["why"]
    else:
        rec["reply"] = CHAT_REPLY
    return rec


def evaluate(records, messages):
    """对照 gold 算四个指标（只评测，不参与上面的 handle）"""
    msg_of = {m["id"]: m for m in messages}
    n_route = n_task = n_task_ok = n_fb = n_fb_ok = n_chat = n_chat_ok = 0
    for rec in records:
        m = msg_of[rec["id"]]
        n_route += (rec["route"] == m["gold_route"])
        if m["gold_route"] == "task":
            n_task += 1
            d = rec["detail"]
            if (rec["route"] == "task" and rec["intent"] == m["gold_intent"]
                    and d.get("stop_by") == "finish" and d.get("tools") == m["gold_tools"]):
                n_task_ok += 1
        elif m["gold_route"] == "feedback":
            n_fb += 1
            if rec["route"] == "feedback" and rec["detail"]["sentiment"] == m["gold_label"]:
                n_fb_ok += 1
        elif m["gold_route"] in ("chat", "clarify"):
            n_chat += 1
            n_chat_ok += (rec["route"] == m["gold_route"])
    return {"n": len(records), "route_ok": n_route, "task": n_task, "task_ok": n_task_ok,
            "fb": n_fb, "fb_ok": n_fb_ok, "chat": n_chat, "chat_ok": n_chat_ok}


def batch(write=True):
    messages = D.MESSAGES
    t0 = time.perf_counter()
    records = [handle(m["id"], m["text"]) for m in messages]
    elapsed_ms = (time.perf_counter() - t0) * 1000
    metrics = evaluate(records, messages)
    metrics["elapsed_ms"] = elapsed_ms

    if write:
        json_path = os.path.join(HERE, "助手记录.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump({"metrics": metrics, "records": records}, f,
                      ensure_ascii=False, indent=2)
        md_path = os.path.join(HERE, "助手报告.md")
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(render_report(records, messages, metrics))
    return records, metrics


def render_report(records, messages, metrics):
    L = []
    L.append("# 社区团购小助手 · 运行报告\n")
    L.append("- 消息总数：%d 条（办事 %d / 反馈 %d / 反问澄清 %d / 闲聊 %d）" % (
        metrics["n"], metrics["task"], metrics["fb"],
        sum(1 for m in messages if m["gold_route"] == "clarify"),
        sum(1 for m in messages if m["gold_route"] == "chat")))
    L.append("- 路由正确：%d / %d = %.1f%%" % (
        metrics["route_ok"], metrics["n"], 100.0 * metrics["route_ok"] / metrics["n"]))
    L.append("- 办事端到端通过：%d / %d = %.1f%%（意图对 + 工具链对 + 正常收尾）" % (
        metrics["task_ok"], metrics["task"], 100.0 * metrics["task_ok"] / metrics["task"]))
    L.append("- 反馈情感正确：%d / %d = %.1f%%" % (
        metrics["fb_ok"], metrics["fb"], 100.0 * metrics["fb_ok"] / metrics["fb"]))
    L.append("- 闲聊 / 反问正确：%d / %d" % (metrics["chat_ok"], metrics["chat"]))
    L.append("- 整批 19 条耗时：%.1f ms（%.2f ms/条）\n" % (
        metrics["elapsed_ms"], metrics["elapsed_ms"] / metrics["n"]))
    L.append("## 一、分流总表\n")
    L.append("| 编号 | 去向 | 意图/判定 | 输入 | 输出摘要 |")
    L.append("|---|---|---|---|---|")
    for rec in records:
        tag = rec["intent"] or ""
        if rec["route"] == "feedback":
            tag = rec["detail"]["sentiment"]
        elif rec["route"] == "task":
            tag = "%s（%d 步）" % (rec["intent"], rec["detail"]["n_steps"])
        reply = rec["reply"].replace("|", "／")
        if len(reply) > 46:
            reply = reply[:46] + "…"
        L.append("| %s | %s | %s | %s | %s |" % (
            rec["id"], D.ROUTE_NAMES[rec["route"]], tag, rec["input"], reply))
    L.append("\n## 二、反馈专线的主题堆分布\n")
    fb = get_feedback()
    L.append("| 堆号 | 主题名 | 条数 | 好评 | 差评 | 本批留言 |")
    L.append("|---|---|---|---|---|---|")
    hit = {}
    for rec in records:
        if rec["route"] == "feedback" and rec["detail"]["cluster"]:
            hit.setdefault(rec["detail"]["cluster"], []).append(rec["id"])
    for k in range(1, 7):
        info = fb.cluster_info[k]
        L.append("| 堆%d | %s | %d | %d | %d | %s |" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            "、".join(hit.get(k, [])) or "—"))
    L.append("\n> 读法：堆是按「用词像不像」分的，不是按态度分的。")
    L.append("> 堆1 里 11 条有 2 条好评（017、025），堆2 里 9 条有 7 条好评 —— 想判态度请走情感模型，不要拿堆号当标签。\n")
    L.append("## 三、逐条完整回复\n")
    for rec in records:
        L.append("- **%s**（%s）%s" % (rec["id"], D.ROUTE_NAMES[rec["route"]], rec["input"]))
        L.append("  - 路由依据：%s" % rec["why"])
        L.append("  - 回复：%s" % rec["reply"])
    L.append("\n## 四、产出的文件\n")
    L.append("- `code/助手记录.json`：19 条完整记录（含路由依据、工具链、相似留言、主题堆）")
    L.append("- `code/助手报告.md`：本文件")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--ask":
        rec = handle("ADHOC", sys.argv[2])
        print("你：%s" % sys.argv[2])
        print("去向：%s（%s）" % (D.ROUTE_NAMES[rec["route"]], rec["why"]))
        print("助手：%s" % rec["reply"])
    else:
        recs, met = batch(write=True)
        print("=" * 72)
        print("社区团购小助手 · 批量验收（19 条混合消息）")
        print("=" * 72)
        for rec in recs:
            print("%s %-8s %s" % (rec["id"], rec["route"], rec["input"]))
            print("     → %s" % rec["reply"])
        print()
        print("路由正确      ：%d / %d" % (met["route_ok"], met["n"]))
        print("办事端到端通过：%d / %d" % (met["task_ok"], met["task"]))
        print("反馈情感正确  ：%d / %d" % (met["fb_ok"], met["fb"]))
        print("闲聊/反问正确 ：%d / %d" % (met["chat_ok"], met["chat"]))
        print("整批耗时      ：%.1f ms（%.2f ms/条）" % (
            met["elapsed_ms"], met["elapsed_ms"] / met["n"]))
        print()
        print("已写出：助手报告.md / 助手记录.json")
```
```

输出（批量验收）：

```text
```text
========================================================================
社区团购小助手 · 批量验收（19 条混合消息）
========================================================================
M01 task     我要买土豆送到乡下，一共要多少钱？还有货吗？
     → 查价格(土豆)=土豆 三斤 十元；查库存(土豆)=土豆 还剩 五份；算运费(乡下)=乡下 运费 十元
M02 task     苹果和鸡蛋哪个便宜？
     → 查价格(苹果)=苹果 六元 一斤；查价格(鸡蛋)=鸡蛋 八元 一斤
M03 task     番茄还有货吗？
     → 查库存(番茄)=番茄 还剩 十份
M04 task     帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？
     → 查价格(番茄)=番茄 五元 一斤；查库存(番茄)=番茄 还剩 十份；算运费(小区)=小区 免 运费
M05 task     订单 A1024 到哪了？送到公司运费多少？
     → 查订单(A1024)=订单 A1024 已 发货；算运费(公司)=公司 运费 五元
M06 task     鸡蛋送到乡下多少钱？有货吗？
     → 查价格(鸡蛋)=鸡蛋 八元 一斤；查库存(鸡蛋)=鸡蛋 还剩 五份；算运费(乡下)=乡下 运费 十元
M07 task     土豆和番茄谁便宜？
     → 查价格(土豆)=土豆 三斤 十元；查价格(番茄)=番茄 五元 一斤
M08 task     订单 A1025 到哪了？小区要运费吗？
     → 查订单(A1025)=订单 A1025 已 签收；算运费(小区)=小区 免 运费
M09 clarify  送到小区要运费吗？
     → 想帮您办，但还缺信息：有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址）。请补充商品名（番茄/土豆/苹果/鸡蛋）、地址（小区/公司/乡下）或订单号（A1024…）。
M10 feedback 包装结实，苹果一个没压坏，放心。
     → 已登记为【差评】（好评 -18.078 / 差评 -17.085）；关键词：放心 0.999 / 压坏 0.898 / 苹果 0.770；最像：025(1.000) 006(0.663) 037(0.634)；归入 堆1 包装破损·退款补发
M11 feedback 退款到账了吗？昨天申请的退款到现在没动静。
     → 已登记为【差评】（好评 -20.563 / 差评 -15.986）；关键词：退款 1.305 / 到账 1.172 / 没动静 0.999；最像：011(1.000) 040(0.614) 004(0.282)；归入 堆1 包装破损·退款补发
M12 feedback 蔬菜新鲜，分量足，实惠。
     → 已登记为【好评】（好评 -15.776 / 差评 -18.471）；关键词：分量 1.172 / 实惠 0.999 / 蔬菜 0.770；最像：016(1.000) 003(0.488) 039(0.333)；归入 堆6 新鲜蔬菜
M13 feedback 自提点太远了，能不能换一个近一点的自提点？
     → 已登记为【差评】（好评 -14.193 / 差评 -12.497）；关键词：自提点 2.202 / 太远 1.332；最像：005(1.000) 034(0.581) 001(0.400)；归入 堆5 自提点
M14 feedback 团长回复很快，服务很好，点赞！
     → 已登记为【好评】（好评 -22.342 / 差评 -28.915）；关键词：回复 0.666 / 很快 0.666 / 服务 0.598；最像：007(1.000) 021(0.560) 028(0.367)；归入 堆3 团长服务·缺货
M15 feedback 水果发霉了，质量太差，投诉。
     → 已登记为【差评】（好评 -24.160 / 差评 -24.040）；关键词：发霉 0.938 / 投诉 0.938 / 水果 0.718；最像：033(1.000) 010(0.344) 019(0.188)；归入 堆2 价格品质·水果蔬菜
M16 feedback 强烈建议增加无接触配送，小区门口就行。
     → 已登记为【好评】（好评 -23.467 / 差评 -24.445）；关键词：建议 0.938 / 无接触 0.938 / 小区 0.938；最像：012(1.000) 018(0.214) 009(0.145)；归入 堆4 配送时效
M17 feedback 今天的蔬菜很新鲜，谢谢团长，下次还买。
     → 已登记为【好评】（好评 -10.974 / 差评 -12.497）；关键词：蔬菜 1.026 / 新鲜 1.026 / 团长 0.914；最像：003(1.000) 016(0.488) 039(0.488)；归入 堆6 新鲜蔬菜
M18 chat     你好，在吗？
     → 您好！我可以帮您：① 查价格/库存/运费/订单（例：土豆送到乡下多少钱？还有货吗？）② 登记留言反馈（直接说您想说的话）。
M19 chat     谢谢啦
     → 您好！我可以帮您：① 查价格/库存/运费/订单（例：土豆送到乡下多少钱？还有货吗？）② 登记留言反馈（直接说您想说的话）。

路由正确      ：19 / 19
办事端到端通过：8 / 8
反馈情感正确  ：7 / 8
闲聊/反问正确 ：3 / 3
整批耗时      ：19.7 ms（1.04 ms/条）

已写出：助手报告.md / 助手记录.json
```
```

### 11.1 `handle()` 的骨架：路由 → 四条分支 → 一条记录

```python
r = R.route(text)
rec = {"id": mid, "input": text, "route": r["route"], "intent": r["intent"],
       "why": r["why"], "reply": "", "detail": {}}

if not text.strip():            # 空消息第一道防线
    rec["reply"] = EMPTY_REPLY; return rec
if r["route"] == "task":        # 办事：调第 31 课 Agent
    ...
elif r["route"] == "feedback":  # 反馈：五道工序
    ...
elif r["route"] == "clarify":   # 反问：把「缺什么」说给用户
    rec["reply"] = CLARIFY_REPLY % r["why"]
else:                           # 闲聊兜底：告诉用户能干什么
    rec["reply"] = CHAT_REPLY
```

四条分支的 `detail` 各不相同（办事放工具链，反馈放情感/关键词/相似/堆，反问和闲聊为空）—— 这是**故意的**：`detail` 就是各条专线的「原始检验报告」，报告阶段按 `route` 去取，别指望它是同一个形状。

### 11.2 四个验收指标，分母各是什么要分清

| 指标 | 分子 | 分母 | 实测 | 说明 |
|---|---|---|---|---|
| 路由正确 | 路由对的消息数 | 19 | 19/19 = 100% | 四条路都算 |
| 办事端到端 | 意图 + 工具链 + finish 全对 | 8 | 8/8 = 100% | 只算办事消息 |
| 反馈情感 | 情感判对 | 8 | 7/8 = 87.5% | M10（025）判错，已知错例 |
| 闲聊 / 反问 | 去向对 | 3 | 3/3 = 100% | 1 反问 + 2 闲聊 |

**端到端合计** = (8 + 7 + 3) / 19 = 18/19 = 94.74%。注意：**不要拿「路由 100%」当整体成绩**，也不要拿「反馈 87.5%」当整体成绩 —— 指标要分开报，分母写清楚。第 30 课报「JSON 合法率 100%」被批评过，就是同一个道理。

### 11.3 两个落盘文件，各给谁看

| 文件 | 给谁 | 里面有什么 | 大小（实测） |
|---|---|---|---|
| `code/助手记录.json` | 程序 / 下游系统 | `metrics` + 19 条完整 `records`（含 `detail`） | 22,181 字节 |
| `code/助手报告.md` | 人（老板 / 同事 / 自己复盘） | 四个指标 + 分流总表 + 6 堆分布 + 逐条完整回复 | 10,860 字节 |

写 JSON 两个硬要求：`ensure_ascii=False`（否则中文变 `\u756a\u8304`，人看不懂）+ `indent=2`（缩进，人能读）。第 7 步坑 7 实测：一条记录不写 `ensure_ascii=False` 会从 306 字符胖到 546 字符（1.78 倍）。

### 11.4 单条问答模式：`--ask`

```text
python day32_assistant.py --ask "番茄还有货吗？"
你：番茄还有货吗？
去向：办事线（规则 5：商品 番茄 + 库存词，没问价）
助手：查库存(番茄)=番茄 还剩 十份
```

`sys.argv` 是命令行参数的列表：`sys.argv[0]` 是脚本名，`sys.argv[1]` 是 `--ask`，`sys.argv[2]` 是那句话。这就是「批量跑」和「现场问」共用同一套 `handle()` 的好处 —— **一个大脑，两个入口**。

> 记住：**报告要有结论、指标要有分母、文件要分「给人看」和「给程序看」。** 这是第 16 课就立的规矩，收官项目再落一遍。

---

## 十二、第 6 步：数学补课，把关键数字亲手算一遍（`day32_handcalc.py`，8 分钟）

这一步解决什么问题：**报告上的每个数字，你得能用手算复现** —— 不然换个数据集你就不知道它靠不靠谱。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_handcalc.py —— 第 32 课·数学补课：把收官项目的关键数字亲手算一遍

六段手算（每段都能用计算器复核）：
    ① 验收率：19 条里对了几条，占比多少（Fraction 精确分数）
    ② 链式成功率：三个 0.95 串起来为什么只剩 0.857（「而且」= 乘）
    ③ 朴素贝叶斯手算 025：先验 + 四个词的 log 概率 → -18.078 / -17.085
    ④ TF-IDF 手算「放心」：tf 1/4 × idf(ln20+1) = 0.9989
    ⑤ 余弦手算 025 vs 006：点积 ÷ (长度 × 长度) = 0.6628
    ⑥ 聚类平均相似度：堆1 的 11 个成员取平均 = 0.2702
运行：python day32_handcalc.py
"""
import math
from fractions import Fraction

import day32_feedback as FB
import day32_assistant as AS
import day32_data as D


def frac_str(f):
    return "%d/%d = %.6f" % (f.numerator, f.denominator, float(f))


def main():
    A = FB.FeedbackAnalyzer()

    print("=" * 70)
    print("① 验收率：把「对了几条」写成分数")
    print("=" * 70)
    recs, met = AS.batch(write=False)
    print("路由正确  = %d/%d = %.4f（约分后 %s）" % (
        met["route_ok"], met["n"], met["route_ok"] / met["n"],
        frac_str(Fraction(met["route_ok"], met["n"]))))
    print("办事通过  = %d/%d = %.4f" % (
        met["task_ok"], met["task"], met["task_ok"] / met["task"]))
    print("反馈情感  = %d/%d = %s = %.2f%%（错的那条是 M10 = 语料 025）" % (
        met["fb_ok"], met["fb"], frac_str(Fraction(met["fb_ok"], met["fb"])),
        100.0 * met["fb_ok"] / met["fb"]))
    total_ok = met["task_ok"] + met["fb_ok"] + met["chat_ok"]
    print("端到端合计 = %d/%d = %s = %.2f%%" % (
        total_ok, met["n"], frac_str(Fraction(total_ok, met["n"])),
        100.0 * total_ok / met["n"]))
    print()

    print("=" * 70)
    print("② 链式成功率：每一步 0.95，串三步还剩多少")
    print("=" * 70)
    p = Fraction(95, 100)
    for k in range(1, 5):
        print("  %d 步全对 = 0.95^%d = %s = %.6f" % (k, k, p ** k, float(p ** k)))
    print("  三步 0.857375 比单步 0.95 少了 %.4f（掉 9.75%%）" % (0.95 - float(p ** 3)))
    print("  反过来：每步 0.9 串 3 步 = %.4f；串 10 步 = %.4f（第 31 课算过）" % (
        0.9 ** 3, 0.9 ** 10))
    print("  结论：能合并的工序别硬拆；能用规则 100% 稳拿的，别换成 90% 的模型。")
    print()

    print("=" * 70)
    print("③ 朴素贝叶斯手算 025：包装 / 苹果 / 压坏 / 放心")
    print("=" * 70)
    m = A.nb
    text = "包装结实，苹果一个没压坏，放心。"
    tokens = A.analyze(text)["tokens"]
    print("分词：%s" % " ".join(tokens))
    print("训练集：好评 %d 条 / 差评 %d 条，共 %d 条" % (
        m["doc_count"]["好评"], m["doc_count"]["差评"], m["n_docs"]))
    print("先验：P(好评)=%d/%d=%.6f → log=%.6f" % (
        m["doc_count"]["好评"], m["n_docs"], m["prior"]["好评"], m["log_prior"]["好评"]))
    print("      P(差评)=%d/%d=%.6f → log=%.6f" % (
        m["doc_count"]["差评"], m["n_docs"], m["prior"]["差评"], m["log_prior"]["差评"]))
    print("两类总词数：好评 %d / 差评 %d；平滑分母 = 总词数 + 词典 %d" % (
        m["total_words"]["好评"], m["total_words"]["差评"], m["vocab_size"]))
    for lb in ("好评", "差评"):
        acc = m["log_prior"][lb]
        parts = ["%.3f(先验)" % acc]
        for t in tokens:
            c = m["word_count"][lb][t]
            denom = m["total_words"][lb] + m["vocab_size"]
            p_word = Fraction(c + 1, denom)
            lv = math.log(float(p_word))
            acc += lv
            parts.append("%.3f(%s:%d/%d)" % (lv, t, c + 1, denom))
        print("  %s = %s" % (lb, " + ".join(parts)))
        print("        = %.3f" % acc)
    r = A.analyze(text)
    print("  程序值：好评 %.3f / 差评 %.3f → 判【%s】（差评只领先 %.3f）" % (
        r["good_score"], r["bad_score"], r["sentiment"],
        r["bad_score"] - r["good_score"]))
    print()

    print("=" * 70)
    print("④ TF-IDF 手算「放心」：为什么它排 025 关键词第 1")
    print("=" * 70)
    df_fx = sum(1 for toks in A.docs if "放心" in toks)
    idf_fx = math.log(len(A.docs) / df_fx) + 1
    tf_fx = Fraction(1, len(tokens))
    print("tf = 出现 1 次 / 这条共 %d 个词 = %s = %.4f" % (
        len(tokens), tf_fx, float(tf_fx)))
    print("df = 40 条里有 %d 条含「放心」（025、017）" % df_fx)
    print("idf = ln(40/%d) + 1 = ln(%.1f) + 1 = %.4f + 1 = %.4f" % (
        df_fx, 40 / df_fx, math.log(40 / df_fx), idf_fx))
    print("TF-IDF = %.4f × %.4f = %.4f" % (float(tf_fx), idf_fx, float(tf_fx) * idf_fx))
    print("程序值：%.4f" % r["keywords"][0][1])
    print()

    print("=" * 70)
    print("⑤ 余弦手算 025 vs 006：为什么最像 006")
    print("=" * 70)
    i25 = A.nums.index("025")
    i06 = A.nums.index("006")
    v1, v2 = A.vectors[i25], A.vectors[i06]
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    print("025 非零格：%s" % ", ".join("%s=%.4f" % (w, v) for w, v in zip(A.vocab, v1) if v > 0))
    print("006 非零格：%s" % ", ".join("%s=%.4f" % (w, v) for w, v in zip(A.vocab, v2) if v > 0))
    print("共同非零：%s" % ", ".join(
        "%s(%.4f×%.4f)" % (w, a, b) for w, a, b in zip(A.vocab, v1, v2) if a > 0 and b > 0))
    print("点积 = %.6f" % dot)
    print("|025| = %.6f    |006| = %.6f" % (n1, n2))
    print("余弦 = %.6f ÷ (%.6f × %.6f) = %.6f" % (dot, n1, n2, dot / (n1 * n2)))
    print("程序值：%.4f（距离 = 1 - 余弦 = %.4f）" % (
        r["similar"][1]["sim"], 1 - r["similar"][1]["sim"]))
    print()

    print("=" * 70)
    print("⑥ 聚类平均相似度：025 为什么归 堆1")
    print("=" * 70)
    print("第 20 课的规矩：和哪一堆的「平均相似度」最高就归哪堆")
    print("%-4s %-14s %4s %10s %10s" % ("堆", "主题", "条数", "平均相似", "最高成员"))
    sims = [A.cosine(v1, v) for v in A.vectors]
    for k, members in enumerate(A.clusters, 1):
        avg = sum(sims[i] for i in members) / len(members)
        best_i = max(members, key=lambda i: sims[i])
        print("%-4d %-14s %4d %10.6f %6s(%.4f)" % (
            k, D.CLUSTER_NAMES[k], len(members), avg, A.nums[best_i], sims[best_i]))
    print("手算堆1：%d 个成员的相似度相加 ÷ %d = %.6f" % (
        len(A.clusters[0]), len(A.clusters[0]),
        sum(sims[i] for i in A.clusters[0]) / len(A.clusters[0])))
    print()

    print("=" * 70)
    print("⑦ 成本账：省了多少人工")
    print("=" * 70)
    import time
    t0 = time.perf_counter()
    for m in D.MESSAGES:
        AS.handle(m["id"], m["text"])
    ms = (time.perf_counter() - t0) * 1000
    per = ms / len(D.MESSAGES)
    print("19 条批量耗时 %.1f ms → 平均 %.2f ms/条（每次跑会略有不同，只看数量级）" % (ms, per))
    print("人工看一条留言按 3 分钟 = 180 秒 = 180000 ms 估")
    print("机器比人快约 %.0f 倍（180000 ÷ %.2f；耗时每次不同，只看数量级）" % (180000 / per, per))
    print("1000 条留言：人工 1000×3 分钟 = 3000 分钟 = 50 小时；机器 %.2f 秒" % (1000 * per / 1000))


if __name__ == "__main__":
    main()
```
```

输出：

```text
```text
======================================================================
① 验收率：把「对了几条」写成分数
======================================================================
路由正确  = 19/19 = 1.0000（约分后 1/1 = 1.000000）
办事通过  = 8/8 = 1.0000
反馈情感  = 7/8 = 7/8 = 0.875000 = 87.50%（错的那条是 M10 = 语料 025）
端到端合计 = 18/19 = 18/19 = 0.947368 = 94.74%

======================================================================
② 链式成功率：每一步 0.95，串三步还剩多少
======================================================================
  1 步全对 = 0.95^1 = 19/20 = 0.950000
  2 步全对 = 0.95^2 = 361/400 = 0.902500
  3 步全对 = 0.95^3 = 6859/8000 = 0.857375
  4 步全对 = 0.95^4 = 130321/160000 = 0.814506
  三步 0.857375 比单步 0.95 少了 0.0926（掉 9.75%）
  反过来：每步 0.9 串 3 步 = 0.7290；串 10 步 = 0.3487（第 31 课算过）
  结论：能合并的工序别硬拆；能用规则 100% 稳拿的，别换成 90% 的模型。

======================================================================
③ 朴素贝叶斯手算 025：包装 / 苹果 / 压坏 / 放心
======================================================================
分词：包装 苹果 压坏 放心
训练集：好评 16 条 / 差评 14 条，共 30 条
先验：P(好评)=16/30=0.533333 → log=-0.628609
      P(差评)=14/30=0.466667 → log=-0.762140
两类总词数：好评 70 / 差评 55；平滑分母 = 总词数 + 词典 76
  好评 = -0.629(先验) + -3.885(包装:3/146) + -4.290(苹果:2/146) + -4.984(压坏:1/146) + -4.290(放心:2/146)
        = -18.078
  差评 = -0.762(先验) + -3.777(包装:3/131) + -3.489(苹果:4/131) + -4.182(压坏:2/131) + -4.875(放心:1/131)
        = -17.085
  程序值：好评 -18.078 / 差评 -17.085 → 判【差评】（差评只领先 0.993）

======================================================================
④ TF-IDF 手算「放心」：为什么它排 025 关键词第 1
======================================================================
tf = 出现 1 次 / 这条共 4 个词 = 1/4 = 0.2500
df = 40 条里有 2 条含「放心」（025、017）
idf = ln(40/2) + 1 = ln(20.0) + 1 = 2.9957 + 1 = 3.9957
TF-IDF = 0.2500 × 3.9957 = 0.9989
程序值：0.9989

======================================================================
⑤ 余弦手算 025 vs 006：为什么最像 006
======================================================================
025 非零格：包装=0.7243, 压坏=0.8976, 放心=0.9989, 苹果=0.7699
006 非零格：包装=0.4829, 压坏=0.5984, 破了=0.5984, 苹果=1.0265, 退款=0.4349
共同非零：包装(0.7243×0.4829), 压坏(0.8976×0.5984), 苹果(0.7699×1.0265)
点积 = 1.677052
|025| = 1.709023    |006| = 1.480562
余弦 = 1.677052 ÷ (1.709023 × 1.480562) = 0.662784
程序值：0.6628（距离 = 1 - 余弦 = 0.3372）

======================================================================
⑥ 聚类平均相似度：025 为什么归 堆1
======================================================================
第 20 课的规矩：和哪一堆的「平均相似度」最高就归哪堆
堆    主题               条数       平均相似       最高成员
1    包装破损·退款补发        11   0.270202    025(1.0000)
2    价格品质·水果蔬菜         9   0.020723    013(0.1865)
3    团长服务·缺货           6   0.000000    007(0.0000)
4    配送时效              6   0.026071    014(0.1564)
5    自提点               4   0.049094    001(0.1964)
6    新鲜蔬菜              4   0.000000    023(0.0000)
手算堆1：11 个成员的相似度相加 ÷ 11 = 0.270202

======================================================================
⑦ 成本账：省了多少人工
======================================================================
19 条批量耗时 4.6 ms → 平均 0.24 ms/条（每次跑会略有不同，只看数量级）
人工看一条留言按 3 分钟 = 180 秒 = 180000 ms 估
机器比人快约 749359 倍（180000 ÷ 0.24；耗时每次不同，只看数量级）
1000 条留言：人工 1000×3 分钟 = 3000 分钟 = 50 小时；机器 0.24 秒
```
```

### 12.1 数学小抄（六条，全部摊开）

**① 验收率 = 对的条数 ÷ 总条数。**
- 反馈情感 7/8 = 0.875 = 87.5%；端到端 (8+7+3)/19 = 18/19 = 0.947368 = 94.74%。
- 用 `Fraction(18, 19)` 存精确分数，最后才转小数；**别拿 0.947 + 0.05 这种浮点数去凑 1**。

**② 链式成功率 = 每一步的成功率相乘（「而且」= 乘）。**
- 一步 0.95 → 两步 0.95×0.95 = 0.9025 → 三步 ×0.95 = 0.857375 → 四步 0.814506。
- 三步比一步少 0.95 − 0.857375 = 0.092625，相对掉了 9.75%。
- 分数写法：`(19/20)^3 = 6859/8000 = 0.857375`。
- 反过来记：**0.9 串 3 步 = 0.729，串 10 步 = 0.3487**（第 31 课算过）。所以流水线越长，越要保证每一步都接近 1，或者干脆合并步骤。

**③ 朴素贝叶斯（第 18 课公式，用 025 复算）。**

```
总分(类) = log P(类) + Σ log P(词 | 类)
P(词 | 类) = (该类里这个词的次数 + 1) / (该类总词数 + 词典大小)
```

| 项 | 好评 | 差评 |
|---|---|---|
| 先验 P(类) | 16/30 = 0.533333 → log = **-0.628609** | 14/30 = 0.466667 → log = **-0.762140** |
| 分母（总词数 + 76） | 70 + 76 = **146** | 55 + 76 = **131** |
| 包装 | (3+1)/146 = 4/146 → -3.885 | (3+1)/131 = 4/131 → -3.777 |
| 苹果 | (2+1)/146 = 3/146 → -4.290 | (4+1)/131 = 5/131 → -3.489 |
| 压坏 | (1+1)/146 = 2/146 → -4.984 | (2+1)/131 = 3/131 → -4.182 |
| 放心 | (2+1)/146 = 3/146 → -4.290 | (1+1)/131 = 2/131 → -4.875 |
| **合计** | **-18.078** | **-17.085** |

差评比好评「扣分少」0.993 分 → 判差评。注意：log 概率全是负数，**「总分高」其实是「扣分少」**。

**④ TF-IDF（第 17 课公式，用「放心」复算）。**

```
tf = 该词在这条出现的次数 ÷ 这条的词总数
idf = ln(总条数 ÷ 含该词的条数) + 1
TF-IDF = tf × idf
```

- tf = 1 ÷ 4 = 0.25；df = 2（025、017 两条含「放心」）；idf = ln(40/2) + 1 = ln20 + 1 = 2.9957 + 1 = 3.9957；
- TF-IDF = 0.25 × 3.9957 = **0.9989**，与程序一致。
- 直觉：**「放心」只在这 2 条里出现，一说它就很有辨识度；「苹果」出现得多，idf 小，分数就低。**

**⑤ 余弦相似度（第 17 课公式，025 vs 006 手算）。**

```
余弦 = 点积(A, B) ÷ (|A| × |B|)      点积 = 对应格相乘再相加；|A| = 各格平方和开根号
```

- 025 非零格：包装 0.7243、压坏 0.8976、放心 0.9989、苹果 0.7699
- 006 非零格：包装 0.4829、压坏 0.5984、破了 0.5984、苹果 1.0265、退款 0.4349
- 共同非零 3 格：0.7243×0.4829 + 0.8976×0.5984 + 0.7699×1.0265 = 0.3497 + 0.5371 + 0.7902 = **1.677052**
- |025| = √(0.7243²+0.8976²+0.9989²+0.7699²) = **1.709023**；|006| = **1.480562**
- 余弦 = 1.677052 ÷ (1.709023 × 1.480562) = **0.662784**（程序 0.6628）

**⑥ 聚类平均相似度（第 20 课平均连接，用 025 归堆复算）。**

- 025 与 40 条逐条算余弦 → 按 6 堆取平均：堆1 **0.270202**、堆2 0.020723、堆3 0.000000、堆4 0.026071、堆5 0.049094、堆6 0.000000。
- 0.2702 远大于第二名 0.0491 → 归堆1，没有悬念。
- **堆3、堆6 平均是 0.0000**：说明 025 的词和那两堆没有任何重合 —— 0 不代表「有点像」，代表「完全没共同词」。

**⑦ 成本账。**
- 预热后 19 条 5.0 ms → 0.26 ms/条；含首次初始化 20.3 ms（1.07 ms/条）。耗时每次会变，**只看数量级**。
- 人工看一条按 3 分钟 = 180,000 ms 估 → 机器快几十万倍；1000 条留言人工 50 小时，机器 0.26 秒。
- 别把「快几十万倍」当承诺：真实业务还要算人工复核、维护规则词表的时间。

---

## 十三、第 7 步：六组对照实验，看清每个设计的取舍（`day32_compare.py`，7 分钟）

这一步解决什么问题：**每个设计（路由顺序、要不要路由、训练集多大、检索当分类器、阈值、堆号）都不是拍脑袋的，要用数字说话。**

```python
```python
# -*- coding: utf-8 -*-
"""
day32_compare.py —— 第 32 课·六组对照实验（每组只改一个东西，看数字怎么变）

    实验 1  路由顺序：先问「订单」 vs 把「运费」抢到前面 → 看哪两条办事被误伤
    实验 2  路由关掉、全走反馈：11 条非反馈消息被硬塞进情感模型会怎样
    实验 3  训练集 30 条 vs 40 条：留出 90% vs 自测 100%（泄漏长什么样）
    实验 4  1-NN 检索当分类器（留一法）vs 朴素贝叶斯 90%
    实验 5  相似度阈值拒答：5 条新留言（含 1 条毫不相干的）在各阈值下拒几条
    实验 6  拿「堆号」当情感标签：72.5% vs 90%（聚类不认态度）
运行：python day32_compare.py
"""
import day32_assistant as AS
import day32_data as D
import day32_feedback as FB
import day32_router as R
import day18_data as D18
import day18_predict as P18
import day18_train as T18
from day32_feedback import FeedbackAnalyzer


def exp1_route_order():
    print("=" * 72)
    print("实验 1  路由顺序：把「运费」规则挪到「订单」前面会怎样")
    print("=" * 72)

    def wrong_route(text):
        """故意写错的顺序：先看「运费/送到」，再看订单"""
        if ("运费" in text or "送到" in text) and not any(p in text for p in R.PRODUCTS):
            return "clarify", None
        r = R.route(text)
        return r["route"], r["intent"]

    good = 0
    for m in D.MESSAGES:
        rt, it = wrong_route(m["text"])
        ok = rt == m["gold_route"] and (m["gold_intent"] is None or it == m["gold_intent"])
        good += ok
        if not ok:
            print("  × %s 应为 %s/%s，错序后变成 %s/%s  ← %s" % (
                m["id"], m["gold_route"], m["gold_intent"], rt, it, m["text"]))
    print("  正确顺序：19 / 19；错序后：%d / 19（掉了 %d 条）" % (good, 19 - good))
    print("  教训：规则路由是「单行道」，最具体的规则必须放最前面。\n")
    return good


def exp2_no_router():
    print("=" * 72)
    print("实验 2  路由关掉、19 条全塞给反馈专线（情感模型 + 检索）")
    print("=" * 72)
    A = FeedbackAnalyzer()
    non_fb = [m for m in D.MESSAGES if m["gold_route"] != "feedback"]
    empty_kw = 0
    for m in non_fb:
        r = A.analyze(m["text"])
        kw = len(r["keywords"])
        empty_kw += (kw == 0)
        top1 = r["similar"][0]
        print("  %s [应为 %-8s] 情感=%-2s 关键词=%d 个 最像=%s(%.3f) 堆=%s" % (
            m["id"], m["gold_route"], r["sentiment"], kw,
            top1["num"], top1["sim"], r["cluster"] or "-"))
    print()
    print("  11 条非反馈消息里：关键词为空的 %d 条；其余 %d 条都被硬判了好评/差评。" % (
        empty_kw, len(non_fb) - empty_kw))
    print("  教训：模型不会说「这不该我管」。没有路由，它会把办事请求也硬判成好评/差评。\n")
    return len(non_fb) - empty_kw


def exp3_leak():
    print("=" * 72)
    print("实验 3  训练集 30 条（留出） vs 训练集 40 条（自测 = 泄漏）")
    print("=" * 72)
    rows = D18.load_corpus()
    tr, te = D18.split_data(rows)
    m30 = T18.train(tr)
    _, _, ok30 = P18.evaluate(m30, te)
    m40 = T18.train(rows)
    _, _, ok40 = P18.evaluate(m40, rows)
    print("  训练 30 条 → 留出 10 条：%d / 10 = %.1f%%（第 18 课的数字）" % (ok30, ok30 * 10))
    print("  训练 40 条 → 同一批 40 条：%d / 40 = %.1f%%  ← 自己考自己，必然虚高" % (
        ok40, ok40 / 40 * 100))
    print("  教训：训练集接近 100%%（这次 97.5%%，只错 025 那条）不是好消息，是警报；")
    print("        报成绩必须报「没见过的数据」。\n")
    return ok30, ok40


def exp4_1nn():
    print("=" * 72)
    print("实验 4  拿「最像的那条留言的标签」当预测（1-NN，留一法）")
    print("=" * 72)
    A = FeedbackAnalyzer()
    rows = D18.load_corpus()
    _, te = D18.split_data(rows)
    num_idx = {n: i for i, n in enumerate(A.nums)}
    ok = 0
    for num, text, label in te:
        r = A.analyze(text)
        # 留一法：跳过自己那条，取剩下的最像
        cand = [s for s in r["similar"] if s["num"] != num]
        # similar 只取了 Top3，若自己不在 Top3 之外被挤掉也没关系
        if len(cand) < 1:
            cand = sorted(
                [{"num": n, "sim": A.cosine(r["vector"], A.vectors[num_idx[n]])}
                 for n in A.nums if n != num], key=lambda x: -x["sim"])[:1]
        pred = cand[0]["label"]
        hit = pred == label
        ok += hit
        print("  %s 真实=%-2s 最近邻=%s(%.3f, %s) → %s %s" % (
            num, label, cand[0]["num"], cand[0]["sim"], pred,
            "✓" if hit else "×", text[:20]))
    print()
    print("  1-NN 留一：%d / 10 = %.1f%%；朴素贝叶斯留出：9 / 10 = 90.0%%" % (ok, ok * 10))
    print("  教训：检索能找「像的」，但判态度要靠学出来的词权重；两件事别混。\n")
    return ok


def exp5_threshold():
    print("=" * 72)
    print("实验 5  低置信拒答：新留言的最高相似度低于阈值就不硬归堆")
    print("=" * 72)
    A = FeedbackAnalyzer()
    news = [
        ("N1", "苹果有点小，但是很甜，价格便宜。"),
        ("N2", "鸡蛋破了两个，包装太薄了。"),
        ("N3", "团长辛苦了，回复很及时。"),
        ("N4", "今天天气不错，出门散步。"),
        ("N5", "车厘子很新鲜，满意。"),
    ]
    res = []
    for nid, text in news:
        r = A.analyze(text)
        top1 = r["similar"][0]
        res.append(top1["sim"])
        print("  %s 最高相似=%.4f 最像=%s 堆=%s 关键词=%s | %s" % (
            nid, top1["sim"], top1["num"], r["cluster"] or "-",
            " ".join(w for w, _ in r["keywords"]) or "（无）", text))
    for th in (0.20, 0.30, 0.50):
        reject = [news[i][0] for i, s in enumerate(res) if s < th]
        print("  阈值 %.2f → 拒答 %d / 5：%s" % (
            th, len(reject), "、".join(reject) if reject else "无"))
    print("  教训：阈值是「业务旋钮」——调高少犯错但多拒答，调低多回答但容易硬凑。\n")
    return res


def exp6_cluster_label():
    print("=" * 72)
    print("实验 6  拿「堆号多数票」当情感标签，准确率多少")
    print("=" * 72)
    A = FeedbackAnalyzer()
    ok = 0
    for k in range(1, 7):
        info = A.cluster_info[k]
        guess = "好评" if info["好评"] >= info["差评"] else "差评"
        ok += max(info["好评"], info["差评"])
        print("  堆%d %-12s %2d 条（好评 %2d / 差评 %2d）→ 多数票猜「%s」，对 %d 条" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            guess, max(info["好评"], info["差评"])))
    print()
    print("  堆号多数票：%d / 40 = %.1f%%；朴素贝叶斯留出：9 / 10 = 90.0%%" % (
        ok, ok / 40 * 100))
    print("  教训：聚类按「用词」分堆，不按「态度」分堆；堆号只能当主题，不能当标签。\n")
    return ok


if __name__ == "__main__":
    exp1_route_order()
    exp2_no_router()
    exp3_leak()
    exp4_1nn()
    exp5_threshold()
    exp6_cluster_label()
```
```

输出：

```text
```text
========================================================================
实验 1  路由顺序：把「运费」规则挪到「订单」前面会怎样
========================================================================
  × M05 应为 task/order_and_freight，错序后变成 clarify/None  ← 订单 A1024 到哪了？送到公司运费多少？
  × M08 应为 task/order_and_freight，错序后变成 clarify/None  ← 订单 A1025 到哪了？小区要运费吗？
  正确顺序：19 / 19；错序后：17 / 19（掉了 2 条）
  教训：规则路由是「单行道」，最具体的规则必须放最前面。

========================================================================
实验 2  路由关掉、19 条全塞给反馈专线（情感模型 + 检索）
========================================================================
  M01 [应为 task    ] 情感=好评 关键词=0 个 最像=001(0.000) 堆=-
  M02 [应为 task    ] 情感=好评 关键词=3 个 最像=013(0.475) 堆=1
  M03 [应为 task    ] 情感=好评 关键词=0 个 最像=001(0.000) 堆=-
  M04 [应为 task    ] 情感=好评 关键词=2 个 最像=012(0.412) 堆=2
  M05 [应为 task    ] 情感=差评 关键词=1 个 最像=038(0.597) 堆=1
  M06 [应为 task    ] 情感=差评 关键词=1 个 最像=017(0.525) 堆=1
  M07 [应为 task    ] 情感=好评 关键词=1 个 最像=024(0.505) 堆=2
  M08 [应为 task    ] 情感=差评 关键词=2 个 最像=038(0.387) 堆=1
  M09 [应为 clarify ] 情感=好评 关键词=1 个 最像=012(0.493) 堆=4
  M18 [应为 chat    ] 情感=好评 关键词=0 个 最像=001(0.000) 堆=-
  M19 [应为 chat    ] 情感=好评 关键词=0 个 最像=001(0.000) 堆=-

  11 条非反馈消息里：关键词为空的 4 条；其余 7 条都被硬判了好评/差评。
  教训：模型不会说「这不该我管」。没有路由，它会把办事请求也硬判成好评/差评。

========================================================================
实验 3  训练集 30 条（留出） vs 训练集 40 条（自测 = 泄漏）
========================================================================
  训练 30 条 → 留出 10 条：9 / 10 = 90.0%（第 18 课的数字）
  训练 40 条 → 同一批 40 条：39 / 40 = 97.5%  ← 自己考自己，必然虚高
  教训：训练集接近 100%%（这次 97.5%%，只错 025 那条）不是好消息，是警报；
        报成绩必须报「没见过的数据」。

========================================================================
实验 4  拿「最像的那条留言的标签」当预测（1-NN，留一法）
========================================================================
  004 真实=差评 最近邻=026(0.571, 好评) → × 缺货为什么不提前说？我等了两天！要退款。
  005 真实=差评 最近邻=034(0.581, 差评) → ✓ 自提点太远了，能不能换一个近一点的自提点
  010 真实=好评 最近邻=033(0.344, 差评) → × 水果质量一般，价格便宜，还可以吧。
  011 真实=差评 最近邻=040(0.614, 差评) → ✓ 退款到账了吗？昨天申请的退款到现在没动静
  012 真实=好评 最近邻=018(0.214, 好评) → ✓ 强烈建议增加无接触配送，小区门口就行。
  025 真实=好评 最近邻=006(0.663, 差评) → × 包装结实，苹果一个没压坏，放心。
  026 真实=好评 最近邻=004(0.571, 差评) → × 团长人很好，缺货提前说了，还补发了，满意
  031 真实=差评 最近邻=009(1.000, 差评) → ✓ 配送太慢，等到八点，菜都凉了。
  033 真实=差评 最近邻=010(0.344, 好评) → × 水果发霉了，质量太差，投诉。
  037 真实=差评 最近邻=006(0.950, 差评) → ✓ 苹果压坏了五个，包装破了，退款。

  1-NN 留一：5 / 10 = 50.0%；朴素贝叶斯留出：9 / 10 = 90.0%
  教训：检索能找「像的」，但判态度要靠学出来的词权重；两件事别混。

========================================================================
实验 5  低置信拒答：新留言的最高相似度低于阈值就不硬归堆
========================================================================
  N1 最高相似=0.5577 最像=013 堆=2 关键词=很甜 便宜 苹果 | 苹果有点小，但是很甜，价格便宜。
  N2 最高相似=0.7363 最像=030 堆=1 关键词=鸡蛋 破了 包装 | 鸡蛋破了两个，包装太薄了。
  N3 最高相似=0.7115 最像=021 堆=3 关键词=及时 回复 团长 | 团长辛苦了，回复很及时。
  N4 最高相似=0.4852 最像=027 堆=2 关键词=不错 | 今天天气不错，出门散步。
  N5 最高相似=0.4465 最像=022 堆=6 关键词=满意 新鲜 | 车厘子很新鲜，满意。
  阈值 0.20 → 拒答 0 / 5：无
  阈值 0.30 → 拒答 0 / 5：无
  阈值 0.50 → 拒答 2 / 5：N4、N5
  教训：阈值是「业务旋钮」——调高少犯错但多拒答，调低多回答但容易硬凑。

========================================================================
实验 6  拿「堆号多数票」当情感标签，准确率多少
========================================================================
  堆1 包装破损·退款补发    11 条（好评  2 / 差评  9）→ 多数票猜「差评」，对 9 条
  堆2 价格品质·水果蔬菜     9 条（好评  7 / 差评  2）→ 多数票猜「好评」，对 7 条
  堆3 团长服务·缺货       6 条（好评  3 / 差评  3）→ 多数票猜「好评」，对 3 条
  堆4 配送时效          6 条（好评  4 / 差评  2）→ 多数票猜「好评」，对 4 条
  堆5 自提点           4 条（好评  1 / 差评  3）→ 多数票猜「差评」，对 3 条
  堆6 新鲜蔬菜          4 条（好评  3 / 差评  1）→ 多数票猜「好评」，对 3 条

  堆号多数票：29 / 40 = 72.5%；朴素贝叶斯留出：9 / 10 = 90.0%
  教训：聚类按「用词」分堆，不按「态度」分堆；堆号只能当主题，不能当标签。
```
```

六组实验，一组一句结论：

| 实验 | 改了什么 | 结果 | 说明什么 |
|---|---|---|---|
| 1 路由顺序 | 把「运费」规则挪到「订单」前面 | 路由 19/19 → **17/19**（M05、M08 变反问） | 规则路由是单行道，最具体的排最前 |
| 2 关掉路由 | 19 条全塞给反馈专线 | 11 条非反馈里 4 条关键词为空、**7 条被硬判好评/差评** | 模型不会说「这不归我管」；没有路由它会乱判 |
| 3 泄漏对照 | 训练 30 条 vs 训练 40 条 | 留出 **9/10 = 90%** vs 自测 **39/40 = 97.5%** | 自己考自己必然虚高；报成绩只报没见过的数据 |
| 4 1-NN 检索当分类器 | 用「最像那条的标签」预测（留一法） | **5/10 = 50%** vs NB 90% | 找相似 ≠ 判态度；两件事别混 |
| 5 相似度阈值 | 5 条新留言看 Top1 相似度 | 0.5577 / 0.7363 / 0.7115 / 0.4852 / 0.4465；阈值 0.5 拒 2 条、0.6 拒 3 条 | 阈值是业务旋钮：调高少犯错但多拒答 |
| 6 堆号当情感标签 | 用每堆多数票猜好评差评 | **29/40 = 72.5%** vs NB 90% | 聚类按用词分堆，不按态度分堆 |

**实验 5 里那个最值得看的数字：N4「今天天气不错，出门散步。」**
它和语料里 027 的相似度是 **0.4852** —— 八竿子打不着的一句话，为什么有 0.49？因为「不错」是词典里的好评词，027 里也有「不错」。**一个词撞上就能拿到近 0.5 的余弦。** 这就是为什么「余弦 0.5 不代表一半像」（第 17 课就强调过），也是为什么需要阈值 + 人工抽检。

**实验 4 里那条最扎心的：025 的最近邻是 006（0.663，差评）。**
025 是「包装结实，苹果一个没压坏，放心」，006 是「苹果收到了，包装破了，苹果压坏了三个，申请退款」—— 用词几乎一样（包装、苹果、压坏），态度完全相反。**检索只看词重不重要，不看词前面的「没」「破了」**。所以「找相似留言给客服参考」可以，「拿最近邻的标签当结论」不行。

---

## 十四、第 8 步：八个坑，每个都跑给你看（`day32_errors.py`，10 分钟）

这一步解决什么问题：**知道哪里会翻车，比知道哪里能跑通更值钱。** 下面八个坑全部本机实跑，每个都按「现场 → 错在哪 → 怎么修」讲。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_errors.py —— 第 32 课·七个坑（收官项目最容易翻车的地方）

    坑 1  业务动作词盲区：「我要退款」被当成留言反馈，没人去办
    坑 2  空分词：「还行吧」→ 词表里一个词都切不出 → 只能靠先验硬判差评
    坑 3  缺参数硬跑：任务少了 addr → 工具查「addr」失败 → 静默少一段答案
    坑 4  clean_text 会把订单号转小写：A1024 → a1024，再查表就查不到
    坑 5  未登录词静默消失：「车厘子」被切成单字丢掉，关键词里永远没有它
    坑 6  语料内检索的假高分：自己跟自己比 1.0000；新留言 5 条里 3 条低于 0.60
    坑 7  JSON 忘 ensure_ascii=False：中文全变 \\uXXXX，文件胖一大圈
运行：python day32_errors.py
"""
import json

import day18_data as D18
import day31_agent as A31
import day32_assistant as AS
import day32_feedback as FB
import day32_router as R
from day16_clean import clean_text
from day30_data import ORDERS


def pit1():
    print("=" * 72)
    print("坑 1  业务动作词盲区：「我要退款」走去了哪条路")
    print("=" * 72)
    text = "我要退款"
    r = R.route(text)
    rec = AS.handle("P1", text)
    print("  输入：%s" % text)
    print("  路由：%s（%s）" % (r["route"], r["why"]))
    print("  回复：%s" % rec["reply"])
    print("  问题：用户要「办事」，系统只「登记」；「退款」是业务动作词，却不在规则 1~6 里。")
    print("  修法：把「退款 / 补发 / 投诉 / 转人工」登记成 clarify 或人工工单，别让它落进情感模型。\n")


def pit2():
    print("=" * 72)
    print("坑 2  空分词：「还行吧」被硬塞进情感模型")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    for text in ("还行吧", "你好，在吗？"):
        r = A.analyze(text)
        print("  %s → 分词 %s ｜ 情感 %s（%.3f / %.3f）｜ 关键词 %d 个 ｜ 堆 %s" % (
            text, r["tokens"], r["sentiment"], r["good_score"], r["bad_score"],
            len(r["keywords"]), r["cluster"]))
    print("  问题：没有词时，总分 = 先验（好评 -0.629 vs 差评 -0.762）→ 只靠「好评条数多」硬判好评，")
    print("        两边只差 0.133，却照样输出一个像模像样的结论。")
    print("  修法：路由先拦（空分词 → chat / 反问），模型层不做「没证据的判决」。\n")


def pit3():
    print("=" * 72)
    print("坑 3  缺参数硬跑：任务少了 addr 会怎样")
    print("=" * 72)
    bad_task = {"id": "P3", "intent": "cost_and_stock", "product": "土豆",
                "q": "土豆多少钱"}          # 故意不写 addr
    res = A31.run_task(bad_task)
    tools = [t["tool"] for t in res["trace"] if t["kind"] == "call"]
    fails = [t for t in res["trace"] if t["kind"] == "call" and not t["ok"]]
    print("  任务：%s" % bad_task)
    print("  轨迹工具链：%s" % " → ".join(tools))
    print("  失败步：%s" % (["%s(%s) %s" % (t["tool"], t["arg"], t["result"]) for t in fails] or "无"))
    print("  最终：stop_by=%s  n_steps=%d  答案 %d 段：%s" % (
        res["stop_by"], res["n_steps"], len(res["answer"]), res["answer"]))
    print("  问题：ok=%s、stop_by=%s，看着像成功，其实少了一段运费 —— 静默失败。" % (
        res["ok"], res["stop_by"]))
    print("  根因：day31_data.resolve_val 找不到 addr 时把字符串 'addr' 当字面量传给了工具。")
    # 正确做法：build_task 先校验
    try:
        import day32_task as TK
        TK.build_task("P3", {"intent": "cost_and_stock", "params": {"product": "土豆"},
                             "text": "土豆多少钱"})
    except ValueError as e:
        print("  正确做法：build_task 提前拦住 → ValueError: %s\n" % e)


def pit4():
    print("=" * 72)
    print("坑 4  clean_text 会把订单号转小写")
    print("=" * 72)
    raw = "订单A1024的鸡蛋少了一盒"
    washed = clean_text(raw)
    print("  原文        ：%s" % raw)
    print("  clean_text 后：%s" % washed)
    print("  ORDERS 的键 ：%s" % list(ORDERS))
    print("  直接查表 'A1024' in washed → %s（查不到！）" % ("A1024" in washed))
    print("  正确做法：find_order 先 upper() 再找 → %s" % R.find_order(raw))
    print("  教训：清洗函数是给「文本分析」用的，查编号/单号别让它把大小写改掉。\n")


def pit5():
    print("=" * 72)
    print("坑 5  未登录词静默消失：「车厘子很新鲜，满意。」")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    text = "车厘子很新鲜，满意。"
    r = A.analyze(text)
    print("  分词  ：%s（「车厘子」不在词典 → 切成单字 → 被 len<2 过滤掉）" % r["tokens"])
    print("  关键词：%s" % " / ".join("%s %.3f" % (w, s) for w, s in r["keywords"]))
    print("  在 70 词词表里？%s" % {w: (w in A.vocab) for w in ("车厘子", "新鲜", "满意")})
    print("  教训：词表外的词 = 不存在；要么加词典（第 18 课作业 1），要么承认看不见它。\n")


def pit6():
    print("=" * 72)
    print("坑 6  语料内检索的假高分：自比 1.0000，新留言可没这么高")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    inside = A.analyze("包装结实，苹果一个没压坏，放心。")
    print("  语料内 025 的 Top1：%s(%.4f) ← 自己跟自己比，必然 1.0" % (
        inside["similar"][0]["num"], inside["similar"][0]["sim"]))
    news = ["苹果有点小，但是很甜，价格便宜。", "鸡蛋破了两个，包装太薄了。",
            "团长辛苦了，回复很及时。", "今天天气不错，出门散步。", "车厘子很新鲜，满意。"]
    sims = []
    for t in news:
        s = A.analyze(t)["similar"][0]
        sims.append(s["sim"])
        print("  新留言：%s → Top1 %s(%.4f)" % (t, s["num"], s["sim"]))
    print("  阈值 0.60 下：语料内 8/8 全过（1.0000），新留言 5 条只有 %d 条过。" % (
        sum(1 for x in sims if x >= 0.60)))
    print("  教训：阈值要在「没见过的留言」上定，别拿语料内的高分骗自己。\n")


def pit7():
    print("=" * 72)
    print("坑 7  JSON 忘写 ensure_ascii=False")
    print("=" * 72)
    rec = AS.handle("M03", "番茄还有货吗？")
    good = json.dumps(rec, ensure_ascii=False)
    bad = json.dumps(rec, ensure_ascii=True)
    print("  ensure_ascii=False：%d 字符，开头 %s" % (len(good), good[:46]))
    print("  ensure_ascii=True ：%d 字符，开头 %s" % (len(bad), bad[:46]))
    print("  差距：%.2f 倍（中文被转成 \\uXXXX，人打开看不懂）" % (len(bad) / len(good)))
    print("  教训：第 10 课的老坑，到收官项目还会再犯；写 JSON 一律 ensure_ascii=False。\n")


def pit8():
    print("=" * 72)
    print("坑 8  办事词和评价词打架：「苹果很新鲜，价格便宜，满意。」")
    print("=" * 72)
    text = "苹果很新鲜，价格便宜，满意。"
    tokens = D18.tokenize18(text)
    old_hit = "价格" in text and bool(tokens)     # 旧规则 6：有「价格」就当办事
    print("  句子：%s" % text)
    print("  分词：%s（含评价词「新鲜」「满意」）" % " ".join(tokens))
    print("  若规则 6 不设守卫：句中有「价格」→ 直接判成 clarify（把夸奖当成了问价）")
    print("  现在（加守卫后）：route = %s（%s）" % (
        R.route(text)["route"], R.route(text)["why"]))
    print("  守卫条件：is_opinion = 有评价词 且 能切出关键词 → 跳过规则 6 去走反馈")
    print("  反面检查：真正的反问句「送到小区要运费吗？」→ %s（守卫没把该拦的放跑）" % (
        R.route("送到小区要运费吗？")["route"]))
    print("  教训：规则词表一定会撞车；每加一条规则，都要拿「容易误伤」的句子回归一遍。\n")


if __name__ == "__main__":
    pit1()
    pit2()
    pit3()
    pit4()
    pit5()
    pit6()
    pit7()
    pit8()
```
```

输出：

```text
```text
========================================================================
坑 1  业务动作词盲区：「我要退款」走去了哪条路
========================================================================
  输入：我要退款
  路由：feedback（规则 7：切出 1 个关键词（退款））
  回复：已登记为【差评】（好评 -5.612 / 差评 -3.846）；关键词：退款 2.609；最像：011(0.646) 004(0.437) 040(0.437)；归入 堆1 包装破损·退款补发
  问题：用户要「办事」，系统只「登记」；「退款」是业务动作词，却不在规则 1~6 里。
  修法：把「退款 / 补发 / 投诉 / 转人工」登记成 clarify 或人工工单，别让它落进情感模型。

========================================================================
坑 2  空分词：「还行吧」被硬塞进情感模型
========================================================================
  还行吧 → 分词 [] ｜ 情感 好评（-0.629 / -0.762）｜ 关键词 0 个 ｜ 堆 None
  你好，在吗？ → 分词 [] ｜ 情感 好评（-0.629 / -0.762）｜ 关键词 0 个 ｜ 堆 None
  问题：没有词时，总分 = 先验（好评 -0.629 vs 差评 -0.762）→ 只靠「好评条数多」硬判好评，
        两边只差 0.133，却照样输出一个像模像样的结论。
  修法：路由先拦（空分词 → chat / 反问），模型层不做「没证据的判决」。

========================================================================
坑 3  缺参数硬跑：任务少了 addr 会怎样
========================================================================
  任务：{'id': 'P3', 'intent': 'cost_and_stock', 'product': '土豆', 'q': '土豆多少钱'}
  轨迹工具链：查价格 → 查库存 → 算运费
  失败步：["算运费({'地址': 'addr'}) 没有这个地址：addr"]
  最终：stop_by=finish  n_steps=3  答案 2 段：['查价格(土豆)=土豆 三斤 十元', '查库存(土豆)=土豆 还剩 五份']
  问题：ok=True、stop_by=finish，看着像成功，其实少了一段运费 —— 静默失败。
  根因：day31_data.resolve_val 找不到 addr 时把字符串 'addr' 当字面量传给了工具。
  正确做法：build_task 提前拦住 → ValueError: cost_and_stock 缺少参数：['addr']

========================================================================
坑 4  clean_text 会把订单号转小写
========================================================================
  原文        ：订单A1024的鸡蛋少了一盒
  clean_text 后：订单a1024的鸡蛋少了一盒
  ORDERS 的键 ：['A1024', 'A1025', 'A1026']
  直接查表 'A1024' in washed → False（查不到！）
  正确做法：find_order 先 upper() 再找 → A1024
  教训：清洗函数是给「文本分析」用的，查编号/单号别让它把大小写改掉。

========================================================================
坑 5  未登录词静默消失：「车厘子很新鲜，满意。」
========================================================================
  分词  ：['新鲜', '满意']（「车厘子」不在词典 → 切成单字 → 被 len<2 过滤掉）
  关键词：满意 1.795 / 新鲜 1.540
  在 70 词词表里？{'车厘子': False, '新鲜': True, '满意': True}
  教训：词表外的词 = 不存在；要么加词典（第 18 课作业 1），要么承认看不见它。

========================================================================
坑 6  语料内检索的假高分：自比 1.0000，新留言可没这么高
========================================================================
  语料内 025 的 Top1：025(1.0000) ← 自己跟自己比，必然 1.0
  新留言：苹果有点小，但是很甜，价格便宜。 → Top1 013(0.5577)
  新留言：鸡蛋破了两个，包装太薄了。 → Top1 030(0.7363)
  新留言：团长辛苦了，回复很及时。 → Top1 021(0.7115)
  新留言：今天天气不错，出门散步。 → Top1 027(0.4852)
  新留言：车厘子很新鲜，满意。 → Top1 022(0.4465)
  阈值 0.60 下：语料内 8/8 全过（1.0000），新留言 5 条只有 2 条过。
  教训：阈值要在「没见过的留言」上定，别拿语料内的高分骗自己。

========================================================================
坑 7  JSON 忘写 ensure_ascii=False
========================================================================
  ensure_ascii=False：306 字符，开头 {"id": "M03", "input": "番茄还有货吗？", "route": "ta
  ensure_ascii=True ：546 字符，开头 {"id": "M03", "input": "\u756a\u8304\u8fd8\u67
  差距：1.78 倍（中文被转成 \uXXXX，人打开看不懂）
  教训：第 10 课的老坑，到收官项目还会再犯；写 JSON 一律 ensure_ascii=False。

========================================================================
坑 8  办事词和评价词打架：「苹果很新鲜，价格便宜，满意。」
========================================================================
  句子：苹果很新鲜，价格便宜，满意。
  分词：苹果 新鲜 价格 便宜 满意（含评价词「新鲜」「满意」）
  若规则 6 不设守卫：句中有「价格」→ 直接判成 clarify（把夸奖当成了问价）
  现在（加守卫后）：route = feedback（规则 7：切出 5 个关键词（苹果 新鲜 价格 便宜 满意））
  守卫条件：is_opinion = 有评价词 且 能切出关键词 → 跳过规则 6 去走反馈
  反面检查：真正的反问句「送到小区要运费吗？」→ clarify（守卫没把该拦的放跑）
  教训：规则词表一定会撞车；每加一条规则，都要拿「容易误伤」的句子回归一遍。
```
```

### 14.1 八个坑速查表

| 坑 | 现场 | 错在哪 | 修法 |
|---|---|---|---|
| 1 | 「我要退款」→ 走反馈，判差评，回「已登记」 | 「退款」是业务动作词，却不在规则 1～6 里 | 把退款/补发/投诉登记成 clarify 或人工工单 |
| 2 | 「还行吧」→ 分词空，却照样判好评（-0.629 vs -0.762） | 没有词时只剩先验，0.133 的差也敢下结论 | 路由先拦空分词，模型层不做「没证据的判决」 |
| 3 | 任务少 `addr` → 算运费(`addr`) 失败，`stop_by=finish`、答案 2 段 | `resolve_val` 找不到键就把键名当字面量；planner 无备选就跳过 | `build_task` 先校验必填参数，缺了直接 `ValueError` |
| 4 | `clean_text("订单A1024…")` → `a1024`，查表查不到 | 清洗函数会把字母转小写（为文本分析设计的） | 查订单号用原句 `upper()`，别先洗 |
| 5 | 「车厘子很新鲜，满意」→ 分词只剩 新鲜/满意 | 词表外 = 不存在，切成单字再被 `len<2` 过滤 | 加词典（第 18 课作业 1），或如实说明「看不见它」 |
| 6 | 语料内 Top1 相似度 1.0000，新留言只有 0.4465～0.7363 | 自己跟自己比当然 1.0 | 阈值在「没见过的留言」上定 |
| 7 | JSON 忘 `ensure_ascii=False` → 306 字符变 546 字符（1.78 倍） | 中文被转成 `\uXXXX` | 写 JSON 一律 `ensure_ascii=False` |
| 8 | 「苹果很新鲜，价格便宜，满意。」→ 被「价格」带去反问 | 办事词与评价词撞车 | 规则 6 加守卫：有评价词且切得出词 → 走反馈 |

### 14.2 三个「静默坑」，最值得背下来

坑 1、2、3 的共同点是：**程序不报错，还给你一个像模像样的回复** —— 这类 bug 比 `KeyError` 危险一百倍，因为没人会去修它。

- **坑 1 的根因是「能力清单」和「词表」没对齐。** 系统只有 4 个工具（查价格/库存/运费/订单），没有「退款」这个动作。用户说「我要退款」，系统就该老老实实回「退款请找团长/人工」，而不是把它塞进情感模型判个差评。
- **坑 2 的根因是「没证据也下结论」。** 先验好评 16/30 比差评 14/30 多，所以空消息永远判好评。**修法不是调模型，是在入口拦掉。** 路由的规则 8 就是干这个的。
- **坑 3 的根因是「字符串键被当成了字面量」。** `task.get("addr", "addr")` 这种写法，本意是「没有就用默认值」，结果默认值就是键名本身，工具拿到 `"addr"` 一查：没有这个地址。`stop_by` 还是 `finish`、`ok` 还是 `True` —— **所以「ok=True」不等于「事办全了」，还要看答案段数对不对。**

### 14.3 一个真实被修掉的坑：坑 8

写本课代码时，作业 2 的第一条留言「苹果很新鲜，价格便宜，满意。」一跑就露馅：

```text
route = clarify
为什么：有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址）
```

它明明是**好评留言**，只因为句子里有「价格」二字，就被规则 6 当成「想问价但没说全」。修法是在规则 6 前面加一个守卫：

```python
tokens = tokenize18(t)
is_opinion = has_any(t, EVAL_WORDS) and bool(tokens)
if (freight_hit or price_hit or stock_hit or "查" in t) and not is_opinion:
    return clarify ...
```

修完两件事都要验证：① 这句夸赞正确走反馈、判好评；② 真正的反问句「送到小区要运费吗？」仍然走 clarify。**只验证「改对了」不验证「没改坏」，是回归测试最常见的偷懒。** 自检脚本 `day32_check.py` 的 50 项就是干这个的。

> 记住：**静默错 > 报错；回归测试 = 改完把老用例全跑一遍。** 这两条比任何一个算法都值钱。

---

## 十五、第 9 步：回归自检（`day32_check.py`，5 分钟）

这一步解决什么问题：**改一行代码，怎么知道没把别的地方改坏？** 答案是 50 条断言一次跑完。

```python
```python
# -*- coding: utf-8 -*-
"""
day32_check.py —— 第 32 课·自检：把收官项目的关键数字逐条对一遍

分六组：数据 / 路由 / 反馈专线 / 办事专线 / 总调度与落盘 / 对照实验
任何一条对不上就打印 ×，最后汇总「N / N 项通过」。
运行：python day32_check.py
"""
import json
import os

import day32_data as D
import day32_router as R
import day32_feedback as FB
import day32_task as TK
import day32_assistant as AS
import day32_compare as C
from day32_feedback import FeedbackAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = []
FAIL = []


def ck(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("  ✓ %s" % name)
    else:
        FAIL.append(name)
        print("  × %s  %s" % (name, detail))


print("=" * 72)
print("一、数据（day32_data）")
print("=" * 72)
ck("消息 19 条", len(D.MESSAGES) == 19, len(D.MESSAGES))
rc = D.route_counts()
ck("办事 8 / 反馈 8 / 反问 1 / 闲聊 2",
   rc["task"] == 8 and rc["feedback"] == 8 and rc["clarify"] == 1 and rc["chat"] == 2, dict(rc))
ck("办事意图覆盖 5 种", len({m["gold_intent"] for m in D.MESSAGES if m["gold_route"] == "task"}) == 5)
ck("反馈好评 5 / 差评 3", sum(1 for m in D.MESSAGES if m["gold_label"] == "好评") == 5
   and sum(1 for m in D.MESSAGES if m["gold_label"] == "差评") == 3)
try:
    D.get_message("M99")
    ck("get_message 不存在的编号报 KeyError", False)
except KeyError:
    ck("get_message 不存在的编号报 KeyError", True)

print()
print("=" * 72)
print("二、路由（day32_router）")
print("=" * 72)
ok = 0
for m in D.MESSAGES:
    r = R.route(m["text"])
    ok += (r["route"] == m["gold_route"]
           and (m["gold_intent"] is None or r["intent"] == m["gold_intent"]))
ck("19 条路由全对", ok == 19, ok)
r4 = R.route(D.get_message("M04")["text"])
ck("M04 → with_retry（西瓜→番茄→小区）",
   r4["intent"] == "with_retry" and r4["params"] == {
       "bad_product": "西瓜", "product": "番茄", "addr": "小区", "fallback_product": "番茄"}, r4["params"])
r5 = R.route(D.get_message("M05")["text"])
ck("M05 → order_and_freight（A1024 / 公司）",
   r5["intent"] == "order_and_freight" and r5["params"] == {"order_id": "A1024", "addr": "公司"},
   r5["params"])
r8 = R.route(D.get_message("M08")["text"])
ck("M08 → order_and_freight（A1025 / 小区）",
   r8["intent"] == "order_and_freight" and r8["params"] == {"order_id": "A1025", "addr": "小区"},
   r8["params"])
ck("M09 → clarify", R.route(D.get_message("M09")["text"])["route"] == "clarify")
ck("空字符串 → clarify", R.route("")["route"] == "clarify")
ck("小写订单号也能认出：a1024 → A1024",
   R.find_order("订单 a1024 到哪了") == "A1024")
ck("单独「点赞」→ chat（礼貌词分支）", R.route("点赞")["route"] == "chat")
ck("带「谢谢」的长句仍走反馈",
   R.route("今天的蔬菜很新鲜，谢谢团长，下次还买。")["route"] == "feedback")

print()
print("=" * 72)
print("三、反馈专线（day32_feedback）")
print("=" * 72)
A = FeedbackAnalyzer()
ck("语料 40 / 训练 30 / 测试 10", len(A.rows) == 40 and len(A.test_rows) == 10)
ck("词表 70", len(A.vocab) == 70, len(A.vocab))
ck("6 堆条数 [11,9,6,6,4,4]",
   [len(c) for c in A.clusters] == [11, 9, 6, 6, 4, 4], [len(c) for c in A.clusters])
ck("堆1 好评 2 / 差评 9", A.cluster_info[1]["好评"] == 2 and A.cluster_info[1]["差评"] == 9)
ck("堆3 团长服务·缺货含 007/021/004/026/032/035",
   A.cluster_info[3]["nums"] == ["007", "021", "004", "026", "032", "035"], A.cluster_info[3]["nums"])
r025 = A.analyze("包装结实，苹果一个没压坏，放心。")
ck("025 分词 4 个", r025["tokens"] == ["包装", "苹果", "压坏", "放心"], r025["tokens"])
ck("025 判差评（模型判错）", r025["sentiment"] == "差评")
ck("025 分数 -18.078 / -17.085",
   abs(r025["good_score"] + 18.078) < 0.001 and abs(r025["bad_score"] + 17.085) < 0.001,
   (r025["good_score"], r025["bad_score"]))
ck("025 关键词第 1 是放心 0.9989",
   r025["keywords"][0][0] == "放心" and abs(r025["keywords"][0][1] - 0.9989) < 0.0002,
   r025["keywords"][0])
ck("025 最像 025(1.0000) / 006(0.6628) / 037(0.6335)",
   [s["num"] for s in r025["similar"]] == ["025", "006", "037"]
   and abs(r025["similar"][1]["sim"] - 0.6628) < 0.0002,
   [(s["num"], round(s["sim"], 4)) for s in r025["similar"]])
ck("025 归 堆1，平均相似 0.2702",
   r025["cluster"] == 1 and abs(r025["cluster_avg"] - 0.2702) < 0.0002, r025["cluster_avg"])
r_empty = A.analyze("还行吧")
ck("空分词：好评 -0.629 / 差评 -0.762，堆 None",
   r_empty["tokens"] == [] and abs(r_empty["good_score"] + 0.6286) < 0.001
   and abs(r_empty["bad_score"] + 0.7621) < 0.001 and r_empty["cluster"] is None)
r_che = A.analyze("车厘子很新鲜，满意。")
ck("未登录词「车厘子」消失：分词只剩 新鲜/满意", r_che["tokens"] == ["新鲜", "满意"], r_che["tokens"])

print()
print("=" * 72)
print("四、办事专线（day32_task）")
print("=" * 72)
m04 = D.get_message("M04")
out4 = TK.run_task_text("M04", R.route(m04["text"]))
ck("M04 走 4 步并正常收尾",
   out4["res"]["n_steps"] == 4 and out4["res"]["stop_by"] == "finish",
   (out4["res"]["n_steps"], out4["res"]["stop_by"]))
ck("M04 回答 3 段（失败那步不入账）", len(out4["res"]["answer"]) == 3, out4["res"]["answer"])
ck("M04 回答首段是番茄价格", out4["res"]["answer"][0] == "查价格(番茄)=番茄 五元 一斤")
try:
    TK.build_task("X", {"intent": "cost_and_stock", "params": {"product": "土豆"}, "text": "x"})
    ck("build_task 缺 addr 抛 ValueError", False)
except ValueError:
    ck("build_task 缺 addr 抛 ValueError", True)
out3 = TK.run_task_text("M03", R.route("番茄还有货吗？"))
ck("M03 一步收尾：番茄 还剩 十份",
   out3["res"]["n_steps"] == 1 and out3["reply"] == "查库存(番茄)=番茄 还剩 十份", out3["reply"])

print()
print("=" * 72)
print("五、总调度与落盘（day32_assistant）")
print("=" * 72)
recs, met = AS.batch(write=True)
ck("路由 19/19", met["route_ok"] == 19, met["route_ok"])
ck("办事 8/8", met["task_ok"] == 8 and met["task"] == 8, (met["task_ok"], met["task"]))
ck("反馈情感 7/8（错 M10）",
   met["fb_ok"] == 7 and met["fb"] == 8
   and [r["id"] for r in recs if r["route"] == "feedback"
        and r["detail"]["sentiment"] != D.get_message(r["id"])["gold_label"]] == ["M10"])
ck("闲聊/反问 3/3", met["chat_ok"] == 3 and met["chat"] == 3)
m10 = [r for r in recs if r["id"] == "M10"][0]
ck("M10 回复含「差评」与「堆1」", "差评" in m10["reply"] and "堆1" in m10["reply"])
m09 = [r for r in recs if r["id"] == "M09"][0]
ck("M09 回复是反问（含「还缺信息」）", "还缺信息" in m09["reply"])
m18 = [r for r in recs if r["id"] == "M18"][0]
ck("M18 回复是兜底话术（含「我可以帮您」）", "我可以帮您" in m18["reply"])
ck("报告文件已写出", os.path.exists(os.path.join(HERE, "助手报告.md")))
ck("记录 JSON 已写出", os.path.exists(os.path.join(HERE, "助手记录.json")))
data = json.load(open(os.path.join(HERE, "助手记录.json"), encoding="utf-8"))
ck("JSON 有 19 条记录 + metrics", len(data["records"]) == 19 and data["metrics"]["route_ok"] == 19)
md = open(os.path.join(HERE, "助手报告.md"), encoding="utf-8").read()
ck("报告含「19 / 19」与「7 / 8」", "19 / 19" in md and "7 / 8" in md)
ck("JSON 中文未被转义（直接能读）", "番茄还有货吗" in json.dumps(data, ensure_ascii=False)
   and "\\u756a" not in open(os.path.join(HERE, "助手记录.json"), encoding="utf-8").read())

print()
print("=" * 72)
print("六、对照实验（day32_compare）")
print("=" * 72)
import io
import contextlib


def quiet(fn):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        v = fn()
    return v, buf.getvalue()


v1, _ = quiet(C.exp1_route_order)
v2, _ = quiet(C.exp2_no_router)
v3, _ = quiet(C.exp3_leak)
v4, _ = quiet(C.exp4_1nn)
v5, _ = quiet(C.exp5_threshold)
v6, _ = quiet(C.exp6_cluster_label)
ck("实验1 错序后路由 17/19", v1 == 17, v1)
ck("实验2 非反馈被硬判 7 条", v2 == 7, v2)
ck("实验3 留出 9/10、自测 39/40", v3 == (9, 39), v3)
ck("实验4 1-NN 留一 5/10", v4 == 5, v4)
ck("实验5 阈值 0.50 拒答 2 条", sum(1 for x in v5 if x < 0.50) == 2, [round(x, 4) for x in v5])
ck("实验6 堆号多数票 29/40", v6 == 29, v6)

print()
print("=" * 72)
print("自检结果：%d / %d 项通过，失败 %d 项" % (len(PASS), len(PASS) + len(FAIL), len(FAIL)))
if FAIL:
    print("失败项：", FAIL)
print("=" * 72)
```
```

输出：

```text
```text
========================================================================
一、数据（day32_data）
========================================================================
  ✓ 消息 19 条
  ✓ 办事 8 / 反馈 8 / 反问 1 / 闲聊 2
  ✓ 办事意图覆盖 5 种
  ✓ 反馈好评 5 / 差评 3
  ✓ get_message 不存在的编号报 KeyError

========================================================================
二、路由（day32_router）
========================================================================
  ✓ 19 条路由全对
  ✓ M04 → with_retry（西瓜→番茄→小区）
  ✓ M05 → order_and_freight（A1024 / 公司）
  ✓ M08 → order_and_freight（A1025 / 小区）
  ✓ M09 → clarify
  ✓ 空字符串 → clarify
  ✓ 小写订单号也能认出：a1024 → A1024
  ✓ 单独「点赞」→ chat（礼貌词分支）
  ✓ 带「谢谢」的长句仍走反馈

========================================================================
三、反馈专线（day32_feedback）
========================================================================
  ✓ 语料 40 / 训练 30 / 测试 10
  ✓ 词表 70
  ✓ 6 堆条数 [11,9,6,6,4,4]
  ✓ 堆1 好评 2 / 差评 9
  ✓ 堆3 团长服务·缺货含 007/021/004/026/032/035
  ✓ 025 分词 4 个
  ✓ 025 判差评（模型判错）
  ✓ 025 分数 -18.078 / -17.085
  ✓ 025 关键词第 1 是放心 0.9989
  ✓ 025 最像 025(1.0000) / 006(0.6628) / 037(0.6335)
  ✓ 025 归 堆1，平均相似 0.2702
  ✓ 空分词：好评 -0.629 / 差评 -0.762，堆 None
  ✓ 未登录词「车厘子」消失：分词只剩 新鲜/满意

========================================================================
四、办事专线（day32_task）
========================================================================
  ✓ M04 走 4 步并正常收尾
  ✓ M04 回答 3 段（失败那步不入账）
  ✓ M04 回答首段是番茄价格
  ✓ build_task 缺 addr 抛 ValueError
  ✓ M03 一步收尾：番茄 还剩 十份

========================================================================
五、总调度与落盘（day32_assistant）
========================================================================
  ✓ 路由 19/19
  ✓ 办事 8/8
  ✓ 反馈情感 7/8（错 M10）
  ✓ 闲聊/反问 3/3
  ✓ M10 回复含「差评」与「堆1」
  ✓ M09 回复是反问（含「还缺信息」）
  ✓ M18 回复是兜底话术（含「我可以帮您」）
  ✓ 报告文件已写出
  ✓ 记录 JSON 已写出
  ✓ JSON 有 19 条记录 + metrics
  ✓ 报告含「19 / 19」与「7 / 8」
  ✓ JSON 中文未被转义（直接能读）

========================================================================
六、对照实验（day32_compare）
========================================================================
  ✓ 实验1 错序后路由 17/19
  ✓ 实验2 非反馈被硬判 7 条
  ✓ 实验3 留出 9/10、自测 39/40
  ✓ 实验4 1-NN 留一 5/10
  ✓ 实验5 阈值 0.50 拒答 2 条
  ✓ 实验6 堆号多数票 29/40

========================================================================
自检结果：50 / 50 项通过，失败 0 项
========================================================================
```
```

50 项分六组，每组守一块阵地：

| 组 | 项数 | 守什么 | 典型断言 |
|---|---|---|---|
| 一、数据 | 5 | 19 条消息的分布没被改乱 | 办事 8 / 反馈 8 / 反问 1 / 闲聊 2 |
| 二、路由 | 9 | 8 条规则、顺序、边界 | M04 参数四件套；小写 `a1024` 认得出；单独「点赞」走 chat |
| 三、反馈专线 | 13 | 五道工序的数字 | 025：4 词 / 差评 / -18.078 / 0.9989 / 0.6628 / 堆1 |
| 四、办事专线 | 5 | 任务校验 + 多步轨迹 | M04 4 步 3 段；缺 addr 抛 ValueError |
| 五、总调度与落盘 | 12 | 四个指标 + 两个文件 | 路由 19/19；反馈 7/8 且唯一错 M10；JSON 中文没被转义 |
| 六、对照实验 | 6 | 六组数字没变 | 错序 17/19；1-NN 5/10；堆号多数票 29/40 |

**为什么断言要写「具体数字」而不是「差不多」？** 比如 025 的分数写成 `abs(score + 18.078) < 0.001`：浮点数比较不能用 `==`（第 17 课的教训：余弦自比会得到 1.0000000000000002），但也不能放宽到 0.1，否则改了词典你也发现不了。**容差写 1e-3，是因为四舍五入到三位小数。**

---

## 十六、今日作业（3 条，全部有复核脚本 `_hw32_check.py`）

### 作业 1（手算，约 8 分钟）

拿计算器（或纸笔）复算 025 的三个数，不许直接看程序输出：

1. 朴素贝叶斯两类总分（好评、差评各是多少？差评领先多少？）；
2. 「放心」的 TF-IDF（df 是几？tf 是几分之几？idf 多少？乘起来多少？）；
3. 025 与 006 的余弦（点积多少？两个长度各多少？除出来多少？）。

### 作业 2（改代码/加数据，约 6 分钟）

用 `day32_assistant.handle()` 跑下面两条**语料外的新留言**，把 `route / sentiment / 关键词 Top3 / 最像的 3 条 / 堆号` 记下来：

- H1：「苹果很新鲜，价格便宜，满意。」
- H2：「苹果烂了，要退款。」

然后回答：H1 里「价格」二字差点把它带去哪条路？是哪一行守卫把它救回来的？

### 作业 3（改路由顺序，约 5 分钟）

1. 把 `day32_router.route()` 里的「规则 1 订单」挪到「运费/价格/库存」判断之后，重跑 19 条，看哪两条被误伤；
2. 在 19 条之外再加一条「送到公司要运费吗？」，它会走哪条路？为什么？

### 作业复核脚本（实跑结果）

```python
```python
# -*- coding: utf-8 -*-
"""
_hw32_check.py —— 第 32 课·今日作业复核（三条作业全部本机实跑）

作业 1  手算 025：NB 两类总分 / 「放心」TF-IDF / 025 与 006 余弦
作业 2  新留言跑助手：夸的走反馈、骂的走反馈；并看「价格」二字差点把它带偏
作业 3  改路由顺序：订单规则挪到最后 → M05/M08 误伤；加「送到公司要运费吗？」→ clarify
运行：python _hw32_check.py
"""
import math
from fractions import Fraction

import day18_data as D18
import day32_assistant as AS
import day32_data as D
import day32_router as R
from day32_feedback import FeedbackAnalyzer


def hw1():
    print("=" * 72)
    print("作业 1  手算 025 的三个数")
    print("=" * 72)
    A = FeedbackAnalyzer()
    m = A.nb
    tokens = ["包装", "苹果", "压坏", "放心"]
    # (1) NB 两类总分：先验 + 四个词的 log((c+1)/(类总词数+词典))
    scores = {}
    for lb in ("好评", "差评"):
        s = math.log(m["doc_count"][lb] / m["n_docs"])
        for t in tokens:
            s += math.log((m["word_count"][lb][t] + 1) / (m["total_words"][lb] + m["vocab_size"]))
        scores[lb] = s
    print("  ① 手算 NB：好评 %.3f / 差评 %.3f（差评领先 %.3f）" % (
        scores["好评"], scores["差评"], scores["差评"] - scores["好评"]))
    assert abs(scores["好评"] + 18.078) < 0.001 and abs(scores["差评"] + 17.085) < 0.001

    # (2) 「放心」TF-IDF：tf=1/4，idf=ln(40/df)+1，df=2
    df = sum(1 for toks in A.docs if "放心" in toks)
    tfidf = float(Fraction(1, 4)) * (math.log(40 / df) + 1)
    print("  ② 手算「放心」：df=%d，tf=1/4，idf=ln(20)+1=%.4f，TF-IDF=%.4f" % (
        df, math.log(40 / df) + 1, tfidf))
    assert df == 2 and abs(tfidf - 0.9989) < 0.0002

    # (3) 余弦 025 vs 006
    i25, i06 = A.nums.index("025"), A.nums.index("006")
    v1, v2 = A.vectors[i25], A.vectors[i06]
    cos = (sum(a * b for a, b in zip(v1, v2))
           / (math.sqrt(sum(a * a for a in v1)) * math.sqrt(sum(b * b for b in v2))))
    print("  ③ 手算余弦 025 vs 006：点积 1.677052 ÷ (1.709023×1.480562) = %.6f" % cos)
    assert abs(cos - 0.6628) < 0.0002
    print("  作业 1 通过\n")


def hw2():
    print("=" * 72)
    print("作业 2  两条新留言走完整助手")
    print("=" * 72)
    ra = AS.handle("H1", "苹果很新鲜，价格便宜，满意。")
    print("  H1 苹果很新鲜，价格便宜，满意。")
    print("     route=%s intent=%s" % (ra["route"], ra["intent"]))
    print("     回复：%s" % ra["reply"])
    d = ra["detail"]
    print("     分词=%s 关键词=%s 最像=%s 堆=%s(%.4f)" % (
        d["tokens"], [(w, round(s, 3)) for w, s in d["keywords"]],
        [(s["num"], round(s["sim"], 4)) for s in d["similar"]],
        d["cluster"], d["cluster_avg"]))
    assert ra["route"] == "feedback" and d["sentiment"] == "好评"
    assert abs(d["keywords"][0][1] - 0.718) < 0.002 and d["similar"][0]["num"] == "013"
    assert d["cluster"] == 2 and abs(d["cluster_avg"] - 0.2181) < 0.001

    rb = AS.handle("H2", "苹果烂了，要退款。")
    print("  H2 苹果烂了，要退款。")
    print("     route=%s intent=%s" % (rb["route"], rb["intent"]))
    print("     回复：%s" % rb["reply"])
    d2 = rb["detail"]
    assert rb["route"] == "feedback" and d2["sentiment"] == "差评"
    assert d2["tokens"] == ["苹果", "烂了", "退款"] and d2["similar"][0]["num"] == "002"
    assert d2["cluster"] == 1

    # 守卫对照：没有守卫时 H1 会被「价格」带去 clarify
    is_opinion = R.has_any("苹果很新鲜，价格便宜，满意。", R.EVAL_WORDS) and bool(D18.tokenize18("苹果很新鲜，价格便宜，满意。"))
    print("  H1 若没有守卫：is_opinion=%s → 会被规则 6 判成 clarify（误伤）" % is_opinion)
    assert is_opinion is True and R.route("送到小区要运费吗？")["route"] == "clarify"
    print("  作业 2 通过\n")


def hw3():
    print("=" * 72)
    print("作业 3  改路由顺序 + 加一条反问句")
    print("=" * 72)

    def route_order_last(text):
        """把订单规则挪到「运费/价格/库存」之后（错误顺序）"""
        if ("运费" in text or "送到" in text) and not any(p in text for p in R.PRODUCTS):
            return "clarify", None
        r = R.route(text)
        return r["route"], r["intent"]

    hit = []
    for m in D.MESSAGES:
        rt, it = route_order_last(m["text"])
        ok = rt == m["gold_route"] and (m["gold_intent"] is None or it == m["gold_intent"])
        if not ok:
            hit.append((m["id"], rt))
    print("  订单规则挪到最后 → 误伤 %d 条：%s" % (len(hit), hit))
    assert [h[0] for h in hit] == ["M05", "M08"]

    extra = "送到公司要运费吗？"
    r = R.route(extra)
    print("  新增「%s」→ %s（%s）" % (extra, r["route"], r["why"]))
    assert r["route"] == "clarify"
    print("  作业 3 通过\n")


if __name__ == "__main__":
    hw1()
    hw2()
    hw3()
    print("三条作业全部复核通过")
```
```

输出：

```text
```text
========================================================================
作业 1  手算 025 的三个数
========================================================================
  ① 手算 NB：好评 -18.078 / 差评 -17.085（差评领先 0.993）
  ② 手算「放心」：df=2，tf=1/4，idf=ln(20)+1=3.9957，TF-IDF=0.9989
  ③ 手算余弦 025 vs 006：点积 1.677052 ÷ (1.709023×1.480562) = 0.662784
  作业 1 通过

========================================================================
作业 2  两条新留言走完整助手
========================================================================
  H1 苹果很新鲜，价格便宜，满意。
     route=feedback intent=None
     回复：已登记为【好评】（好评 -19.373 / 差评 -22.366）；关键词：满意 0.718 / 便宜 0.661 / 苹果 0.616；最像：013(0.732) 027(0.343) 010(0.342)；归入 堆2 价格品质·水果蔬菜
     分词=['苹果', '新鲜', '价格', '便宜', '满意'] 关键词=[('满意', 0.718), ('便宜', 0.661), ('苹果', 0.616)] 最像=[('013', 0.732), ('027', 0.3425), ('010', 0.3417)] 堆=2(0.2181)
  H2 苹果烂了，要退款。
     route=feedback intent=None
     回复：已登记为【差评】（好评 -14.886 / 差评 -11.111）；关键词：烂了 1.332 / 苹果 1.026 / 退款 0.870；最像：002(0.644) 006(0.511) 029(0.489)；归入 堆1 包装破损·退款补发
  H1 若没有守卫：is_opinion=True → 会被规则 6 判成 clarify（误伤）
  作业 2 通过

========================================================================
作业 3  改路由顺序 + 加一条反问句
========================================================================
  订单规则挪到最后 → 误伤 2 条：[('M05', 'clarify'), ('M08', 'clarify')]
  新增「送到公司要运费吗？」→ clarify（有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址））
  作业 3 通过

三条作业全部复核通过
```
```

三条作业的答案要点（先自己做，再对照）：

| 作业 | 答案 |
|---|---|
| 1 | ① 好评 -18.078 / 差评 -17.085，差评领先 0.993；② df=2，tf=1/4，idf=ln20+1=3.9957，TF-IDF=0.9989；③ 点积 1.677052 ÷ (1.709023×1.480562) = 0.662784 |
| 2 | H1 → feedback，好评（-19.373 / -22.366），关键词 满意 0.718 / 便宜 0.661 / 苹果 0.616，最像 013(0.732) / 027(0.343) / 010(0.342)，堆2（平均 0.2181）。没有守卫时「价格」会触发规则 6 → clarify；守卫 `is_opinion` 把它救回反馈线。H2 → feedback，差评（-14.886 / -11.111），关键词 烂了 1.332 / 苹果 1.026 / 退款 0.870，最像 002(0.644) / 006(0.511) / 029(0.489)，堆1 |
| 3 | 误伤 M05、M08（都变成 clarify，路由 17/19）；「送到公司要运费吗？」→ clarify（有运费意图，但缺商品名/订单号，规则 6 拦住） |

> 记住：**作业不是「跑一遍」，是「先猜、再跑、对不上就找原因」。** 作业 1 手算和程序差 0.001 以内算对；差得多就是哪一步按错了。

---

## 十七、自测（6 题，含 2 道报错排查；答案平铺在每题下方）

### 第 1 题（路由顺序）

用户说：「订单 A1026 到哪了？送到乡下运费多少？」请写出：去向（`route`）、意图（`intent`）、最终回复（`reply`）。

**答案**：`route = task`，`intent = order_and_freight`。`find_order` 找到 `A1026`，`find_addr` 找到 `乡下`；规则 1 命中 → 查订单(A1026)=订单 A1026 已 取消；算运费(乡下)=乡下 运费 十元。注意如果先问「运费」规则，这条会被误判成 clarify（缺商品名）。

### 第 2 题（链式成功率）

假设一条流水线有 4 道工序，每道工序准确率都是 0.98。四道全对的概率是多少？如果每道只有 0.9 呢？请用分数或小数写出算式。

**答案**：0.98⁴ = 0.98×0.98×0.98×0.98 = 0.92236816（约 92.2%）；0.9⁴ = 0.6561（约 65.6%）。每道工序只差 0.08，串 4 道就差了 26.6 个百分点 —— 这就是「能合并的步骤别硬拆、能用规则别上模型」的数学依据。

### 第 3 题（概念辨析）

「堆1 里 11 条有 9 条是差评，所以以后新留言只要归到堆1，就直接判差评。」这句话对不对？用本课的数字说明。

**答案**：不对。① 聚类按「用词像不像」分堆，不按态度分：堆1 里就有 017、025 两条好评，堆2 里 9 条有 7 条好评却混着 033、036 两条差评；② 实测拿每堆多数票当情感标签只有 29/40 = 72.5%，而朴素贝叶斯留出是 9/10 = 90%；③ 正确用法：堆号只当「主题标签」（包装破损、配送时效…），态度判给情感模型。

### 第 4 题（边界条件）

用户只说了两个字「好的」。它会走哪条路？如果绕过路由、直接把它塞进 `FeedbackAnalyzer.analyze()`，会得到什么？为什么说这是坑？

**答案**：`tokenize18("好的")` → `[]`（「好」「的」都在停用词表里），路由规则 7 不成立 → 规则 8 兜底 `chat`，回复「我可以帮您…」。若硬塞进 `analyze()`：分词空 → 好评 -0.629 / 差评 -0.762 → 判「好评」，关键词 0 个、相似度全 0、`cluster = None`。坑在于：它只靠先验（好评条数多）就输出了一个像模像样的结论，两边只差 0.133，属于「没证据也下判决」。所以空消息必须在入口拦掉。

### 第 5 题（报错排查：KeyError: 'tools'）

同学写报告时，对 19 条记录统一写 `rec["detail"]["tools"]`，跑到 M10 时报：

```text
KeyError: 'tools'
```

错在哪？怎么修？

**答案**：M10 走的是反馈线，`detail` 里只有 `tokens / sentiment / good_score / bad_score / keywords / similar / cluster / cluster_name / cluster_avg`，根本没有 `tools` 这个键 —— 只有办事线的 `detail` 才有 `tools / n_steps / stop_by / task / answer`。修法两种：① 先判 `if rec["route"] == "task":` 再取；② 用 `rec["detail"].get("tools", [])` 给默认值。根因是**四条专线的 `detail` 形状不同，跨线取值前必须先看 `route`**。

### 第 6 题（报错排查：KeyError 与 ValueError）

下面两段报错分别是怎么触发的？各说明什么设计？

```text
A: KeyError: '没有这条消息：M20'
B: ValueError: cost_and_stock 缺少参数：['addr']
```

**答案**：
- A 是调用 `day32_data.get_message("M20")` 触发的：19 条里只有 M01～M19，查不到就当场 `raise KeyError`，不返回 `None`。设计意图：**错误尽早暴露**，免得下游拿到 `None` 再报一个更难查的 `TypeError: 'NoneType' object is not subscriptable`。
- B 是调用 `day32_task.build_task()` 时参数表 `REQUIRED["cost_and_stock"] = ["product", "addr"]` 发现少了 `addr` 触发的。设计意图：**在入口校验，不带着半截参数去跑工具**。如果不校验硬跑，就会像坑 3 那样：`算运费({"地址": "addr"})` 失败 → planner 跳过 → `stop_by=finish`、答案只剩 2 段，**静默失败**。

---

## 十八、收官总结：NLP 入门 16 课，你走完了哪条路

| 课 | 一句话记住它 |
|---|---|
| 第 16 课 文本清洗与词频统计 | 脏文本先洗再切；词典 + 停用词 + 编码兜底 |
| 第 17 课 词袋向量与 TF-IDF | 把词变数：TF 看这条，IDF 看全体；余弦量「像不像」 |
| 第 18 课 朴素贝叶斯情感分类 | 数出来的概率判好评差评；平滑防零；留出集才算数 |
| 第 19 课 关键词提取 TextRank | 词连成图互相投票；总分恒等于词数 |
| 第 20 课 文本聚类 | 距离 = 1 − 余弦；平均连接；聚类按用词不按态度 |
| 第 21 课 语义向量与 RAG 入门 | 共现向量让「番茄≈西红柿」；检索 Top3 拼提示词 |
| 第 22 课 真词向量与向量库 | 高维压 50 维保余弦；LSH 分桶换速度；量化省存储 |
| 第 23 课 word2vec 与词向量算术 | 用邻居猜词；负采样加速；类比 = 平移找最近 |
| 第 24 课 注意力机制入门 | 从平均到加权；信息全在 q；温度调锐度 |
| 第 25 课 Transformer 骨架 | 位置编码 / 残差 / 层归一化 / 前馈；平均收口会抹掉位置 |
| 第 26 课 训练与反向传播 | 梯度校验；学习率；训练集不等于留出集 |
| 第 27 课 文本生成与采样 | 损失、PPL、贪心/温度采样；小模型只会背模板 |
| 第 28 课 指令微调入门 | 掩码只算答案；模板依赖；留出 40% 暴露真相 |
| 第 29 课 多轮对话与上下文 | 历史拼接/截断；指代与省略；无关历史会帮倒忙 |
| 第 30 课 工具调用入门 | 模型写办事单，程序去执行；约束解码锁格式 |
| 第 31 课 多步工具调用与 Agent | 大脑 + 循环 + 手 + 账本；三道护栏；失败换路 |
| **第 32 课 综合实战** | **导诊台分流 + 五道工序反馈线 + 多步 Agent 办事线 + 19 条验收 18/19 + 50 项自检** |

**这一课真正的收获，不是又学了一个算法，而是学会「怎么把学过的东西装成一台机器」：**

1. **先定接口**（统一记录 7 字段），再写功能；
2. **先出考题**（19 条带标准答案的评测集），再写答案；
3. **能用规则别上模型**（路由 100% 稳，情感 90% 够用，小模型 40% 的问答不接）；
4. **每个数字能手算**（025 的 -18.078 / 0.9989 / 0.6628 / 0.2702 全部纸笔复现）；
5. **每个设计有对照**（六组实验，改一个变量看一个数字）；
6. **每个坑有修法 + 回归**（8 个坑，50 项自检，改完把老用例全跑一遍）。

> 记住：**会写函数只是入门，会组装、会验收、会解释每个数字从哪来，才算能交付。** 这句话比本课所有代码都重要。

### 下一步（NLP 入门之后的去向）

NLP 入门 16 课到此收官。下一阶段建议往「**Python 工程化 + 把项目变成服务**」走：虚拟环境与依赖管理 → 异常与日志 → 类与模块化重构 → 用轻量 Web 框架把本课小助手做成一个网页接口（浏览器输入一句话，后端 `handle()` 返回回复）。具体下一站以进度文件「下一站」为准。

### 本课产出文件清单（都在 `code/`）

| 文件 | 作用 | 大小/行数（实测） |
|---|---|---|
| `day32_data.py` | 19 条评测消息 + 6 堆主题名 | 162 行 |
| `day32_router.py` | 前台路由：8 条规则 | 185 行 |
| `day32_feedback.py` | 反馈专线：五道工序 | 162 行 |
| `day32_task.py` | 办事专线：任务装配 + 多步 Agent | 78 行 |
| `day32_assistant.py` | 总调度 + 批量验收 + 落盘 + `--ask` | 208 行 |
| `day32_handcalc.py` | 数学手算七段 | 159 行 |
| `day32_compare.py` | 六组对照实验 | 172 行 |
| `day32_errors.py` | 八个坑 | 166 行 |
| `day32_check.py` | 50 项回归自检 | 194 行 |
| `_hw32_check.py` | 三条作业复核 | 120 行 |
| `助手报告.md` | 给人看的运行报告 | 10,860 字节 |
| `助手记录.json` | 给程序看的 19 条记录 | 22,181 字节 |

### 进度节点

- **核心知识点**：意图路由（规则顺序 + 守卫）、统一记录接口、评测集与标准答案、流水线五道工序、任务装配与必填校验、端到端验收指标、链式成功率、静默失败、回归自检
- **学习进度节点**：第 32 课完成 → **NLP 入门 16 课全部收官**（Python 基础 → Python 实战 → NLP 入门 三段路线走完）