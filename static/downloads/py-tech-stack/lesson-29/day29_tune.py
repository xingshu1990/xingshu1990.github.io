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
