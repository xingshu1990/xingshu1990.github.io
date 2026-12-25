# -*- coding: utf-8 -*-
"""
day28_report.py —— 把本课所有关键数字汇总成一份实验报告

生成：code/问答助手报告.md（约 70 行）
内容包括：
  一、配置（语料 / 词表 / 参数 / 训练超参）
  二、训练结果（损失、PPL、整句命中）
  三、留出集逐条结果
  四、模板一致性实验
  五、推理策略对比
  六、结论（6 条）

运行：python day28_report.py   （读取 问答模型28.json，约 10 秒）
"""
import math
import os

import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")
OUT = os.path.join(HERE, "问答助手报告.md")


def pct(a, b):
    return "%.1f%%" % (100.0 * a / b)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.load_params(CKPT)
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")
tr_res = L.answer_all(tr_pairs, space, P)
te_res = L.answer_all(te_pairs, space, P)

n_param = L.count_params(P)
rows_tr = Q.samples(tr_pairs)
rows_te = Q.samples(te_pairs)
tr_loss, tr_ppl = L.eval_rows(rows_tr, space, P)
te_loss, te_ppl = L.eval_rows(rows_te, space, P)

tr_ok = sum(r["exact"] for r in tr_res)
te_ok = sum(r["exact"] for r in te_res)
te_first = sum(1 for r in te_res if r["pred"] and r["pred"][0] == r["gold"][0])
te_hit = sum(r["hit"] for r in te_res)
te_gold = sum(r["n_gold"] for r in te_res)

# 模板实验
tpl_rows = []
for key, name in (("qa", "标准 <Q> 问题 <A>"), ("no_Q", "少 <Q>"), ("no_A", "少 <A>"),
                  ("swap", "<Q> <A> 写反"), ("rev", "问题倒序")):
    a = sum(r["exact"] for r in L.answer_all(tr_pairs, space, P, template=key))
    b = sum(r["exact"] for r in L.answer_all(te_pairs, space, P, template=key))
    tpl_rows.append((key, name, a, b))

# 推理策略
strat_rows = []
for name, kw in (("贪心", dict(strategy="greedy")),
                 ("温度 0.5", dict(strategy="temp", temp=0.5)),
                 ("温度 1.0", dict(strategy="temp", temp=1.0)),
                 ("温度 1.5", dict(strategy="temp", temp=1.5)),
                 ("温度 1.0 + top-k=5", dict(strategy="temp", temp=1.0, k=5))):
    ok = 0
    for p in te_pairs:
        if L.generate_answer(p["q"], space, P, **kw) == p["a"]:
            ok += 1
    strat_rows.append((name, ok))

lines = []
lines.append("# 问答助手实验报告（第 28 课）")
lines.append("")
lines.append("## 一、配置")
lines.append("")
lines.append("- 问答语料：%d 条 = 训练 %d + 留出 %d" % (len(pairs), len(tr_pairs), len(te_pairs)))
lines.append("- 词表：%d 个出口（%d 个真词 + `<Q>` `<A>` `<EOS>`）" % (len(words), len(words) - 3))
lines.append("- 训练填空题：%d 道（只给答案部分出题）" % len(rows_tr))
lines.append("- 留出填空题：%d 道" % len(rows_te))
lines.append("- 可训练参数：%d 个（block 3152 + 词表头 %d）" % (n_param, L.V * L.DIM + L.V))
lines.append("- 超参：学习率 0.05，80 轮，梯度裁剪 5.0，种子 %d，贪心解码" % L.SEED)
lines.append("")
lines.append("## 二、训练与评估")
lines.append("")
lines.append("| 指标 | 训练集 | 留出集 |")
lines.append("|---|---|---|")
lines.append("| 整句命中率 | %d/%d = %s | %d/%d = %s |" % (tr_ok, len(tr_res), pct(tr_ok, len(tr_res)),
                                                    te_ok, len(te_res), pct(te_ok, len(te_res))))
lines.append("| 首词命中率 | %d/%d = %s | %d/%d = %s |" % (
    sum(1 for r in tr_res if r["pred"] and r["pred"][0] == r["gold"][0]), len(tr_res),
    pct(sum(1 for r in tr_res if r["pred"] and r["pred"][0] == r["gold"][0]), len(tr_res)),
    te_first, len(te_res), pct(te_first, len(te_res))))
lines.append("| 词级重合 | %s | %d/%d = %s |" % (
    pct(sum(r["hit"] for r in tr_res), sum(r["n_gold"] for r in tr_res)),
    te_hit, te_gold, pct(te_hit, te_gold)))
lines.append("| 平均损失 | %.4f | %.4f |" % (tr_loss, te_loss))
lines.append("| 困惑度 PPL | %.2f | %.2f |" % (tr_ppl, te_ppl))
lines.append("")
lines.append("瞎猜基线：损失 ln(%d)=%.4f，PPL=%d。" % (L.V, math.log(L.V), L.V))
lines.append("")
lines.append("## 三、留出集逐条")
lines.append("")
lines.append("| 编号 | 问题 | 标准答案 | 模型答案 | 整句 |")
lines.append("|---|---|---|---|---|")
for r in te_res:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    lines.append("| %s | %s | %s | %s | %s |" % (r["id"], " ".join(r["q"]), " ".join(r["gold"]),
                                              ans, "对" if r["exact"] else "错"))
lines.append("")
lines.append("## 四、模板一致性（同一个模型，只换喂法）")
lines.append("")
lines.append("| 模板 | 训练集 | 留出集 |")
lines.append("|---|---|---|")
for key, name, a, b in tpl_rows:
    lines.append("| %s（%s） | %d/44 | %d/10 |" % (key, name, a, b))
lines.append("")
lines.append("## 五、推理策略")
lines.append("")
lines.append("| 策略 | 留出集整句命中 |")
lines.append("|---|---|")
for name, ok in strat_rows:
    lines.append("| %s | %d/10 |" % (name, ok))
lines.append("")
lines.append("## 六、结论")
lines.append("")
lines.append("1. 模型结构一行没改，只换词表（105→132）和题目格式（只猜答案），就能从「续写」变成「答题」。")
lines.append("2. 训练集 %s vs 留出集 %s：%d 个参数对 %d 条语料，模型主要是背下了训练问答。" % (
    pct(tr_ok, len(tr_res)), pct(te_ok, len(te_res)), n_param, len(tr_pairs)))
lines.append("3. 模板是模型输入的一部分：标准模板训练集 %d/44，少一个 <Q> 只剩 %d/44。" % (
    tpl_rows[0][2], tpl_rows[1][2]))
lines.append("4. 答题要用确定性解码：贪心 %d/10 最高，温度 1.5 只剩 %d/10。" % (
    strat_rows[0][1], strat_rows[3][1]))
lines.append("5. PPL 低不等于答得准：留出集 PPL %.2f，整句命中 %s；汇报必须用留出集整句命中。" % (
    te_ppl, pct(te_ok, len(te_res))))
lines.append("6. 想提高留出集表现，最有效的办法是加语料：对照实验（30 轮）里语料 8→44 条，留出集命中 1/10→3/10；正题 80 轮是 4/10。")
lines.append("")
lines.append("—— 生成时间：2026-12-15，脚本 day28_report.py")
open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
print("已写入 %s（%d 行 / %d 字符）" % (OUT, len(lines), len("\n".join(lines))))
