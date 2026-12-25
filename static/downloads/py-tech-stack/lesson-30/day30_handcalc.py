# -*- coding: utf-8 -*-
"""
day30_handcalc.py —— 第 30 课的「算账课」：办事单到底有多长、多难、多贵

四笔账，全部用真实模型和真实语料算，不拍脑袋：
  ① 一张办事单有多少个 token？—— 23 个 JSON token，其中 21 个是死骨架，只有 2 格在变
  ② 一轮「用了工具」的对话比「直接回答」多花多少 token？—— 41 vs 9（约 4.5 倍）
  ③ 自由生成写对一张办事单有多难？—— 163^24 ≈ 1.6×10^53 种写法，合法只有 14 种
  ④ 模型给这张办事单打的概率是多少？—— 25 个 token 的概率连乘（取真实模型）

运行：python day30_handcalc.py
"""
import math
import os

import day30_constrained as C30
import day30_data as D
import day30_lm as L

space = D.build_space()
P = L.load_params(L.CKPT30) if os.path.exists(L.CKPT30) else L.make_params(warm=True)
Pn = L.to_np(P)
_inv, _idx = L._inv, L._idx

print("=" * 66)
print("① 一张办事单的 token 账")
print("=" * 66)
call = D.json_tokens("查价格", "商品", "土豆")
raw = "".join(call)
print("办事单：%s" % raw)
print("  JSON token 数：%d" % len(call))
print("  其中固定骨架：%d 个（{ \" tool \" : \" ... \" , \" args \" : { \" ... \" : \" ... \" } } 这些位置）"
      % (len(call) - 2))
print("  真正让模型选的：2 个（工具名、参数值）")
print("  字符数 %d，UTF-8 字节数 %d（一个汉字 3 字节，所以字节数 > 字符数）"
      % (len(raw), len(raw.encode("utf-8"))))
print()
print("  加上 <TOOL> 和 <EOS>：办事单段 = 1 + %d + 1 = %d 个 token"
      % (len(call), len(call) + 2))
print()

print("=" * 66)
print("② 一轮对话的 token 账：用工具 vs 不用工具")
print("=" * 66)
tr = D.split_sessions("train")
t_tool = tr[0]["turns"][0]          # T01 第 1 轮：番茄 多少钱 一斤（用工具）
t_direct = tr[6]["turns"][0]        # T07 第 1 轮：退款 怎么 申请（直接答）
tt = D.turn_tokens(t_tool)
td = D.turn_tokens(t_direct)
print("用工具的一轮（T01 第 1 轮「%s」）：" % " ".join(t_tool["q"]))
print("  问 4 词 + <Q> <A> = 6；办事单 25；<RES> 结果 3 词 + 分隔符 4；最终回答 3 词 + <EOS> 1 = 4")
print("  合计 %d token" % len(tt))
print("  拆开：%s" % " ".join(tt))
print()
print("不用工具的一轮（T07 第 1 轮「%s」）：" % " ".join(t_direct["q"]))
print("  问 4 词 + <Q> <A> = 6；回答 7 词 + <EOS> 1 = 8；合计 %d token" % len(td))
print("  拆开：%s" % " ".join(td))
print()
print("  用工具一轮 %d token ÷ 不用工具一轮 %d token = %.2f 倍（多花 %d 个 token）"
      % (len(tt), len(td), len(tt) / len(td), len(tt) - len(td)))
s01 = tr[0]
lens = [len(D.turn_tokens(t)) for t in s01["turns"]]
print("  T01 三段（都用工具）：每轮 %s，合计 %d token" % (lens, sum(lens)))
print("  如果三轮都不用工具（同样字数）：每轮约 %d，合计约 %d token"
      % (len(td), len(td) * 3))
print("  → 工具记录让上下文膨胀 %.1f 倍。这就是第 29 课「历史要会砍」在本课的延续："
      % (sum(lens) / (len(td) * 3)))
print("    3 轮带满 %d token，只留上一轮（last1）只要 %d token。" % (sum(lens), lens[1]))
print()

print("=" * 66)
print("③ 自由生成写对一张办事单，概率有多小？")
print("=" * 66)
n_pos = 24
V = L.V
space_all = V ** n_pos
n_valid = sum(len(D.SCHEMA[t][1]) for t in D.SCHEMA)
print("  每一步 163 个词里选 1 个，选 24 步（23 个 JSON token + <EOS>）：")
print("    163^24 ≈ 10^%.2f" % (n_pos * math.log10(V)))
print("  合法的办事单只有 %d 张：4 个工具 × 各自允许的参数值个数（%s）"
      % (n_valid, " + ".join("%s %d" % (t, len(D.SCHEMA[t][1])) for t in D.SCHEMA)))
print("  合法占比 ≈ %d / 10^%.2f ≈ 10^-%.1f"
      % (n_valid, n_pos * math.log10(V), n_pos * math.log10(V) - math.log10(n_valid)))
print("  换句话说：纯靠自由生成，平均要试 10^%.0f 次才中一次 —— 这就是为什么要约束解码。"
      % (n_pos * math.log10(V) - math.log10(n_valid)))
print("  约束解码之后：22 格锁死，只剩 2 格要选 —— 候选从 10^%.0f 降到 %d 张。"
      % (n_pos * math.log10(V), n_valid))
print()

print("=" * 66)
print("④ 真实模型给一张正确办事单打了多少概率？（逐 token 连乘）")
print("=" * 66)
t0 = tr[1]["turns"][0]          # T02 第 1 轮：土豆 还 有 货 吗（查库存 土豆）
prefix = D.encode_turn([], t0["q"])
gold = [D.TOOL_TOK] + t0["call"] + [D.EOS]
seq = list(prefix)
logp = 0.0
rows = []
for k, w in enumerate(gold):
    probs, _, _ = L.fast_forward(seq, space, Pn)
    p = float(probs[_idx[w]])
    logp += math.log(max(p, 1e-300))
    rows.append((k, w, p))
    seq.append(w)
print("  T02 第 1 轮「%s」→ 标准办事单：%s" % (" ".join(t0["q"]), " ".join(gold)))
print("  %-4s %-8s %s" % ("步", "词", "模型给它的概率"))
print("  " + "-" * 36)
for k, w, p in rows:
    if k < 6 or k in (6, 15, 19) or k >= 21:
        print("  %-4d %-8s %.4f%s" % (k, w, p,
              "  ← 自由选的一格" if k in (1 + 6, 1 + 19) else ""))
    elif k == 7:
        print("  ...  （中间 %d 个固定骨架格省略）" % 14)
print()
P_all = math.exp(logp)
ce = -logp / len(gold)
print("  25 个 token 概率连乘：P = %.6f" % P_all)
print("  等价于平均每个 token 的交叉熵 = -ln(P)/25 = %.4f（困惑度 %.2f）" % (ce, math.exp(ce)))
print("  用对数算：ln P = Σ ln p_i = %.4f" % logp)
print()
print("  如果每一步都只有 0.99 的把握：0.99^25 = %.4f（约 %.1f%%）" % (0.99 ** 25, 100 * 0.99 ** 25))
print("  如果每一步只有 0.95 的把握：0.95^25 = %.4f（约 %.1f%%）" % (0.95 ** 25, 100 * 0.95 ** 25))
print("  → 25 步里只要有几步没把握，整张单的成功率就掉得很快；")
print("    约束解码把 22 步变成 100%，只剩 2 步要靠模型。")
