# -*- coding: utf-8 -*-
"""
day28_baseline.py —— 先看清「为什么上一课的模型答不了题」

第 27 课的接话模型（语言模型27.json）有两个硬伤，本脚本用真实输出摆出来：

  硬伤 1  它只会「顺着写」，不会「按要求答」
          给「退款」→ 接「什么时候到账」（很顺）
          给「退款 多久 到账」→ 它不会答「三个工作日…」，只会继续往下续写

  硬伤 2  它的词表只有 103 个词，问句里的新词全被静默丢掉
          54 条问答的问句一共 169 个词次，其中 113 个（66.9%）不在它的词表里

所以本课不是「再调调参」，而是换训练题的格式：<Q> 问题 <A> 答案。

运行：python day28_baseline.py   （读取 语言模型27.json，不重训）
"""
import os

import day24_data as A24          # 第 24 课：103 个词的 16 维词向量
import day27_data as D27          # 第 27 课：105 个出口
import day27_lm as L27           # 第 27 课：语言模型 + 生成
import day28_qa as Q             # 第 28 课：问答语料与模板

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT27 = os.path.join(HERE, "语言模型27.json")


def line(ch="=", n=76):
    print(ch * n)


space27, vocab27, cnt27 = A24.load_space()
P27 = L27.load_params(CKPT27)
pairs, words28, idx28, inv28 = Q.load_qa()

# ============================================================
line()
print("硬伤 1：接话模型只会「顺着写」，不会「按要求答」")
line()
print()
print("  第 27 课模型（105 个出口，4937 个参数）的真实输出：")
for pref in (["退款"], ["退款", "到账"], []):
    out = "".join(L27.generate(pref, space27, P27, max_new=10, strategy="greedy"))
    label = " ".join(pref) if pref else "（空）"
    print("    前缀「%s」 → 续写「%s」" % (label, out))
print()
print("  你看：给「退款」它接得很顺（什么时候到账），但那是在「续写留言」，")
print("  不是在「回答问题」—— 它根本不知道有人在问它「退款多久到账？」。")
print("  因为它的训练题是 366 道「前缀 → 下一个词」，从来没有「问题 → 答案」这种格式。")
print()

# ============================================================
line()
print("硬伤 2：它的词表只有 103 个词，问句里的新词被静默丢掉")
line()
print()
q_tokens = [w for p in pairs for w in p["q"]]
unk = [w for w in q_tokens if w not in space27]
unk_set = sorted(set(unk))
print("  54 条问句一共 %d 个词次，其中 %d 个不在第 27 课词表里（占 %.1f%%）"
      % (len(q_tokens), len(unk), 100.0 * len(unk) / len(q_tokens)))
print("  不同新词 %d 个，前 12 个：%s" % (len(unk_set), " / ".join(unk_set[:12])))
print()
q = ["退款", "多久", "到账"]
tpl = Q.encode_question(q)
kept = [w for w in tpl if w in space27]
print("  本课模板：%s" % " ".join(tpl))
print("  喂给第 27 课模型前，按它的词表过滤后只剩：%s" % " ".join(kept))
out = "".join(L27.generate(kept, space27, P27, max_new=10, strategy="greedy"))
print("  第 27 课模型拿它续写的结果：「%s」" % out)
print()
print("  被丢掉的词：<Q>、<A>、多久 —— 全是关键信息。")
print("  词表外的词被静默跳过，不报错，这是第 22、23、27 课反复出现的坑。")
print()

# ============================================================
line()
print("结论：要改三件事，模型结构一行不用动")
line()
print()
print("  ① 扩词表：105 → %d（加上问句里的新词和 <Q> <A>）" % len(words28))
print("  ② 换题目：整句续写 → 只给「答案部分」出题（模板 <Q> 问题 <A> 答案 <EOS>）")
print("  ③ 换用法：给开头续写 → 给问题，一个词一个词吐答案，直到 <EOS>")
print()
print("  第 ① 件：新词的 16 维向量用「老邻居平均」补位（day28_qa.build_space）")
print("  第 ② 件：%d 道填空题（day28_qa.samples）" % len(Q.samples()))
print("  第 ③ 件：day28_lm.generate_answer")
print()
print("  下面四个脚本就是按这个顺序一步步搭起来的。")
