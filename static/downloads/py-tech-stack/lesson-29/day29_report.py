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
