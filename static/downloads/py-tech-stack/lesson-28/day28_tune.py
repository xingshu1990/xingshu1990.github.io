# -*- coding: utf-8 -*-
"""
day28_tune.py —— 三个对照实验：掩码、语料条数、推理策略

正题用 80 轮训出了 问答模型28.json（训练集 95.5% / 留出集 40.0%）。
这一节用同一套代码、同一组超参做三个对照实验，看清「什么真的有用」：

  实验 1  掩码 vs 不掩码（30 轮）
          只给答案出题（237 题） vs 整条序列都出题（421 题）
          看：训练损失、训练集命中、留出集命中

  实验 2  语料条数 → 留出集命中（8 / 16 / 24 / 36 / 44 条，30 轮）
          看：语料覆盖到哪个意图，留出集对应那题才可能答对

  实验 3  推理策略：贪心 / 温度 / top-k（用存档模型，不重训）
          看：答题任务要不要随机采样

运行：python day28_tune.py   （约 5～6 分钟；实验 3 读存档，实验 1/2 现场重训）
"""
import math
import os
import time

import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=76):
    print(ch * n)


def summarize(res):
    """返回 (整句命中数, 首词命中数, 总数)"""
    ok = sum(r["exact"] for r in res)
    first = sum(1 for r in res if r["pred"] and r["pred"][0] == r["gold"][0])
    return ok, first, len(res)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")

# ============================================================
line()
print("实验 1：掩码 vs 不掩码（30 轮，学习率 0.05，其他完全一样）")
line()
print()
rows_mask = Q.samples(mask_question=True)
rows_full = Q.samples(mask_question=False)
print("  只给答案出题（mask）：%d 道填空题" % len(rows_mask))
print("  整条序列都出题（full）：%d 道填空题" % len(rows_full))
print()
print("  %-22s %-12s %-14s %-14s %-12s %s" % ("做法", "训练损失", "训练集整句", "留出集整句", "留出集首词", "耗时"))
print("  " + "-" * 80)
tune_res = {}
for name, rows in (("只给答案出题 mask", rows_mask), ("整条序列都出题 full", rows_full)):
    t0 = time.time()
    P, hist = L.train_qa(rows, space, epochs=30, lr=0.05)
    dt = time.time() - t0
    r_tr = L.answer_all(tr_pairs, space, P)
    r_te = L.answer_all(te_pairs, space, P)
    ok_tr, _, _ = summarize(r_tr)
    ok_te, f_te, _ = summarize(r_te)
    tune_res[name] = (P, hist, r_te)
    print("  %-22s %-12.4f %-14s %-14s %-12s %.0f 秒"
          % (name, hist[-1], "%d/44" % ok_tr, "%d/10" % ok_te, "%d/10" % f_te, dt))
print()
print("  读法：mask 只用 237 道题，full 有 421 道题（多了近八成，耗时也更长；")
print("        耗时每次跑略有波动，这里只看数量级：mask 约 1 分钟，full 约 1.5 分钟）。")
print("  两者的「最后损失」不能直接比（题目不一样多），要比就比同一把尺子：")
print("    mask：训练集 22/44、留出集 3/10；full：训练集 15/44、留出集 2/10。")
print("  mask 用更少的题、更短的时间，训练集和留出集都更高 ——")
print("  因为 full 把力气花在学「怎么写问题」上，答题的梯度被摊薄了。")
print("  小细节：full 的留出集「首词命中」6/10 反而比 mask 的 5/10 高一点，")
print("  但整句只有 2/10：开头蒙对、后面写歪 —— 和 E02「多吐一个词」是同一种毛病。")
print()
P_full = tune_res["整条序列都出题 full"][0]
r_te_full = tune_res["整条序列都出题 full"][2]
print("  full 模型在留出集前 3 题的回答：")
for r in r_te_full[:3]:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    print("    %s %s → %s" % (r["id"], "".join(r["q"]), ans))
print()

# ============================================================
line()
print("实验 2：语料条数 → 留出集命中（30 轮，学习率 0.05）")
line()
print()
print("  %-8s %-10s %-12s %-12s %-12s %s" % ("训练条数", "填空题数", "训练集整句", "留出集整句", "留出集首词", "答对的留出题"))
print("  " + "-" * 84)
for n in (8, 16, 24, 36, 44):
    sub = tr_pairs[:n]
    rows = Q.samples(sub)
    P, hist = L.train_qa(rows, space, epochs=30, lr=0.05)
    r_tr = L.answer_all(sub, space, P)
    r_te = L.answer_all(te_pairs, space, P)
    ok_tr, _, _ = summarize(r_tr)
    ok_te, f_te, _ = summarize(r_te)
    hit_ids = [r["id"] for r in r_te if r["exact"]]
    print("  %-8d %-10d %-12s %-12s %-12s %s"
          % (n, len(rows), "%d/%d" % (ok_tr, n), "%d/10" % ok_te, "%d/10" % f_te,
             " ".join(hit_ids) if hit_ids else "—"))
print()
print("  读法：30 轮下，留出集整句命中是 1 → 2 → 3 → 3 → 3：前 24 条涨得快，")
print("  再往上加语料就停在 3/10 不动了（正题用 80 轮是 4/10，说明轮数也得跟上）。")
print("  答对的题也在换：24 条时是 E01/E03/E05，36 条时变成 E03/E05/E08。")
print("  前 8 条只覆盖「退款、配送」两个意图，所以留出集里只有退款题 E01 能答对；")
print("  语料覆盖到哪个意图，那个意图的留出题才有机会被答对。")
print("  第 26 课那句「要更多数据，不是更复杂结构」在本课再次成立；但数据也不是万能药：")
print("  44 条语料 + 5396 个参数，模型仍以背题为主，想再涨得靠更大、更多样的语料。")
print()

# ============================================================
line()
print("实验 3：推理策略 —— 答题要不要随机采样？（读存档模型，不重训）")
line()
print()
P = L.load_params(CKPT)
STRATS = [
    ("贪心 greedy", dict(strategy="greedy")),
    ("温度 T=0.5", dict(strategy="temp", temp=0.5)),
    ("温度 T=1.0", dict(strategy="temp", temp=1.0)),
    ("温度 T=1.5", dict(strategy="temp", temp=1.5)),
    ("温度 T=1.0 + top-k=5", dict(strategy="temp", temp=1.0, k=5)),
]
print("  %-24s %-14s %s" % ("策略", "留出集整句", "第 1 题「退钱几天到账」的答案"))
print("  " + "-" * 86)
q0 = te_pairs[0]["q"]
gold0 = " ".join(te_pairs[0]["a"])
for name, kw in STRATS:
    res = []
    for p in te_pairs:
        pred = L.generate_answer(p["q"], space, P, **kw)
        res.append(dict(pred=pred, gold=p["a"], exact=(pred == p["a"])))
    ok_te, _, _ = summarize(res)
    a0 = " ".join(L.generate_answer(q0, space, P, **kw))
    print("  %-24s %-14s %s" % (name, "%d/10" % ok_te, a0))
print()
print("  标准答案：「%s」" % gold0)
print()
print("  读法：贪心 4/10 最高；温度越高越爱「抽签」，答案开始重复、跑偏（T=1.5 只对 1 条）。")
print("  生成文章可以加温度找灵感；答题要的是「稳定答对」，所以本课默认贪心。")
print("  现实里的客服助手也一样：同一个问题问两遍，答案不能变来变去。")
