# -*- coding: utf-8 -*-
"""
day28_check.py —— 本课自检清单（30 项）：数字、公式、代码、结论逐条核对

为什么要有这个脚本？
  课文里的每个数字都是实跑出来的，但改一行代码、换一个种子，数字就会变。
  这个脚本把课文里的关键断言全部写成「自动检查」：
  对不上就报 FAIL，全部对得上才打印「30 项全通过」。

运行：python day28_check.py
"""
import copy
import math
import os

import day24_data as A24
import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")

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


def line(ch="=", n=76):
    print(ch * n)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.load_params(CKPT)
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")
st = Q.stats()

# ============================================================
line()
print("一、语料与词表（10 项）")
line()
check("语料 54 条 = 训练 44 + 留出 10", st["n_all"] == 54 and st["n_train"] == 44 and st["n_test"] == 10,
      "%d / %d / %d" % (st["n_all"], st["n_train"], st["n_test"]))
check("词表 132 个 = 3 特殊 + 129 真词", st["n_vocab"] == 132 and st["n_word"] == 129,
      "%d = 3 + %d" % (st["n_vocab"], st["n_word"]))
check("特殊符号齐全", all(t in idx for t in ("<Q>", "<A>", "<EOS>")))
check("训练/留出无重复问答", not ({tuple(p["q"]) + tuple(p["a"]) for p in tr_pairs} &
                                   {tuple(p["q"]) + tuple(p["a"]) for p in te_pairs}))
check("留出集问句的词都在词表里", all(w in idx for p in te_pairs for w in p["q"]))
check("掩码样本 237 道", len(Q.samples(mask_question=True)) == 237)
check("全序列样本 421 道", len(Q.samples(mask_question=False)) == 421)
check("词向量 132 个 × 16 维", len(space) == 132 and all(len(v) == 16 for v in space.values()))
base, _v, _c = A24.load_space()
check("老词向量原样复用第 24 课", all(space[w] == list(base[w]) for w in words if w in base),
      "老词 %d 个" % sum(1 for w in words if w in base))
check("新词向量非零", all(any(abs(x) > 1e-9 for x in space[w]) for w in words if w not in base),
      "新词 %d 个" % sum(1 for w in words if w not in base and w not in Q.SPECIAL))

# ============================================================
line()
print("二、模型与反向（8 项）")
line()
check("参数 5396 = block 3152 + 词表头 2244", L.count_params(P) == 5396,
      "%d" % L.count_params(P))
probs, loss, cache = L.forward(Q.encode_question(["退款", "多久", "到账"]), space, P, idx["三个"])
check("前向输出 132 个概率", len(probs) == 132)
check("概率总和 = 1", abs(sum(probs) - 1.0) < 1e-9, "%.12f" % sum(probs))
P0 = L.make_params()
check("随机初始损失 5.6113", abs(sum(L.forward(pref, space, P0, tgt)[1]
                                      for pref, tgt in Q.samples()) / 237 - 5.6113) < 1e-3)
G = L.backward(cache, P)
check("dlogits 132 位之和 = 0", abs(sum(G["bg"])) < 1e-9, "%.2e" % sum(G["bg"]))

# 梯度校验（只挑 Wg 和 Wq 各一格，够快）
eps = 1e-5
worst = 0.0
for key, i, j in (("Wg", 5, 12), ("Wq", 5, 9), ("bg", 5, None)):
    P1 = copy.deepcopy(P)
    P2 = copy.deepcopy(P)
    if j is None:
        P1[key][i] += eps
        P2[key][i] -= eps
        ana = G[key][i]
    else:
        P1[key][i][j] += eps
        P2[key][i][j] -= eps
        ana = G[key][i][j]
    _, l1, _ = L.forward(Q.encode_question(["退款", "多久", "到账"]), space, P1, idx["三个"])
    _, l2, _ = L.forward(Q.encode_question(["退款", "多久", "到账"]), space, P2, idx["三个"])
    num = (l1 - l2) / (2 * eps)
    worst = max(worst, abs(ana - num) / max(1e-12, abs(ana) + abs(num)))
check("中心差分最大相对误差 < 1e-6", worst < 1e-6, "%.2e" % worst)
check("存档 12 个键", len(P) == 12, "%d" % len(P))
check("存档读回一致", all(P[k] == L.load_params(CKPT)[k] for k in P))

# ============================================================
line()
print("三、评估结果（8 项）")
line()
tr_res = L.answer_all(tr_pairs, space, P)
te_res = L.answer_all(te_pairs, space, P)
tr_ok = sum(r["exact"] for r in tr_res)
te_ok = sum(r["exact"] for r in te_res)
check("训练集整句命中 42/44", tr_ok == 42, "%d/44 = %.1f%%" % (tr_ok, 100.0 * tr_ok / 44))
check("留出集整句命中 4/10", te_ok == 4, "%d/10 = %.1f%%" % (te_ok, 100.0 * te_ok / 10))
_, tr_ppl = L.eval_rows(Q.samples(tr_pairs), space, P)
_, te_ppl = L.eval_rows(Q.samples(te_pairs), space, P)
check("训练集 PPL 1.06", abs(tr_ppl - 1.06) < 0.01, "%.4f" % tr_ppl)
check("留出集 PPL 2.43", abs(te_ppl - 2.43) < 0.01, "%.4f" % te_ppl)
first = sum(1 for r in te_res if r["pred"] and r["pred"][0] == r["gold"][0])
check("留出集首词命中 8/10", first == 8, "%d/10" % first)
hit = sum(r["hit"] for r in te_res)
gold = sum(r["n_gold"] for r in te_res)
check("留出集词级重合 29/43", hit == 29 and gold == 43, "%d/%d" % (hit, gold))
check("E02 词级 4/4 但整句错",
      any(r["id"] == "E02" and r["hit"] == 4 and r["n_gold"] == 4 and not r["exact"] for r in te_res))
check("E05 苹果烂了怎么办答对",
      any(r["id"] == "E05" and r["exact"] for r in te_res))

# ============================================================
line()
print("四、模板与策略（9 项）")
line()
for key, want_tr, want_te in (("qa", 42, 4), ("no_Q", 5, 3), ("no_A", 4, 2),
                              ("swap", 22, 4), ("rev", 26, 2)):
    a = sum(r["exact"] for r in L.answer_all(tr_pairs, space, P, template=key))
    b = sum(r["exact"] for r in L.answer_all(te_pairs, space, P, template=key))
    check("模板 %-5s 训练 %2d / 留出 %d" % (key, want_tr, want_te), a == want_tr and b == want_te,
          "实得 %d / %d" % (a, b))
for name, kw, want in (("贪心", dict(strategy="greedy"), 4),
                       ("T=1.0", dict(strategy="temp", temp=1.0), 2),
                       ("T=1.5", dict(strategy="temp", temp=1.5), 1)):
    ok = sum(1 for p in te_pairs if L.generate_answer(p["q"], space, P, **kw) == p["a"])
    check("策略 %-5s 留出 %d/10" % (name, want), ok == want, "%d/10" % ok)
ans1 = L.generate_answer(["退款", "多久", "到账"], space, P)
ans2 = L.generate_answer(["退款", "多久", "到账"], space, P)
check("贪心两次输出完全一致", ans1 == ans2 and ans1 == ["三个", "工作日", "内", "原路", "退回"],
      " ".join(ans1))

# ============================================================
line()
print("五、报错与静默坑（6 项）")
line()
# 坑 1 掩码写反
rows_bad = []
for p in tr_pairs:
    full = [Q.Q_TOK] + p["q"] + [Q.A_TOK] + p["a"] + [Q.EOS]
    for t in range(1, len(p["q"]) + 2):
        rows_bad.append((full[:t], idx[full[t]]))
check("掩码写反样本 184 道", len(rows_bad) == 184)
# 坑 4 KeyError
try:
    idx["发票"]
    keyerr = False
except KeyError:
    keyerr = True
check("idx['发票'] 抛 KeyError", keyerr)
# 坑 2 断链
seq = Q.encode_question(["退钱", "几天", "到账"])
out = []
for _ in range(3):
    pr, _, _ = L.forward(seq, space, P)
    c = max(range(L.V), key=lambda c: pr[c])
    out.append(inv[c])
check("断链版复读同一个词 3 遍", len(set(out)) == 1, " ".join(out))
# 坑 4 forward 静默跳过 OOV
a = L.generate_answer(["退钱", "几天", "到账", "发票"], space, P)
b = L.generate_answer(["退钱", "几天", "到账"], space, P)
check("OOV 词被静默忽略（答案不变）", a == b)
# 坑 3 不停笔
check("留出集标准答案长度 3~7", all(3 <= len(p["a"]) <= 7 for p in te_pairs))
# 坑 6/7 口径
check("参数/语料 = 122.6 倍", abs(L.count_params(P) / len(tr_pairs) - 122.636) < 0.05,
      "%.1f" % (L.count_params(P) / len(tr_pairs)))

line()
print("结果：%d / %d 项通过" % (passed, total))
line()
