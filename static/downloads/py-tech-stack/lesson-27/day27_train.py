# -*- coding: utf-8 -*-
"""
day27_train.py —— 正题：把「猜下一个词」的语言模型训出来

第 26 课的模型只会判「好评 / 差评」；
本课换了词表头（105 个出口），用 81 条留言拆出的 366 道填空题训练 30 轮。

这一节看五件事：
  一、训练过程：损失和困惑度怎么降
  二、参数真的变了吗（重点看新加的词表头 Wg）
  三、训练完之后，模型怎么猜「下一个词」（看真实概率分布）
  四、困惑度横向对比：瞎猜 / 一元 / 二元 / Transformer
  五、把 4937 个参数存成存档（checkpoint），后面的脚本直接读档

注意：训练一次约 33 秒（366 道题 × 30 轮 = 10980 次前向 + 反向）。
      所以本脚本跑完会把参数写进 code/语言模型27.json，其它脚本不再重训。

运行：python day27_train.py
"""
import math
import os
import time

import day24_data as A
import day25_data as T
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")


def line(ch="=", n=76):
    print(ch * n)


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
rows = D.samples()
st = D.stats()

# ============================================================
line()
print("一、训练：366 道填空题，每道题「前向 → 反向 → 挪一步」")
line()
print()
print("  语料：%d 条留言 / %d 个词 / 平均每条 %.2f 词" % (st["n_sent"], st["n_tok"], st["avg_len"]))
print("  出口：105 个（103 个真词 + <BOS> + <EOS>）")
print("  填空题：%d 道 = %d 个词 + %d 个 <EOS>" % (len(rows), st["n_tok"], st["n_sent"]))
print("  参数：block %d + 词表头 %d（105×16 + 105）= %d 个"
      % (T.count_params(L.make_params()), L.V * L.DIM + L.V, L.count_params(L.make_params())))
print("  超参：学习率 0.05，30 轮，梯度裁剪 5.0，种子 %d" % L.SEED)
print()
t0 = time.time()
P0 = L.make_params()
init_loss = sum(L.forward_lm(pref, space, P0, tgt)[1] for pref, tgt in rows) / len(rows)
print("  训练前（随机权重）366 道题平均损失 %.4f，困惑度 %.2f" % (init_loss, math.exp(init_loss)))
print("  对照：闭眼瞎猜的损失是 ln(105)=%.4f（困惑度 105）；随机权重比瞎猜还差，" % math.log(105))
print("        因为它的概率乱偏，正确答案经常被分到很小的概率上。")
print()
P, hist = L.train_lm(rows, space, epochs=30, lr=0.05, verbose=True)
print()
print("  损失从 %.4f 降到 %.4f，降了 %.1f%%（本次耗时 %.1f 秒）"
      % (hist[0], hist[-1], 100.0 * (1 - hist[-1] / hist[0]), time.time() - t0))
print("  困惑度从 %.2f 降到 %.2f（exp(损失)）" % (math.exp(hist[0]), math.exp(hist[-1])))
print()
print("  损失曲线（每 3 轮一个点）：")
for i in range(0, len(hist), 3):
    bar = "#" * int(round(hist[i] * 8))
    print("    第 %2d 轮  %.4f  PPL %6.2f  %s" % (i + 1, hist[i], math.exp(hist[i]), bar))
print()
print("  注意：第 1 轮的 4.3980 是「边训边记」的平均，已经比初始的 %.4f 低了不少；" % init_loss)
print("  30 轮后降到 1.5233 —— 但这是**训练集**，它已经把 81 条留言背下来了。")
print()

# ============================================================
line()
print("二、参数真的变了：拿新加的词表头 Wg 和第 26 课的 block 对比")
line()
print()
P0 = L.make_params()
print("  Wg 是 105×16 的矩阵，看「退款」那一行前 6 个数（词表里 退款 的编号是 %d）：" % idx["退款"])
r = idx["退款"]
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
print("  bg（105 个底分）变化量 %.6f —— 它学到的就是「每个词有多常见」" % bgd)
top_bg = sorted(range(L.V), key=lambda c: -P["bg"][c])[:6]
print("  底分最高的 6 个出口：%s" % " / ".join("%s(%+.3f)" % (inv[c], P["bg"][c]) for c in top_bg))
print()

# ============================================================
line()
print("三、训练完之后，模型怎么猜「下一个词」")
line()
print()
for pref in (["退款"], ["团长"], ["价格"], ["番茄"]):
    p, _, _ = L.forward_lm(pref, space, P)
    order = sorted(range(L.V), key=lambda c: -p[c])
    h = entropy(p)
    acc = 0.0
    n90 = 0
    for c in order:
        acc += p[c]
        n90 += 1
        if acc >= 0.90:
            break
    print("  前缀「%s」：熵 %.4f，困惑度 %.2f，累加到 90%% 需要 %d 个词" % (" ".join(pref), h, math.exp(h), n90))
    print("    前 5 名：%s" % "  ".join("%s %.4f" % (inv[c], p[c]) for c in order[:5]))
print()
print("  读法：给「退款」，模型有 51.5% 的把握接「什么时候」、20.5% 接「没动静」；")
print("        给「价格」，它只在「实惠 50.7% / 便宜 39.5%」两个词之间摇摆。")
print("        这些概率不是查表查出来的，是 4937 个参数算出来的。")
print()

# ============================================================
line()
print("四、困惑度横向对比：瞎猜 / 一元 / 二元 / Transformer")
line()
print()
ppl_lm, ce_lm = L.ppl_lm(sents, space, P)
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp, _ = D.bigram_ppl()
print("  %-28s %-12s %s" % ("模型", "困惑度 PPL", "说明"))
print("  " + "-" * 70)
print("  %-28s %-12.4f %s" % ("瞎猜（105 个出口均分）", u, "什么都不会"))
print("  %-28s %-12.4f %s" % ("一元（只看词频）", up, "只知道「退款」很常见"))
print("  %-28s %-12.4f %s" % ("二元（只看前一个词）", bp, "只会背两词搭配"))
print("  %-28s %-12.4f %s" % ("Transformer 语言模型（本课）", ppl_lm, "4937 个参数，全参数训练"))
print()
print("  比二元降低 %.1f%%，比一元降低 %.1f%%，比瞎猜降低 %.1f%%"
      % (100 * (1 - ppl_lm / bp), 100 * (1 - ppl_lm / up), 100 * (1 - ppl_lm / u)))
print()
print("  但别高兴太早：这是**训练集**上的分数。模型 4937 个参数对 366 道题，")
print("  参数 / 题目 = %.1f 倍，它把 81 条留言几乎背下来了（下一页专门讲这个坑）。"
      % (L.count_params(P) / len(rows)))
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
print("  后面 day27_sample.py / day27_ppl.py / day27_tune.py 都直接 load_params，")
print("  不再重新训练 —— 真实项目里这也是标准做法：训练和推理分开。")
