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
