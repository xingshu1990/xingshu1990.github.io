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
