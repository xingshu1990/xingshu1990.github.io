# -*- coding: utf-8 -*-
"""
day29_handcalc.py —— 数学补课：多轮对话里的五个算式，全部手算 + 程序核对

  一、上下文有多长：token 数怎么数（一轮 = 问 + 答 + 3 个分隔符）
  二、一段对话的概率 = 每一轮概率连乘（= 每个词概率连乘）
  三、真实模型在 E02 上的连乘：逐 token 概率 → 整段概率 → 交叉熵 → PPL
  四、逐轮命中率 ≠ 整段命中率：3 轮各 80% 全对只有 0.8³ = 51.2%
  五、截断预算怎么算：80 token 砍到 32 要丢几轮；硬切会切出什么
  六、注意力的两两打分：token 数 ×10，计算量 ×100

所有手算都用 Fraction（精确分数），打印小数时再转 float，避免 0.1+0.2 的脏值。
运行：python day29_handcalc.py
"""
import math
from fractions import Fraction

import day29_dialog as D
import day29_context as C
import day29_lm as L


def line(ch="=", n=78):
    print(ch * n)


def frac_mul(xs):
    """一串小数（用字符串转 Fraction）精确相乘"""
    p = Fraction(1)
    for x in xs:
        p *= Fraction(str(x))
    return p


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(L.CKPT29)
te = D.split_sessions("test")

# ============================================================
line()
print("一、上下文 token 数怎么数")
line()
print()
print("  公式：一轮的 token 数 = 问题词数 + 答案词数 + 3（<Q> <A> <EOS>）")
print("        当前这一问的前缀 = 前面所有轮 + 问题词数 + 2（<Q> <A>）")
print()
s = te[0]
h = []
for t, turn in enumerate(s["turns"], 1):
    pref = D.encode_turn(h, turn["q"])
    print("  %s 第%d轮「%s」" % (s["id"], t, " ".join(turn["q"])))
    print("    问题 %d 词 + 答案 %d 词 + 3 = 本轮 %d token；前缀 = 历史 %d + 问题 %d + 2 = %d token"
          % (len(turn["q"]), len(turn["a"]), C.count_turn_tokens(C.Turn(turn["q"], turn["a"])),
             C.count_history_tokens(h), len(turn["q"]), len(pref)))
    h.append(C.Turn(turn["q"], turn["a"]))
print("  三段拼起来一共 %d token（= 前面三轮各自的本轮 token 之和）"
      % C.count_history_tokens(h))
print()

# ============================================================
line()
print("二、手算：一段 3 轮对话的概率 = 每一轮连乘")
line()
print()
# 假设每轮每个答案词的概率（数字好算）
probs = [[0.9, 0.8, 0.9], [0.8, 0.7], [0.9, 0.8]]
turn_ps = [frac_mul(ps) for ps in probs]
total = frac_mul([])
for tp in turn_ps:
    total *= tp
print("  假设第 1 轮 3 个词概率 0.9 / 0.8 / 0.9：0.9×0.8×0.9 = %s = %.6f"
      % (turn_ps[0], float(turn_ps[0])))
print("  假设第 2 轮 2 个词概率 0.8 / 0.7    ：0.8×0.7 = %s = %.6f"
      % (turn_ps[1], float(turn_ps[1])))
print("  假设第 3 轮 2 个词概率 0.9 / 0.8    ：0.9×0.8 = %s = %.6f"
      % (turn_ps[2], float(turn_ps[2])))
print("  整段全对概率 = 三轮相乘 = %s = %.7f" % (total, float(total)))
ce = -math.log(float(total))
print("  交叉熵 CE = −ln(%.7f) = %.6f" % (float(total), ce))
print("  困惑度 PPL = exp(CE) = %.4f（= 1 ÷ 几何平均每题概率）" % math.exp(ce))
print()
print("  对比：只算第 1 轮（单轮）是 %.6f；加上第 2、3 轮后只剩 %.6f，"
      % (float(turn_ps[0]), float(total)))
print("  多轮整段命中天然比单轮低 —— 所以评估必须分开报「逐轮」和「整段」。")
print()

# ============================================================
line()
print("三、真实模型在 E02 上的连乘（读取 多轮模型29.json）")
line()
print()
s = te[1]   # E02：3 轮全对
h = []
grand_ce = 0.0
grand_tokens = 0
for t, turn in enumerate(s["turns"], 1):
    base = D.encode_turn(h, turn["q"])
    target_seq = turn["a"] + [D.EOS]
    turn_ce = 0.0
    ps = []
    for k, tok in enumerate(target_seq):
        pref = base + target_seq[:k]
        p, loss, _ = L.forward(pref, space, P, idx[tok])
        turn_ce += loss
        ps.append(p[idx[tok]])
    prob = math.exp(-turn_ce)
    grand_ce += turn_ce
    grand_tokens += len(target_seq)
    print("  第%d轮「%s」：%d 个目标（含 <EOS>），逐个概率 %s"
          % (t, " ".join(turn["q"]), len(target_seq),
             " / ".join("%.4f" % x for x in ps)))
    print("      CE 合计 %.6f → 本轮概率 %.6f；累计整段概率 %.6f"
          % (turn_ce, prob, math.exp(-grand_ce)))
    h.append(C.Turn(turn["q"], turn["a"]))
print("  整段 3 轮：%d 个目标，CE 合计 %.6f，整段概率 %.6f，平均 CE %.6f，PPL %.4f"
      % (grand_tokens, grand_ce, math.exp(-grand_ce), grand_ce / grand_tokens,
         math.exp(grand_ce / grand_tokens)))
print("  手算核对：exp(-%.6f) = %.6f（与连乘结果一致）" % (grand_ce, math.exp(-grand_ce)))
print()

# ============================================================
line()
print("四、逐轮命中率 ≠ 整段命中率")
line()
print()
print("  假设每一轮答对的概率都是 p，3 轮互相独立，整段全对 = p×p×p：")
print("  %-8s %-12s %-12s %-12s %-12s" % ("p", "1 轮", "2 轮", "3 轮", "4 轮"))
print("  " + "-" * 56)
for p in ("0.9", "0.8", "0.7", "0.5"):
    pf = Fraction(p)
    print("  %-8s %-12s %-12s %-12s %-12s"
          % (p, "%.4f" % float(pf), "%.4f" % float(pf ** 2),
             "%.4f" % float(pf ** 3), "%.4f" % float(pf ** 4)))
print()
print("  本课留出集实测：逐轮 8/12 = %.1f%%，按独立假设计算 3 轮整段 ≈ %.1f%%；"
      % (100.0 * 8 / 12, 100.0 * (8 / 12) ** 3))
print("  实测整段 1/4 = 25.0% —— 对得上，说明「整段命中」不是模型突然变差，是尺子更严。")
print()

# ============================================================
line()
print("五、截断预算怎么算：80 token 砍到 32 要丢几轮")
line()
print()
long_h = C.make_long_history()
costs = [C.count_turn_tokens(t) for t in long_h]
print("  8 轮长对话每轮 token：%s，合计 %d" % (costs, sum(costs)))
print("  %-12s %-10s %-10s %s" % ("预算", "丢掉轮数", "剩余轮数", "剩余 token 变化"))
print("  " + "-" * 62)
for budget in (32, 24, 16, 10):
    kept = C.manage_history(long_h, policy="budget", budget=budget)
    dropped = len(long_h) - len(kept)
    remain = C.count_history_tokens(kept)
    # 逐步丢的过程
    steps = []
    tmp = list(long_h)
    while tmp and C.count_history_tokens(tmp) > budget:
        tmp.pop(0)
        steps.append(C.count_history_tokens(tmp))
    print("  %-12s %-10d %-10d %s" % ("budget=%d" % budget, dropped, len(kept),
                                     " → ".join(str(x) for x in steps)))
print()
print("  关键：一次丢「一整轮」。如果把拼好的 token 串从左边硬切：")
print("    只剩 12 token 时 → %s" % " ".join(C.cut_mid_turn(long_h, 12)))
print("    开头是「地址 <EOS>」：既不是 <Q>，也不是完整一轮，模板坏了。")
print()

# ============================================================
line()
print("六、注意力的两两打分：token 数 ×10，计算量 ×100")
line()
print()
print("  自注意力里每个词都要和每个词打分：n 个词 → n×n 对（含自己）。")
print("  %-14s %-12s %-14s %s" % ("前缀 token 数", "打分对数", "比 10 词多", "场景"))
print("  " + "-" * 62)
for n, scene in ((10, "单轮 1 问 1 答"), (15, "2 轮对话"), (30, "3 轮对话"),
                 (85, "8 轮长历史 + 当前问"), (100, "约 10 轮"), (1000, "几十轮")):
    print("  %-14d %-12d %-14s %s"
          % (n, n * n, "%.0f 倍" % ((n * n) / 100.0) if n >= 10 else "—", scene))
print()
print("  读法：8 轮历史 85 token 的打分对数是 15 token 的 %.1f 倍；"
      % ((85 * 85) / (15 * 15)))
print("  这就是为什么真实系统一定要做「历史截断 / 摘要」—— 不是模型记不住，是算不起。")
