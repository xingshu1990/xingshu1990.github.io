# -*- coding: utf-8 -*-
"""
day23_report.py —— 生成一份 Markdown 报告（词向量报告.md）

报告是把「跑出来的数字」变成「能交给别人看的东西」。
本课所有结论都能在这份报告里查到出处，不用回头翻控制台。

运行：python day23_report.py
"""
import os

import day18_data as D18
import day21_data as D21
import day23_data as D
import day23_train as T
import day23_uses as U

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "词向量报告.md")


def main():
    sents, vocab, cnt = D.load()
    toks = D.flat_tokens(sents)
    vocab2, W, W_out, losses = T.train_sg(sents, verbose=False)
    space = {w: W[i] for i, w in enumerate(vocab2)}

    L = []
    L.append("# 词向量报告（第 23 课 · word2vec 直觉与词向量算术）")
    L.append("")
    L.append("> 语料：团长留言 81 条 / 285 个词 / 词表 103 个")
    L.append("> 模型：Skip-gram + 负采样，16 维，窗口 2，30 轮，学习率 0.05，负样本 3 个，seed 20261213")
    L.append("")

    L.append("## 1. 规模与损失")
    L.append("")
    L.append("| 项目 | 数值 |")
    L.append("|---|---|")
    L.append("| 留言条数 | %d |" % len(sents))
    L.append("| 词数 | %d |" % len(toks))
    L.append("| 词表 | %d |" % len(vocab))
    L.append("| 训练样本（窗口 2） | %d |" % len(D.pairs(sents, 2)))
    L.append("| 参数量（输入 + 输出） | %d |" % (len(vocab) * 16 * 2))
    L.append("| 第 1 轮损失 | %.4f |" % losses[0])
    L.append("| 第 30 轮损失 | %.4f |" % losses[-1])
    L.append("| 下降幅度 | %.1f%% |" % (100 * (losses[0] - losses[-1]) / losses[0]))
    L.append("")

    L.append("## 2. 同义词命中（12 组）")
    L.append("")
    L.append("| 词 A | 词 B | A 的 Top1 | 余弦 | 命中 |")
    L.append("|---|---|---|---|---|")
    hit, tot, rows = D.synonym_hit(space)
    for a, b, top1, sc, ok in rows:
        L.append("| %s | %s | %s | %.4f | %s |" % (a, b, top1, sc, "是" if ok else "否"))
    L.append("")
    L.append("**命中 %d / %d = %.1f%%**" % (hit, tot, 100 * hit / tot))
    L.append("")

    L.append("## 3. 类比（8 道）")
    L.append("")
    L.append("| 算式 | Top1 | 标准答案 | 余弦 | 命中 |")
    L.append("|---|---|---|---|---|")
    ahit, atot, arows = D.analogy_hit(space)
    for a, b, c, want, top1, sc, ok in arows:
        L.append("| %s - %s + %s | %s | %s | %.4f | %s |"
                 % (a, b, c, top1, want, sc, "是" if ok else "否"))
    L.append("")
    L.append("**命中 %d / %d = %.1f%%**" % (ahit, atot, 100 * ahit / atot))
    L.append("")

    L.append("## 4. 窗口大小对结果的影响")
    L.append("")
    L.append("| 窗口 | 样本数 | 末轮损失 | 同义词 | 类比 |")
    L.append("|---|---|---|---|---|")
    for w in [1, 2, 3, 5]:
        v2, W2, _O, l2 = T.train_sg(sents, window=w, verbose=False)
        sp2 = {x: W2[i] for i, x in enumerate(v2)}
        L.append("| %d | %d | %.4f | %d/12 | %d/8 |"
                 % (w, len(D.pairs(sents, w)), l2[-1],
                    D.synonym_hit(sp2)[0], D.analogy_hit(sp2)[0]))
    L.append("")

    L.append("## 5. 检索样例（句向量 = 词向量平均）")
    L.append("")
    docs = [(num, U.sent_vec(t, space)) for num, t in sents]
    docs = [(n, v) for n, v in docs if v is not None]
    for q in ["退款 坏果 拍照", "番茄 很甜 新鲜"]:
        qv = U.sent_vec(q.split(), space)
        scored = sorted(((D.cosine(qv, v), n) for n, v in docs), reverse=True)[:3]
        L.append("- 查询「%s」→ %s"
                 % (q, "、".join("%s(%.4f)" % (n, s) for s, n in scored)))
    L.append("")

    L.append("## 6. 当分类器输入（最近质心）")
    L.append("")
    rows18 = D18.load_corpus()
    train, test = D18.split_data(rows18)
    L.append("训练 %d 条 / 测试 %d 条（与第 18 课同一套切分，seed=42）"
             % (len(train), len(test)))
    L.append("")
    def acc_of(space_or_none):
        """最近质心分类器：词向量版传 space，词袋版传 None"""
        def vec(text):
            toks18 = D21.tokenize21(text)
            if space_or_none is None:
                v = [0.0] * len(vocab2)
                for t in toks18:
                    if t in idx:
                        v[idx[t]] += 1.0
                return v
            return U.sent_vec(toks18, space_or_none)

        cent = {}
        for label in ("好评", "差评"):
            vs = [vec(r[1]) for r in train if r[2] == label]
            cent[label] = U.mean_vecs(vs)
        ok = 0
        for num, text, label in test:
            v = vec(text)
            pred = max(cent, key=lambda k: D.cosine(v, cent[k]))
            ok += pred == label
        return ok, len(test)

    idx = {w: i for i, w in enumerate(vocab2)}
    ok1, n1 = acc_of(space)
    ok2, n2 = acc_of(None)

    L.append("| 做法 | 测试集准确率 |")
    L.append("|---|---|")
    L.append("| 词向量（16 维）+ 最近质心 | %d/%d = %.0f%% |" % (ok1, n1, 100 * ok1 / n1))
    L.append("| 词频词袋 + 最近质心 | %d/%d = %.0f%% |" % (ok2, n2, 100 * ok2 / n2))
    L.append("| 朴素贝叶斯（第 18 课） | 9/10 = 90% |")
    L.append("")
    L.append("结论：词向量没有自动赢。句向量「平均」会把正负态度抹平，")
    L.append("朴素贝叶斯逐词打分反而更稳。")
    L.append("")

    L.append("## 7. 词表外的词：补语料实验")
    L.append("")
    L.append("| 阶段 | 词表 | 「贵」在不在 | 番茄-便宜+贵 |")
    L.append("|---|---|---|---|")
    L.append("| 原始 81 条 | 103 | 不在 | 返回 None（OOV） |")
    L.append("| 补 10 句 | 107 | 在，Top5 有「太贵」「有点贵」 | 仍算不出（均匀/个头） |")
    L.append("")
    L.append("补语料能让新词进来，但要让它参与算术，还得成比例地补。")
    L.append("")

    L.append("## 8. 一句话结论")
    L.append("")
    L.append("word2vec 把「一个词的意思 = 它周围常出现的词」变成了一道反复做的判断题；")
    L.append("向量算术只是「平移 + 找最近的已有词」，能不能算对取决于语料里有没有那个关系。")
    L.append("")

    text = "\n".join(L)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    print("已写入 %s" % os.path.basename(OUT))
    print("字符数 %d，行数 %d" % (len(text), text.count("\n") + 1))
    print("表格行 %d" % len([l for l in L if l.startswith("|")]))


if __name__ == "__main__":
    main()
