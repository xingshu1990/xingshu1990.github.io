# -*- coding: utf-8 -*-
"""
day23_arith.py —— 第六层：词向量算术，到底能不能算

你可能见过那个著名的例子：
    国王 - 男人 + 女人 ≈ 女王

它给人的印象是「词向量会做数学」。本脚本把这个印象拆成三件事：
  ① 同一批 8 道题，在 16 维 word2vec 向量上、在 50 维共现向量上，各能算对几题？
  ② 算对的题，为什么能对？（量一量「答案词」和算式里那两个词的关系）
  ③ 算错的题，是模型笨，还是语料里根本没这个关系？

然后单独处理一个硬骨头：「贵」不在词表里。
   补 10 句带「贵」的语料重训一遍，看它能不能挤进来、能不能参与算术。

运行：python day23_arith.py
"""
import math

import day21_data as D21
import day23_data as D
import day23_train as T

DIM = 16
EPOCHS = 30


def cos(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def head(t):
    print()
    print("=" * 76)
    print(t)
    print("=" * 76)


def show_space(name, space):
    """把 8 道题在一套向量上跑一遍"""
    print("  【%s】" % name)
    print("  %-22s %-10s %-10s %8s %s" % ("算式", "Top1", "标准答案", "余弦", "对错"))
    print("  " + "-" * 60)
    hit, tot, rows = D.analogy_hit(space)
    for a, b, c, want, top1, sc, ok in rows:
        print("  %-22s %-10s %-10s %8.4f %s"
              % ("%s-%s+%s" % (a, b, c), top1, want, sc, "对" if ok else "错"))
    print("  命中 %d / %d = %.1f%%" % (hit, tot, 100 * hit / tot))
    return hit


def part3_why(space, mat, pos):
    head("三、算对的题，为什么能对：答案词本来就是「邻居」")
    print("  先别急着相信「它在做数学」。我们把每道题的答案词拎出来，")
    print("  看它在语料里和算式里的两个词到底是什么关系：")
    print()
    print("  %-20s %-8s %-8s %-8s %-8s %s"
          % ("算式", "答案", "在c的近邻", "在a的近邻", "共现(答案,c)", "共现(答案,a)"))
    print("  " + "-" * 74)
    for a, b, c, want in D.ANALOGIES:
        tc = [x for _, x in D.topk(space, c, 5)] if c in space else []
        ta = [x for _, x in D.topk(space, a, 5)] if a in space else []
        cc = mat[want][pos[c]] if (want in pos and c in pos) else -1
        ca = mat[want][pos[a]] if (want in pos and a in pos) else -1
        print("  %-20s %-8s %-8s %-8s %-8d %d"
              % ("%s-%s+%s" % (a, b, c), want,
                 "是" if want in tc else "否",
                 "是" if want in ta else "否", cc, ca))
    print()
    print("  规律非常干净：**4 道算对的题，答案词要么是 c 的近邻，要么是 a 的近邻；")
    print("  4 道算错的题，两个都不是。**")
    print()
    print("  也就是说：在 285 个词的语料上，「类比」并没有真的在做数学，")
    print("  它退化成了「查 c 的邻居 + 掺一点 a 的味道」。")
    print("  算式里的 `-b` 只起到了「把 a 和 c 共同的部分减掉」的微调作用。")
    print()
    print("  真正的 `国王-男人+女人=女王` 需要几十亿词的语料，")
    print("  让「男人→国王」和「女人→女王」这两段位移在统计上真的对齐。")
    print("  语料不够时，这个对齐不存在，数学自然不成立。")


def part4_hand():
    head("四、手算一遍：算术是「平移 + 找最近的已有词」")
    print("  假设我们只关心两个维度：")
    print("    第 1 维 = 品类位置（番茄 1.0 → 土豆 0.55）")
    print("    第 2 维 = 价格（便宜 0.2 → 贵 0.8）")
    print()
    words = {
        "番茄": (1.00, 0.2),
        "土豆": (0.55, 0.2),
        "苹果": (1.00, 0.8),
        "花生": (0.55, 0.8),
        "便宜": (0.00, 0.2),
        "贵": (0.00, 0.8),
    }
    for w, v in words.items():
        print("    %-4s = (%.2f, %.2f)" % (w, v[0], v[1]))
    print()
    a, b, c = words["番茄"], words["便宜"], words["贵"]
    q = (a[0] - b[0] + c[0], a[1] - b[1] + c[1])
    print("  番茄 - 便宜 + 贵 = (%.2f-%.2f+%.2f, %.2f-%.2f+%.2f) = (%.2f, %.2f)"
          % (a[0], b[0], c[0], a[1], b[1], c[1], q[0], q[1]))
    print("  这个点正好是「苹果」的坐标 → 答案 = 苹果（同样是「贵」的，但换了个品类）")
    print()
    print("  两件必须记住的事：")
    print("  ① 算术不产生新词，它只产生一个**坐标**；")
    print("     最后一步永远是「在词表里找离这个坐标最近的词」。")
    print("  ② 所以答案**必须在词表里**。词表里没有「贵的番茄」这个词，")
    print("     模型就会返回一个最接近的已有词 —— 哪怕完全不对，也不报错。")
    print()
    print("  再看不那么精确的情况：让「便宜」的坐标偏一点，落点会漂到哪")
    print("  %-22s %-18s %-8s %s" % ("便宜 的坐标", "算式落点", "最近的词", "余弦"))
    print("  " + "-" * 62)
    for bb in [(0.00, 0.2), (0.10, 0.2), (0.30, 0.2), (0.45, 0.2), (0.50, 0.2)]:
        q = (a[0] - bb[0] + c[0], a[1] - bb[1] + c[1])
        cand = [(cos(q, v), w) for w, v in words.items() if w not in ("番茄", "便宜", "贵")]
        cand.sort(reverse=True)
        print("  %-22s (%.2f, %.2f)        %-8s %.4f"
              % ("(%.2f, %.2f)" % bb, q[0], q[1], cand[0][1], cand[0][0]))
    print()
    print("  便宜 只要偏到 0.30，答案就从苹果变成花生；偏到 0.45，落点正好压在花生上（余弦 1.0000）。")
    print("  这就是「平移的起点偏一点，落点就偏很远」——")
    print("  真实模型要 300 维、几十亿词，本质上都在干一件事：把这个偏移误差压下去。")


def part5_oov():
    head("五、硬骨头：「贵」不在词表里，怎么办")
    sents, vocab, cnt = D.load()
    W0 = T.train_sg(sents, verbose=False)[1]
    space0 = {w: W0[i] for i, w in enumerate(vocab)}
    print("  原始语料 81 条，「贵」一次都没出现 → 词表里没有它。")
    print("  番茄-便宜+贵 这道题，三个词缺一个，直接返回 None：")
    print("    %s" % (D.analogy(space0, "番茄", "便宜", "贵"),))
    print()
    print("  为什么不能像第 21 课那样「只加词典」？")
    print("  因为 word2vec 的坐标是**从语料里数出来的**，词典只决定「怎么切词」。")
    print("  词典里有「贵」，但语料里没有「贵」的上下文 → 还是学不出坐标。")
    print()
    print("  所以只能补语料。补 10 句（都是团购群里真会出现的说法）：")

    # 分词器：允许单字「贵」通过（它是有实义的单字，不该被 len<2 过滤掉）
    dict23 = set(D21.WORD_DICT21) | {"贵", "太贵", "不贵", "有点贵"}

    def tok(text):
        out = []
        for chunk in D21.clean_text(text).split():
            out.extend(D21.max_match(chunk, dict23, max_len=4))
        return [t for t in out if D21.is_meaningful(t) or t == "贵"]

    extra_text = [
        "苹果 太贵 了 但是 新鲜",
        "花生 有点贵 一箱 五斤",
        "番茄 不贵 很甜 一斤 三块五",
        "土豆 不贵 很面 炖肉",
        "苹果 贵 但是 个头 均匀",
        "花生 贵 但是 味道 不错",
        "番茄 贵 了 一点 但是 新鲜",
        "土豆 贵 但是 质量 很好",
        "苹果 贵 一箱 心疼",
        "花生 贵 下次 不买",
    ]
    extra = [("补%02d" % i, tok(t)) for i, t in enumerate(extra_text)]
    for num, toks in extra:
        print("    %s  %s" % (num, " / ".join(toks)))
    print()
    print("  注意「贵」是单字，会被 is_meaningful 的「长度 < 2 就丢」规则过滤掉，")
    print("  所以上面专门给它开了白名单。这是第 18 课「没压坏」那个坑的同一类问题：")
    print("  **规则先动手，模型根本没机会看到那个词。**")

    sents2 = sents + extra
    vocab2 = sorted({w for _, toks in sents2 for w in toks})
    W2 = T.train_sg(sents2, verbose=False)[1]
    space2 = {w: W2[i] for i, w in enumerate(vocab2)}

    print()
    print("  补完之后：词表 %d → %d 个词，「贵」进来了。" % (len(vocab), len(vocab2)))
    print()
    print("  「贵」的 Top5 邻居：%s"
          % "  ".join("%s(%.3f)" % (x, s) for s, x in D.topk(space2, "贵", 5)))
    print("  「贵」的 Top5 里出现了「太贵」「有点贵」—— 这正是我们想要的：")
    print("  它们确实是同一个意思，模型只靠「都跟苹果/花生一起出现」就抓到了。")
    print()
    print("  再算那道题：")
    for expr, args in [("番茄-便宜+贵", ("番茄", "便宜", "贵")),
                       ("土豆-便宜+贵", ("土豆", "便宜", "贵")),
                       ("苹果-贵+便宜", ("苹果", "贵", "便宜"))]:
        r = D.analogy(space2, *args, k=3)
        print("    %-14s → %s" % (expr, "  ".join("%s(%.3f)" % (x, s) for s, x in r)))
    print()
    print("  结果并不漂亮。原因有两个，都是真话：")
    print("  ① 只补了 10 句，「便宜↔贵」这条轴在 91 条语料里还不够硬；")
    print("  ② 我把「贵」同时放进了「苹果/花生」和「番茄/土豆」的句子里，")
    print("     于是「贵」既像苹果又像番茄，方向被自己搅浑了。")
    print()
    print("  副作用也测一下：同义词 %d/12 → %d/12，类比 %d/8 → %d/8。"
          % (D.synonym_hit(space0)[0], D.synonym_hit(space2)[0],
             D.analogy_hit(space0)[0], D.analogy_hit(space2)[0]))
    print("  只加 10 句就扰动了原来的 81 条 —— 这说明**语料结构比语料条数更敏感**。")
    print("  真实项目里补数据要成比例地补，不能只补一个词。")


def main():
    sents, vocab, cnt = D.load()
    W = T.train_sg(sents, verbose=False)[1]
    space16 = {w: W[i] for i, w in enumerate(vocab)}
    space50 = D.space_cooc50()
    _v, mat, _t = D21.cooc_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}

    head("一、同一批 8 道题，两套向量各跑一遍")
    h1 = show_space("16 维 word2vec（本课训练出来的）", space16)
    print()
    h2 = show_space("50 维共现向量（第 22 课的随机投影）", space50)
    print()
    print("  16 维 %d/8，50 维 %d/8。" % (h1, h2))
    print("  同样 103 个词，word2vec 明显强 —— 因为它训练时看的是「谁在谁旁边」，")
    print("  共现向量只是把「同一句话里一起出现」数了一遍，顺序信息全丢了。")

    part3_why(space16, mat, pos)
    part4_hand()
    part5_oov()

    head("六、本课结论（可以直接背）")
    print("  1. 词向量算术 = 平移 + 找最近的已有词，不产生新词。")
    print("  2. 小语料上「类比」会退化成「查邻居」，看起来对，其实是碰巧。")
    print("  3. 能不能真算对，取决于**语料里有没有这个关系的平行结构**，不取决于维数。")
    print("  4. 词表外的词（贵），算法救不了；补语料才行，而且要成比例地补。")
    print("  5. 调轮数、调维度、调负样本数都有用，但救不了「语料里没有」。")
    print()
    print("  这也是本课标题里「直觉」两个字的落点：")
    print("  word2vec 不是魔法，它只是把「一个词的意思 = 它周围常出现的词」")
    print("  变成了一道可以反复练的判断题。")


if __name__ == "__main__":
    main()
