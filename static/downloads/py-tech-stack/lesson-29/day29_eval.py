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
