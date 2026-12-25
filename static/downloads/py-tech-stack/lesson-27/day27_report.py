# -*- coding: utf-8 -*-
"""
day27_report.py —— 把本课所有关键数字汇总成一份 Markdown 报告

读存档 语言模型27.json（不重训），重新算一遍并写进 code/文本生成报告.md：
  ① 模型与语料配置
  ② 困惑度总表（瞎猜 / 一元 / 二元 / Transformer）+ Top-1 / Top-5 命中率
  ③ 四个前缀的下一个词分布（前 5 名 + 熵 + 累加到 90% 要几个词）
  ④ 四种采样策略在三个前缀下的生成结果（种子 1/2/3）
  ⑤ 结论五条

运行：python day27_report.py
"""
import math
import os

import day24_data as A
import day27_data as D
import day27_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "语言模型27.json")
OUT = os.path.join(HERE, "文本生成报告.md")

sents, words, idx, inv = D.load_lm()
space, vocab, cnt = A.load_space()
P = L.load_params(CKPT)


def entropy(ps):
    return -sum(p * math.log(p) for p in ps if p > 0)


lines = []
add = lines.append

add("# 文本生成与采样策略 · 实验报告（第 27 课）")
add("")
add("- 语料：81 条团长留言 / 285 个词 / 平均每条 3.52 词")
add("- 出口：105 个（103 个真词 + `<BOS>` + `<EOS>`）")
add("- 填空题：366 道 = 285 个词 + 81 个 `<EOS>`")
add("- 参数：block 3152 + 词表头 1785（105×16 + 105）= **4937 个**")
add("- 结构：Transformer block（位置编码 / 自注意力 / 残差 / 层归一化 / 前馈）→ 末位收口 16 维 → 词表头 105 出口")
add("- 训练：SGD，学习率 0.05，30 轮，梯度裁剪 5.0，种子 20261215")
add("")

# ---------- ② 困惑度总表 ----------
ppl, ce = L.ppl_lm(sents, space, P)
u, _ = D.uniform_ppl()
up, _ = D.unigram_ppl()
bp1, _ = D.bigram_ppl()
bp01, _ = D.bigram_ppl(sents, 0.01)
rows = D.samples()
ok1 = ok5 = 0
for pref, tgt in rows:
    p, _, _ = L.forward_lm(pref, space, P)
    o = sorted(range(L.V), key=lambda c: -p[c])
    ok1 += o[0] == tgt
    ok5 += tgt in o[:5]

add("## 一、困惑度总表（同一批 366 道填空题）")
add("")
add("| 模型 | 困惑度 PPL | 说明 |")
add("|---|---|---|")
add("| 瞎猜（105 个出口均分） | %.4f | 零知识 |" % u)
add("| 一元（只看词频，alpha=1） | %.4f | 只背词频 |" % up)
add("| 二元（只看前一个词，alpha=1） | %.4f | 被平滑罚惨了，不公平 |" % bp1)
add("| 二元（只看前一个词，alpha=0.01） | %.4f | 调好平滑后的公平对手 |" % bp01)
add("| **Transformer 语言模型（本课）** | **%.4f** | 4937 参数全参数训练，末位收口 |" % ppl)
add("")
add("- 平均交叉熵 %.6f，exp(交叉熵) = %.6f（与 PPL 一致）" % (ce, math.exp(ce)))
add("- 对 alpha=1 的二元：降低 %.1f%%；对调好的 alpha=0.01 二元：只低 %.1f%%"
    % (100 * (1 - ppl / bp1), 100 * (1 - ppl / bp01)))
add("- 下一词 Top-1 命中率 **%d/%d = %.1f%%**，Top-5 命中率 **%d/%d = %.1f%%**"
    % (ok1, len(rows), 100.0 * ok1 / len(rows), ok5, len(rows), 100.0 * ok5 / len(rows)))
add("- 注意：以上都是**训练集**分数；4937 参数 / 366 道题 = 13.5 倍，模型已把 81 条留言背熟")
add("")

# ---------- ③ 前缀分布 ----------
add("## 二、训练后：四个前缀的下一个词分布")
add("")
add("| 前缀 | 熵 H | 困惑度 e^H | 累加到 90% 需几个词 | 前 5 名（词 概率） |")
add("|---|---|---|---|---|")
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
    top5 = " / ".join("%s %.3f" % (inv[c], p[c]) for c in order[:5])
    add("| %s | %.4f | %.2f | %d | %s |" % (" ".join(pref), h, math.exp(h), n90, top5))
add("")

# ---------- ④ 采样对比 ----------
add("## 三、四种采样策略：同一前缀、种子 1/2/3")
add("")
add("| 前缀 | 策略 | 种子 1 | 种子 2 | 种子 3 |")
add("|---|---|---|---|---|")
configs = [
    ("贪心", dict(strategy="greedy")),
    ("温度 T=1.0", dict(strategy="temp", temp=1.0)),
    ("温度 T=0.7", dict(strategy="temp", temp=0.7)),
    ("top-k = 5", dict(strategy="temp", temp=1.0, k=5)),
    ("top-p = 0.9", dict(strategy="temp", temp=1.0, top_p=0.9)),
]
for pref in (["退款"], ["番茄"], []):
    name = " ".join(pref) if pref else "（空）"
    for label, kw in configs:
        outs = ["".join(L.generate(list(pref), space, P, max_new=12, seed=s, **kw)) for s in (1, 2, 3)]
        add("| %s | %s | %s | %s | %s |" % (name, label, outs[0], outs[1], outs[2]))
add("")

# ---------- 贪心不复读 ----------
add("## 四、贪心复读与土办法")
add("")
g_loop = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False))
g_fix = "".join(L.generate([], space, P, max_new=24, strategy="greedy", stop_eos=False, forbid_repeat=True))
add("- 贪心 + 不许停笔（24 词）：`%s`" % g_loop)
add("- 贪心 + 禁止重复（24 词）：`%s`" % g_fix)
add("")

# ---------- ⑤ 结论 ----------
add("## 五、结论")
add("")
add("1. 语言模型 = 分类器换个头：同一个 Transformer block，2 个出口是「好评/差评」，105 个出口就是「猜下一个词」。")
add("2. 自回归 = 把刚写出的词接回输入再算下一个；断链就不是句子。")
add("3. 贪心最稳但会复读；温度不改排名只改集中度；top-k 固定留 k 个；top-p 按累计概率留、候选个数自动伸缩。")
add("4. 困惑度 = exp(平均交叉熵) = 1/几何平均概率；PPL 3.89 的意思是「像在 3.9 个词里犹豫」，不是准确率。")
add("5. 别拿没调好的对手比：二元模型 alpha=1 是 42.58，调到 0.01 就是 4.51，Transformer 的 3.89 只赢 13.7%。")
add("6. 训练集 PPL 好看不代表泛化好：留出集 16 条里 66.2% 的两词搭配在训练集出现过，语料是模板换词，留出法在这里不严格。")
add("")

md = "\n".join(lines) + "\n"
with open(OUT, "w", encoding="utf-8") as f:
    f.write(md)

print("报告已写入：%s" % os.path.basename(OUT))
print("行数：%d 行，字符数：%d" % (len(lines), len(md)))
print()
print("核心数字速览：")
print("  PPL：瞎猜 %.2f / 一元 %.2f / 二元(a=1) %.2f / 二元(a=0.01) %.2f / Transformer %.4f"
      % (u, up, bp1, bp01, ppl))
print("  Top-1 %.1f%% / Top-5 %.1f%%（366 道题，训练集）" % (100.0 * ok1 / len(rows), 100.0 * ok5 / len(rows)))
print("  贪心(空开头)：%s" % "".join(L.generate([], space, P, max_new=12, strategy="greedy")))
print("  报告前 12 行预览：")
for ln in lines[:12]:
    print("    " + ln)
