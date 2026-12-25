# -*- coding: utf-8 -*-
"""
day28_eval.py —— 问答模型怎么评：三把尺子 + 留出集逐条解剖

模型答得好不好，不能只看「训练集全对」。
本脚本用三把尺子量同一个模型（读取 问答模型28.json，不重训）：

  尺子 1  整句命中率 exact match：答案词序列一模一样才算对（最严）
  尺子 2  词级重合：按位置比，对上了几个词（松一点，看「答对了几成」）
  尺子 3  首词命中：答案第一个词对不对（最松，看「方向对不对」）

然后逐条解剖 10 条留出题：错的 6 条错在哪、为什么错。
最后放两个「笨基线」对比：瞎猜、永远答训练集最高频的那句。

运行：python day28_eval.py
"""
import os
from collections import Counter

import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=76):
    print(ch * n)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.load_params(CKPT)
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")

tr_res = L.answer_all(tr_pairs, space, P)
te_res = L.answer_all(te_pairs, space, P)

# ============================================================
line()
print("一、尺子 1：整句命中率（exact match）")
line()
print()
print("  %-6s %-16s %-6s %-10s %s" % ("集合", "条数", "答对", "命中率", "说明"))
print("  " + "-" * 64)
for name, res in (("训练集", tr_res), ("留出集", te_res)):
    ok = sum(r["exact"] for r in res)
    print("  %-6s %-16d %-6d %-10s %s"
          % (name, len(res), ok, "%.1f%%" % (100.0 * ok / len(res)),
             "背过的题" if name == "训练集" else "没见过的问法"))
print()
print("  口径：模型吐出的词序列必须和标准答案逐词相同、且不多不少，才算 1 条对。")
print("        多吐一个词、少一个词、换一个同义词，全部算错。")
print()

# ============================================================
line()
print("二、尺子 2 & 3：词级重合、首词命中")
line()
print()
for name, res in (("训练集", tr_res), ("留出集", te_res)):
    hit = sum(r["hit"] for r in res)
    gold = sum(r["n_gold"] for r in res)
    pred = sum(r["n_pred"] for r in res)
    first = sum(1 for r in res if r["pred"] and r["pred"][0] == r["gold"][0])
    print("  【%s】%d 条" % (name, len(res)))
    print("    词级重合：%d / %d = %.1f%%（预测词总数 %d）" % (hit, gold, 100.0 * hit / gold, pred))
    print("    首词命中：%d / %d = %.1f%%" % (first, len(res), 100.0 * first / len(res)))
print()
print("  三个尺子的关系：首词命中 ≥ 整句命中，词级重合看「答对几成」。")
print("  实战里「答错一个字」和「答非所问」是两回事，所以要三把尺子一起看。")
print()

# ============================================================
line()
print("三、留出集逐条解剖：10 条里对了 4 条，错的 6 条错在哪")
line()
print()
print("  %-5s %-14s %-22s %-24s %-5s %-5s" % ("编号", "问题", "标准答案", "模型答案", "整句", "首词"))
print("  " + "-" * 84)
for r in te_res:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    f_ok = "对" if (r["pred"] and r["pred"][0] == r["gold"][0]) else "错"
    print("  %-5s %-14s %-22s %-24s %-5s %-5s"
          % (r["id"], "".join(r["q"]), " ".join(r["gold"]), ans,
             "对" if r["exact"] else "错", f_ok))
print()

# 错误分类（人工归因，脚本按真实结果打印）
wrong = [r for r in te_res if not r["exact"]]
print("  错的 %d 条，按症状分三类：" % len(wrong))
print("    ① 多吐词（答案前半对，尾巴重复或接歪）：E02 多一个「自提点」、E04 多一个「补发」")
print("    ② 搬错答案（题目里某个词触发了另一条背过的题）：")
print("       E06 土豆多少钱一斤 → 番茄五元一斤（被「多少钱一斤」带去了番茄那题）")
print("       E08 能取消订单吗   → 截单前可以改地址（被「订单」带去了改地址那题）")
print("       E10 有运费吗       → 放冰箱两天内吃完（完全跑偏）")
print("    ③ 半对半错（开头对，后面串到别的题）：E09 你好请问 → 你好请问有团长电话电话")
print()
print("  共同点：它们不是「想错了」，是「训练集里没有完全一样的题，就把最近的那题搬过来」。")
print()

# ============================================================
line()
print("四、两个笨基线：瞎猜、永远答最高频那句")
line()
print()
ans_cnt = Counter(tuple(p["a"]) for p in tr_pairs)
top_ans, top_n = ans_cnt.most_common(1)[0]
print("  训练集 44 条里，重复最多的答案是「%s」，出现 %d 次。" % (" ".join(top_ans), top_n))
base_ok = sum(1 for p in te_pairs if list(top_ans) == p["a"])
print("  拿它去答 10 条留出题，整句命中 %d / 10。" % base_ok)
print("  蒙中的那 1 条是 E05「苹果烂了怎么办」—— 它的标准答案碰巧就是这句；")
print("  其余 9 条留出题的答案都和它不同，所以「背一句万能话术」只能拿 10%%。")
print()
print("  %-28s %-10s %-10s %s" % ("做法", "训练集命中", "留出集命中", "说明"))
print("  " + "-" * 66)
print("  %-28s %-10s %-10s %s" % ("瞎猜（132 个出口乱抽）", "≈0%", "≈0%", "每个词都蒙"))
print("  %-28s %-10s %-10s %s" % ("永远答最高频那句", "%.1f%%" % (100.0 * top_n / len(tr_pairs)), "%.0f%%" % (100.0 * base_ok / len(te_pairs)), "背万能话术"))
print("  %-28s %-10s %-10s %s" % ("本课问答模型", "%.1f%%" % (100.0 * sum(r["exact"] for r in tr_res) / len(tr_res)),
                                 "%.1f%%" % (100.0 * sum(r["exact"] for r in te_res) / len(te_res)), "背了 44 条题"))
print()

# ============================================================
line()
print("五、过拟合体检：参数和语料的比例")
line()
print()
n_param = L.count_params(P)
print("  可训练参数：%d 个（block 3152 + 词表头 2244）" % n_param)
print("  训练问答：44 条（拆成 237 道答案填空题）")
print("  参数 / 问答条数 = %.1f 倍；参数 / 填空题 = %.1f 倍"
      % (n_param / len(tr_pairs), n_param / len(Q.samples())))
print()
print("  第 26 课 3186 个参数对 40 条语料（80 倍）就已经过拟合；")
print("  本课参数更多（%d）、语料更少（44 条），所以训练集 %.1f%% vs 留出集 %.1f%% 的落差是必然的。"
      % (n_param, 100.0 * sum(r["exact"] for r in tr_res) / len(tr_res),
         100.0 * sum(r["exact"] for r in te_res) / len(te_res)))
print("  治法不是调参，是加语料（第 12 节的曲线会实测）。")
