# -*- coding: utf-8 -*-
"""
day30_tune.py —— 第 30 课的四个对照实验：旋钮拧一下，结果差多少

实验 1：约束解码 开 / 关 × 采样温度（留出集 12 轮）
        看 JSON 合法率、工具选对率、端到端命中率怎么变。
实验 2：历史记法 last1 / full / answer_only / no_history（留出集）
        看「工具记录到底要不要留在历史里」「要不要全带」。
实验 3：最终回答三种给法 result（结果直出）/ grounded（接地复述）/ free（自由复述）
        看小模型复述工具结果到底稳不稳。
实验 4：热启动（第 29 课存档出发）vs 从头训（本课正式做法），各 120 轮
        看「老模型背答案的惯性」是不是拖后腿。

运行：python day30_tune.py   （约 2 分钟，其中实验 4 要重新训一个 120 轮的对照模型）
"""
import os
import time

import day30_data as D
import day30_lm as L
import day30_agent as A

space = D.build_space()
P = L.load_params(L.CKPT30)

print("=" * 74)
print("实验 1：约束解码 开/关 × 温度（留出集 12 轮 = 11 轮工具 + 1 轮直接答）")
print("=" * 74)
print("  %-10s %-8s %-10s %-10s %-10s %-10s" % ("解码", "策略", "JSON合法", "工具选对", "模式对", "端到端"))
print("  " + "-" * 64)
for label, cons in (("自由生成", False), ("约束解码", True)):
    for sname, strat, temp in (("贪心", "greedy", 1.0), ("T=0.5", "temp", 0.5),
                               ("T=1.0", "temp", 1.0), ("T=1.5", "temp", 1.5)):
        recs, sm = A.eval_split("test", space, P, constrained=cons, strategy=strat,
                                temp=temp, history_mode="last1")
        print("  %-10s %-8s %-10s %-10s %-10s %-10s"
              % (label, sname,
                 "%d/%d" % (sm["json_ok"], sm["n_tool"]),
                 "%d/%d" % (sm["tool_ok"], sm["n_tool"]),
                 "%d/%d" % (sm["mode_ok"], sm["n_all"]),
                 "%d/%d" % (sm["e2e_ok"], sm["n_all"])))
print()
print("  自由生成在 T=1.5 时 JSON 合法率：", end="")
recs, sm = A.eval_split("test", space, P, constrained=False, strategy="temp", temp=1.5, history_mode="last1")
print("%d/%d" % (sm["json_ok"], sm["n_tool"]))
bad = [r for r in recs if r["mode"] == "tool" and not r["json_ok"]]
for r in bad[:2]:
    print("    例：%s 第%d轮「%s」→ %s" % (r["sid"], r["turn"], " ".join(r["q"]), r["raw"][:70]))
print()

print("=" * 74)
print("实验 2：历史记法（留出集 12 轮，约束解码 + 贪心）")
print("=" * 74)
print("  %-12s %-9s %-9s %-9s %-9s %s" % ("历史记法", "模式对", "工具对", "端到端", "首轮前缀", "第2轮前缀"))
print("  " + "-" * 68)
for hm in ("last1", "full", "answer_only", "no_history"):
    recs, sm = A.eval_split("test", space, P, constrained=True, history_mode=hm)
    p1 = [r["prefix_len"] for r in recs if r["turn"] == 1]
    p2 = [r["prefix_len"] for r in recs if r["turn"] == 2]
    print("  %-12s %-9s %-9s %-9s %-9s %s"
          % (hm, "%d/%d" % (sm["mode_ok"], sm["n_all"]),
             "%d/%d" % (sm["tool_ok"], sm["n_tool"]),
             "%d/%d" % (sm["e2e_ok"], sm["n_all"]),
             "%d" % (sum(p1) / len(p1)), "%d" % (sum(p2) / len(p2))))
print()
print("  逐轮看 last1 vs full（留出集）：")
for hm in ("last1", "full"):
    recs, _ = A.eval_split("test", space, P, constrained=True, history_mode=hm)
    marks = []
    for r in recs:
        marks.append("%s%d%s" % (r["sid"][-1], r["turn"], "✓" if r["exact"] else "✗"))
    print("    %-6s %s" % (hm, " ".join(marks)))
print()

print("=" * 74)
print("实验 3：最终回答三种给法（留出集 + 训练集，约束解码 + 贪心 + last1）")
print("=" * 74)
print("  %-10s %-16s %-16s %s" % ("给法", "留出端到端", "训练端到端", "复述与工具结果逐字相同的轮数"))
print("  " + "-" * 68)
for am in ("result", "grounded", "free"):
    out = []
    for split in ("test", "train"):
        recs, sm = A.eval_split(split, space, P, constrained=True, history_mode="last1",
                                answer_mode=am)
        tool_recs = [r for r in recs if r["mode"] == "tool" and r["exec_ok"]]
        copy_ok = sum(1 for r in tool_recs if r["answer"] == r["result"]["tokens"])
        out.append((split, sm, copy_ok, len(tool_recs)))
    print("  %-10s %-16s %-16s 留出 %d/%d ｜ 训练 %d/%d"
          % (am, "%d/%d" % (out[0][1]["e2e_ok"], out[0][1]["n_all"]),
             "%d/%d" % (out[1][1]["e2e_ok"], out[1][1]["n_all"]),
             out[0][2], out[0][3], out[1][2], out[1][3]))
print()

print("=" * 74)
print("实验 4：热启动（第 29 课存档）vs 从头训，各 120 轮 lr=0.05（ans_repeat=2, last1）")
print("=" * 74)
rows = D.samples(ans_repeat=2, hist="last1")
t0 = time.time()
Pw = L.make_params(warm=True)
loss_w0, _ = L.eval_rows(rows, space, Pw)
print("  热启动起点：损失 %.4f（第 29 课权重已经会答旧题）" % loss_w0)
for c in range(4):
    Pw, hist = L.train_rows(rows, space, Pw, epochs=30, lr=0.05)
print("  热启动 120 轮后：损失 %.4f（耗时 %.0f 秒）" % (hist[-1], time.time() - t0))
for split in ("train", "test"):
    rw, smw = A.eval_split(split, space, Pw, constrained=True, history_mode="last1")
    rc, smc = A.eval_split(split, space, P, constrained=True, history_mode="last1")
    print("  %-5s  热启动：模式 %d/%d 工具 %d/%d 端到端 %d/%d  ｜  从头训（最终 300 轮）：模式 %d/%d 工具 %d/%d 端到端 %d/%d"
          % (split, smw["mode_ok"], smw["n_all"], smw["tool_ok"], smw["n_tool"],
             smw["e2e_ok"], smw["n_all"],
             smc["mode_ok"], smc["n_all"], smc["tool_ok"], smc["n_tool"],
             smc["e2e_ok"], smc["n_all"]))
print()
print("  热启动模型在留出集上的错误明细（前 4 条）：")
rw, _ = A.eval_split("test", space, Pw, constrained=True, history_mode="last1")
n = 0
for r in rw:
    if not r["exact"] and n < 4:
        n += 1
        print("    ✗ %s 第%d轮「%s」→ %s %s ｜ 答「%s」"
              % (r["sid"], r["turn"], " ".join(r["q"]), r["mode"], r["raw"] or "",
                 " ".join(r["answer"])))
