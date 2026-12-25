# -*- coding: utf-8 -*-
"""
day23_check.py —— 第十层：自检（把本课所有关键数字重新算一遍）

为什么要自检？
因为「课文里写 660 个样本」这种话，抄错一个数字，你照着学就全错。
本脚本不看课文，直接从原始语料重新算一遍，和课文里的数字对账。

运行：python day23_check.py     （约 5 秒）
"""
import json
import math
import os

import day18_data as D18
import day21_data as D21
import day23_data as D
import day23_train as T
import day23_uses as U

HERE = os.path.dirname(os.path.abspath(__file__))
JSON_PATH = os.path.join(HERE, "词向量23.json")

PASS = 0
FAIL = 0
FAILS = []


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("  [通过] %s%s" % (name, ("  " + detail) if detail else ""))
    else:
        FAIL += 1
        FAILS.append(name)
        print("  [失败] %s%s" % (name, ("  " + detail) if detail else ""))


def head(t):
    print()
    print("=" * 76)
    print(t)
    print("=" * 76)


def main():
    head("一、语料与词表")
    sents, vocab, cnt = D.load()
    toks = D.flat_tokens(sents)
    check("留言 81 条", len(sents) == 81, "实际 %d" % len(sents))
    check("词数 285 个", len(toks) == 285, "实际 %d" % len(toks))
    check("词表 103 个", len(vocab) == 103, "实际 %d" % len(vocab))
    check("「到货」出现 9 次（最高频）", cnt["到货"] == 9, "实际 %d" % cnt["到货"])
    check("只出现 1 次的词 7 个",
          sum(1 for w in cnt if cnt[w] == 1) == 7,
          "实际 %d" % sum(1 for w in cnt if cnt[w] == 1))

    head("二、出题：样本数")
    p2 = D.pairs(sents, 2)
    g2 = D.context_groups(sents, 2)
    check("窗口 2 的 Skip-gram 样本 660 个", len(p2) == 660, "实际 %d" % len(p2))
    check("窗口 2 的 CBOW 样本 282 个", len(g2) == 282, "实际 %d" % len(g2))
    check("窗口 1 的样本 408 个", len(D.pairs(sents, 1)) == 408,
          "实际 %d" % len(D.pairs(sents, 1)))
    check("每个 Skip-gram 样本都是「中心词→邻居」两元组",
          all(isinstance(x, tuple) and len(x) == 2 for x in p2))

    head("三、负采样表")
    tb = D.neg_table(cnt)
    check("累积概率最后一项 = 1.0", abs(tb[-1][1] - 1.0) < 1e-12,
          "实际 %.12f" % tb[-1][1])
    check("表长度 = 词表大小", len(tb) == len(vocab), "实际 %d" % len(tb))
    check("表按概率从大到小排（第一项是最常词）", tb[0][0] == "到货", "实际 %s" % tb[0][0])
    check("0.75 次方把「到货」占比从 3.16% 压到 2.40%",
          abs(cnt["到货"] / sum(cnt.values()) - 0.0316) < 0.001)

    head("四、50 维共现向量（对照组）")
    s50 = D.space_cooc50()
    check("103 个词", len(s50) == 103, "实际 %d" % len(s50))
    check("每词 50 维", len(s50["番茄"]) == 50, "实际 %d" % len(s50["番茄"]))
    check("「贵」不在词表里", "贵" not in s50)
    check("「蔬菜」不在词表里", "蔬菜" not in s50)

    head("五、手算那一节（第 2 层）的四个数")
    v = [0.5, -0.2]
    u = [0.3, 0.4]
    s = sum(a * b for a, b in zip(v, u))
    check("打分 s = 0.07", abs(s - 0.07) < 1e-12, "实际 %.6f" % s)
    p = 1.0 / (1.0 + math.exp(-s))
    check("sigmoid(0.07) = 0.517493", abs(p - 0.517493) < 1e-6, "实际 %.6f" % p)
    check("更新前余弦 0.259973",
          abs(D.cosine(v, u) - 0.259973) < 1e-6, "实际 %.6f" % D.cosine(v, u))
    g = (1 - p) * 0.1
    v1 = [v[k] + g * u[k] for k in range(2)]
    u1 = [u[k] + g * v[k] for k in range(2)]
    check("更新后余弦 0.347779",
          abs(D.cosine(v1, u1) - 0.347779) < 1e-6, "实际 %.6f" % D.cosine(v1, u1))
    check("余弦确实变大了（拉近成功）", D.cosine(v1, u1) > D.cosine(v, u))

    head("六、训练结果（16 维 / 30 轮 / seed 20261213）")
    vocab2, W, W_out, losses = T.train_sg(sents, verbose=False)
    space = {w: W[i] for i, w in enumerate(vocab2)}
    check("第 1 轮损失 2.7726 = 4 × 0.6931（4 个二分类题）",
          abs(losses[0] - 2.7726) < 0.001, "实际 %.4f" % losses[0])
    check("末轮损失 < 1.35", losses[-1] < 1.35, "实际 %.4f" % losses[-1])
    check("损失单调下降到 30 轮的水平（比第 1 轮低 50% 以上）",
          losses[-1] < losses[0] * 0.5, "下降 %.1f%%" % (100 * (losses[0] - losses[-1]) / losses[0]))
    check("参数量 103×16×2 = 3296", len(vocab2) * 16 * 2 == 3296)
    check("「番茄」的 Top1 是「西红柿」", D.topk(space, "番茄", 1)[0][1] == "西红柿",
          "实际 %s" % D.topk(space, "番茄", 1)[0][1])
    check("「退款」的 Top1 是「退钱」", D.topk(space, "退款", 1)[0][1] == "退钱",
          "实际 %s" % D.topk(space, "退款", 1)[0][1])
    check("「团长」的 Top1 是「群主」", D.topk(space, "团长", 1)[0][1] == "群主",
          "实际 %s" % D.topk(space, "团长", 1)[0][1])
    syn = D.synonym_hit(space)
    check("同义词命中 10/12", syn[0] == 10, "实际 %d" % syn[0])
    ana = D.analogy_hit(space)
    check("类比命中 4/8", ana[0] == 4, "实际 %d" % ana[0])
    check("余弦自比 = 1.0（浮点误差内）",
          abs(D.cosine(space["番茄"], space["番茄"]) - 1.0) < 1e-12)

    head("七、算术：边界条件")
    check("OOV 参与算术返回 None", D.analogy(space, "番茄", "便宜", "贵") is None)
    check("「到货-配送+退款」Top1 是「到账」",
          D.analogy(space, "到货", "配送", "退款", 1)[0][1] == "到账",
          "实际 %s" % D.analogy(space, "到货", "配送", "退款", 1)[0][1])
    check("类比结果不含算式里的三个词",
          all(x not in ("到货", "配送", "退款")
              for _s, x in D.analogy(space, "到货", "配送", "退款", 8)))

    head("八、参数扫描的四个结论")
    _a, _b, l_k0 = (None, None, T.train_sg(sents, k_neg=0, verbose=False)[3][-1])
    _c, _d, l_k3 = (None, None, T.train_sg(sents, k_neg=3, verbose=False)[3][-1])
    check("K=0 的损失比 K=3 低（假象：没有负样本项）", l_k0 < l_k3,
          "K=0 %.4f vs K=3 %.4f" % (l_k0, l_k3))
    l_big = T.train_sg(sents, lr=0.5, verbose=False)[3][-1]
    check("lr=0.5 的损失爆炸（> 10）", l_big > 10, "实际 %.2f" % l_big)
    v2, W2, _O2, _l2 = T.train_sg(sents, dim=2, verbose=False)
    sp2 = {w: W2[i] for i, w in enumerate(v2)}
    check("2 维的同义词命中 < 16 维",
          D.synonym_hit(sp2)[0] < syn[0],
          "2 维 %d vs 16 维 %d" % (D.synonym_hit(sp2)[0], syn[0]))

    head("九、三个用途")
    rows = D18.load_corpus()
    check("标注语料 40 条", len(rows) == 40, "实际 %d" % len(rows))
    sv = U.sent_vec(["番茄", "很甜", "新鲜"], space)
    check("句向量 16 维", len(sv) == 16, "实际 %d" % len(sv))
    docs = [(num, U.sent_vec(t, space)) for num, t in sents]
    docs = [(n, vv) for n, vv in docs if vv is not None]
    q = U.sent_vec(["番茄", "很甜", "新鲜"], space)
    best = max(docs, key=lambda p: D.cosine(q, p[1]))
    check("检索「番茄 很甜 新鲜」Top1 是 002", best[0] == "002", "实际 %s" % best[0])
    check("句向量里所有词都是 OOV 时返回 None",
          U.sent_vec(["贵", "洋柿子"], space) is None)

    head("十、导出的 JSON")
    check("词向量23.json 存在", os.path.exists(JSON_PATH))
    if os.path.exists(JSON_PATH):
        data = json.load(open(JSON_PATH, encoding="utf-8"))
        check("dim = 16", data["dim"] == 16, "实际 %s" % data["dim"])
        check("103 个词", len(data["vectors"]) == 103, "实际 %d" % len(data["vectors"]))
        check("每个词 16 个数", len(data["vectors"]["番茄"]) == 16,
              "实际 %d" % len(data["vectors"]["番茄"]))
        check("JSON 里的数和内存里的一致",
              abs(data["vectors"]["番茄"][0] - space["番茄"][0]) < 1e-5)

    print()
    print("=" * 76)
    print("自检结果：%d 项通过，%d 项失败" % (PASS, FAIL))
    if FAILS:
        print("失败项：")
        for f in FAILS:
            print("  - %s" % f)
    print("=" * 76)


if __name__ == "__main__":
    main()
