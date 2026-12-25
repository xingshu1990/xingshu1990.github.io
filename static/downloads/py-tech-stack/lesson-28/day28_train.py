# -*- coding: utf-8 -*-
"""
day28_train.py —— 正题：把「一问一答」的小助手训出来

第 27 课：366 道「前缀 → 下一个词」的填空题，整句续写，30 轮，33 秒。
本课    ：237 道「答案部分」的填空题（问题只当前缀，不出题），80 轮。

这一节看五件事：
  一、训练过程：损失和困惑度怎么降
  二、参数真的变了吗（看新词表头 Wg 和底分 bg）
  三、训练完之后，模型怎么答问题（训练题 + 留出题）
  四、困惑度对比：随机权重 / 训练后（训练集、留出集）
  五、存成存档 问答模型28.json，后面脚本直接读档，不再重训

注意：训练一次约 3 分钟（237 道题 × 80 轮 = 18960 次前向 + 反向）。
      所以本脚本跑完会把参数写进 code/问答模型28.json，其它脚本不再重训。

运行：python day28_train.py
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


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
rows = Q.samples()                    # 默认 mask_question=True：只给答案出题
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")
st = Q.stats()

# ============================================================
line()
print("一、训练：237 道答案填空题，每道题「前向 → 反向 → 挪一步」")
line()
print()
print("  问答语料：%d 条 = 训练 %d + 留出 %d" % (st["n_all"], st["n_train"], st["n_test"]))
print("  词表：%d 个出口（%d 个真词 + <Q> <A> <EOS>）" % (st["n_vocab"], st["n_word"]))
print("  填空题：%d 道（每条问答只给「答案词 + <EOS>」出题，问题不出题）" % len(rows))
P0 = L.make_params()
print("  参数：block 3152 + 词表头 %d（%d×%d + %d）= %d 个"
      % (L.V * L.DIM + L.V, L.V, L.DIM, L.V, L.count_params(P0)))
print("  超参：学习率 0.05，80 轮，梯度裁剪 5.0，种子 %d" % L.SEED)
print()
init_loss = sum(L.forward(pref, space, P0, tgt)[1] for pref, tgt in rows) / len(rows)
print("  训练前（随机权重）237 道题平均损失 %.4f，困惑度 %.2f" % (init_loss, math.exp(init_loss)))
print("  对照：闭眼瞎猜的损失是 ln(%d)=%.4f（困惑度 %d）" % (L.V, math.log(L.V), L.V))
print()
t0 = time.time()
P, hist = L.train_qa(rows, space, epochs=80, lr=0.05, verbose=True)
print()
print("  损失从 %.4f 降到 %.4f，降了 %.1f%%（本次耗时 %.1f 秒）"
      % (hist[0], hist[-1], 100.0 * (1 - hist[-1] / hist[0]), time.time() - t0))
print("  训练集困惑度从 %.2f 降到 %.2f（exp(损失)）" % (math.exp(hist[0]), math.exp(hist[-1])))
print()
print("  损失曲线（每 8 轮一个点）：")
for i in range(0, len(hist), 8):
    bar = "#" * int(round(hist[i] * 8))
    print("    第 %2d 轮  %.4f  PPL %6.2f  %s" % (i + 1, hist[i], math.exp(hist[i]), bar))
print()
print("  注意：第 1 轮的 %.4f 是「边训边记」的平均，已经比初始的 %.4f 低；"
      % (hist[0], init_loss))
print("  80 轮后训练集损失只剩 %.4f —— 44 条训练问答它基本背下来了。" % hist[-1])
print()

# ============================================================
line()
print("二、参数真的变了：看词表头 Wg 和 132 个底分 bg")
line()
print()
r = idx["三个"]
print("  Wg 里「三个」那一行（编号 %d）前 6 个数：" % r)
print("    训练前：%s" % ["%+.6f" % v for v in P0["Wg"][r][:6]])
print("    训练后：%s" % ["%+.6f" % v for v in P["Wg"][r][:6]])
print()
print("  %-6s %-14s %-14s %s" % ("参数", "变化量（长度）", "原始长度", "相对变化"))
print("  " + "-" * 58)
for k in ("Wg", "Wq", "Wk", "Wv", "Wo", "W1", "W2"):
    d = math.sqrt(sum((P[k][i][j] - P0[k][i][j]) ** 2
                      for i in range(len(P[k])) for j in range(len(P[k][0]))))
    base = math.sqrt(sum(v * v for row in P0[k] for v in row))
    print("  %-6s %-14.6f %-14.6f %.1f%%" % (k, d, base, 100.0 * d / base))
print()
bgd = math.sqrt(sum((P["bg"][i] - P0["bg"][i]) ** 2 for i in range(L.V)))
print("  bg（132 个底分）变化量 %.6f —— 它学到的就是「答案里哪些词最常当开头」" % bgd)
top_bg = sorted(range(L.V), key=lambda c: -P["bg"][c])[:6]
print("  底分最高的 6 个出口：%s" % " / ".join("%s(%+.3f)" % (inv[c], P["bg"][c]) for c in top_bg))
print()

# ============================================================
line()
print("三、训练完之后，模型怎么答问题")
line()
print()
print("  先答 4 条训练题（它背过的）：")
for p in tr_pairs[:4]:
    pred = L.generate_answer(p["q"], space, P)
    ok = "对" if Q.exact_match(pred, p["a"]) else "错"
    print("    [%s] %s？" % (ok, "".join(p["q"])))
    print("         标准：%s" % " ".join(p["a"]))
    print("         模型：%s" % " ".join(pred))
print()
print("  再答 10 条留出题（训练时一个字都没看过）：")
te_res = L.answer_all(te_pairs, space, P)
for r in te_res:
    ok = "对" if r["exact"] else "错"
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    print("    [%s] %s？" % (ok, "".join(r["q"])))
    print("         标准：%s" % " ".join(r["gold"]))
    print("         模型：%s" % ans)
print()
tr_res = L.answer_all(tr_pairs, space, P)
tr_ok = sum(r["exact"] for r in tr_res)
te_ok = sum(r["exact"] for r in te_res)
print("  训练集整句命中：%d / %d = %.1f%%" % (tr_ok, len(tr_res), 100.0 * tr_ok / len(tr_res)))
print("  留出集整句命中：%d / %d = %.1f%%" % (te_ok, len(te_res), 100.0 * te_ok / len(te_res)))
print()

# ============================================================
line()
print("四、困惑度对比：随机权重 / 训练后（训练集、留出集）")
line()
print()
tr_loss, tr_ppl = L.eval_rows(rows, space, P)
te_rows = Q.samples(te_pairs)
te_loss, te_ppl = L.eval_rows(te_rows, space, P)
print("  %-30s %-12s %-12s %s" % ("模型/数据", "平均损失", "困惑度 PPL", "说明"))
print("  " + "-" * 72)
print("  %-30s %-12.4f %-12.2f %s" % ("随机权重（训练集 237 题）", init_loss, math.exp(init_loss), "瞎猜"))
print("  %-30s %-12.4f %-12.2f %s" % ("训练后（训练集 237 题）", tr_loss, tr_ppl, "背下来了"))
print("  %-30s %-12.4f %-12.2f %s" % ("训练后（留出集 %d 题）" % len(te_rows), te_loss, te_ppl, "没见过"))
print("  %-30s %-12.4f %-12.2f %s" % ("闭眼瞎猜（%d 个出口）" % L.V, math.log(L.V), float(L.V), "基线"))
print()
print("  读法：训练集 PPL %.2f，留出集 PPL %.2f —— 都远低于瞎猜的 %d，"
      % (tr_ppl, te_ppl, L.V))
print("  但留出集是训练集的 %.1f 倍，而且整句命中从 %.1f%% 掉到 %.1f%%。"
      % (te_ppl / tr_ppl, 100.0 * tr_ok / len(tr_res), 100.0 * te_ok / len(te_res)))
print("  PPL 低只说明「正确词没被压到概率 0」，不代表整句答对；")
print("  10 条留出题错了 6 条：有的多吐一个词（自提点 自提点 / 补发 补发），")
print("  有的直接搬了另一题的答案（土豆多少钱一斤 → 番茄五元一斤）。")
print()

# ============================================================
line()
print("五、存档：训练一次，到处使用")
line()
print()
L.save_params(P, CKPT)
size = os.path.getsize(CKPT)
print("  参数已写入：%s（%d 字节）" % (os.path.basename(CKPT), size))
print("  读回来校验：%d 个键，Wg 形状 %d×%d，和训练完的完全一致：%s"
      % (len(P), len(P["Wg"]), len(P["Wg"][0]),
         all(P[k] == L.load_params(CKPT)[k] for k in P)))
print()
print("  后面 day28_eval.py / day28_prompt.py / day28_errors.py 都直接 load_params，")
print("  不再重新训练 —— 和第 27 课一样：训练和推理分开。")
