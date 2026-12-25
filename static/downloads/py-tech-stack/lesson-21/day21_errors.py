# -*- coding: utf-8 -*-
"""
day21_errors.py —— 第 21 课：报错排查

分两半：
  上半：5 个**会红屏报错**的（好事，报错说明程序停下来了）
  下半：5 个**不报错但结果全错**的（坏事，这才是真危险）

每个都用 try/except 抓住，把真实的报错信息打出来。
运行：python day21_errors.py
"""
import math

import day21_data as D


def sep(title):
    print()
    print("=" * 70)
    print(title)
    print("=" * 70)


def main():
    sents = D.load_sentences()
    vocab, mat, _ = D.cooc_matrix(sents)
    pos = {w: i for i, w in enumerate(vocab)}

    sep("上半：会报错的 5 个（红屏是好事）")

    # ---------- 1. KeyError：词不在矩阵里 ----------
    print()
    print("【错误 1】KeyError：拿一个没见过的词去查矩阵")
    print('  代码：mat["洋柿子"]')
    try:
        mat["洋柿子"]
    except KeyError as e:
        print("  报错：KeyError: %s" % e)
    print("  人话：字典里没有这个键。共现矩阵只认识语料里出现过的 103 个词，")
    print("        方言词「洋柿子」不在里面，硬取就炸。")
    print("  正确写法：")
    print('      if "洋柿子" in mat: ...   或者   mat.get("洋柿子")')

    # ---------- 2. ZeroDivisionError ----------
    print()
    print("【错误 2】ZeroDivisionError：手写余弦忘了判零")
    print("  代码：dot(a, b) / (norm(a) * norm(b))，其中 a 是全 0 向量")
    zero = [0.0] * len(vocab)
    try:
        D.dot(zero, zero) / (D.norm(zero) * D.norm(zero))
    except ZeroDivisionError as e:
        print("  报错：ZeroDivisionError: %s" % e)
    print("  人话：分母是 0。空向量（整句都是生词）就会造出全 0 向量。")
    print("  day21_data.cosine 里那两行 `if na == 0 or nb == 0: return 0.0` 就是防这个。")

    # ---------- 3. TypeError ----------
    print()
    print("【错误 3】TypeError：把「矩阵」当「向量」用")
    print("  代码：mat + mat   （mat 是 dict，不是 list）")
    try:
        mat + mat
    except TypeError as e:
        print("  报错：TypeError: %s" % e)
    print("  人话：字典不能相加。矩阵是「一堆向量的集合」，")
    print("        要取某一行才是向量：mat[\"番茄\"]。")

    # ---------- 4. ValueError ----------
    print()
    print("【错误 4】ValueError：长度算出负数")
    print("  代码：math.sqrt(-1)，出现在「自己算方差却写反了减数」时")
    try:
        math.sqrt(-1)
    except ValueError as e:
        print("  报错：ValueError: %s" % e)
    print("  人话：开根号不能开负数。余弦算长度时用的是平方和，永远非负；")
    print("        一旦你看到这个错，说明前面的减法写反了，不是开根号的问题。")

    # ---------- 5. IndexError ----------
    print()
    print("【错误 5】IndexError：向量只有 103 格，去取第 200 格")
    print("  代码：v = mat[\"番茄\"]; v[200]")
    try:
        v = mat["番茄"]
        v[200]
    except IndexError as e:
        print("  报错：IndexError: %s" % e)
    print("  人话：越界。词表 103 个词，下标只能是 0~102。")
    print("        想按词取格子，用 pos[词] 换算，别手写数字。")

    # ---------- 下半：静默失败 ----------
    sep("下半：不报错、但结果全错的 5 个（真危险）")

    # ---------- 坑 1 ----------
    print()
    print("【坑 1】生词被静默跳过，数字一点不变")
    toks = ["西红柿", "新鲜", "慢"]
    v1, u1 = D.sentence_vector(toks, mat, vocab, skip_oov=True)
    print("  句子：%s" % toks)
    print("  用上的词数：%d（「慢」不在语料里，被 skip_oov 悄悄扔了）" % u1)
    print("  |v| = %.4f" % D.norm(v1))
    print("  和「番茄」的余弦：%.4f" % D.cosine(D.word_vector(mat, vocab, "番茄"), v1))
    print("  → 屏幕上没有任何提示。你以为算了 3 个词，其实只算了 2 个。")
    print("  → 防法：把 used 打出来核对，或对 used==0 直接抛异常。")

    # ---------- 坑 2 ----------
    print()
    print("【坑 2】zip 会按短的截断，长度不一致不报错")
    a = [1.0, 2.0, 3.0]
    b = [1.0, 2.0]
    print("  zip([1,2,3], [1,2]) → %s" % list(zip(a, b)))
    print("  点积 = %s（第 3 格被无声丢掉）" % D.dot(a, b))
    print("  → 用 103 维向量去点 70 维向量（比如混用第 17 课和第 21 课的矩阵），")
    print("    不会报错，只会算出一个毫无意义的数。")
    print("  → 防法：点积前先 assert len(a) == len(b)。")

    # ---------- 坑 3 ----------
    print()
    print("【坑 3】对称矩阵只写了一半：分数整体变低，但一个错都不报")
    mini = [["番茄", "新鲜", "便宜"], ["西红柿", "新鲜", "便宜"],
            ["番茄", "到货", "慢"], ["西红柿", "到货", "快"]]
    mv = sorted({w for s in mini for w in s})
    mp = {w: i for i, w in enumerate(mv)}
    full = {w: [0] * len(mv) for w in mv}
    half = {w: [0] * len(mv) for w in mv}
    for s in mini:
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                full[s[i]][mp[s[j]]] += 1
                full[s[j]][mp[s[i]]] += 1      # ← 正确：两个方向都记
                half[s[i]][mp[s[j]]] += 1      # ← 错误：只记 a→b
    print("  同一份 4 句小语料，两种写法对比：")
    print("    完整矩阵 cos(番茄, 新鲜) = %.4f" % D.cosine(full["番茄"], full["新鲜"]))
    print("    漏写一半 cos(番茄, 新鲜) = %.4f" % D.cosine(half["番茄"], half["新鲜"]))
    print("    完整矩阵 cos(番茄, 西红柿) = %.4f" % D.cosine(full["番茄"], full["西红柿"]))
    print("    漏写一半 cos(番茄, 西红柿) = %.4f" % D.cosine(half["番茄"], half["西红柿"]))
    print("  → 没有报错，没有异常。而且变化**没有方向**：")
    print("    「番茄-新鲜」从 0.4082 涨到 0.5000（变高了！），")
    print("    「番茄-西红柿」一点没变（0.7500）。")
    print("  → 为什么变高？因为漏写之后，「新鲜」的向量里少了「番茄」「西红柿」两格，")
    print("    方向变得更纯粹地指向「便宜」，反而和「番茄」更像了。")
    print("  → 结论：漏写反向格不会让分数「一起变低」，而是**无规律地乱变**。")
    print("    这比偏低更危险 —— 你没法靠「感觉分数不对」发现它。")
    print("  → 更阴的是：余弦是对称的，「A 像 B」和「B 像 A」依然相等，")
    print("    你连『不对称』这个线索都看不到。")
    print("  → 防法：写完循环加一句断言，逐个格子核对：")
    ok = all(full[a][mp[b]] == full[b][mp[a]] for a in mv for b in mv)
    print("      assert 所有 mat[a][b] == mat[b][a]  →  本次检查结果：%s" % ok)

    # ---------- 坑 4 ----------
    print()
    print("【坑 4】全 0 分时，排序变成「按编号倒序」")
    qv = [0.0] * len(vocab)
    scored = [(D.cosine(qv, D.sentence_vector(t, mat, vocab, skip_oov=True)[0]), n)
              for n, t in sents]
    scored.sort(reverse=True)
    print("  空问句检索前 3 名：%s" % [(n, round(s, 4)) for s, n in scored[:3]])
    print("  → 全是 0.0000，但顺序不是随机的：sort 在分数相同时比较第二项（编号），")
    print("    字符串倒序 → 081、080、079。看起来像「检索成功了」。")
    print("  → 防法：先判 `if max(score) == 0: 报错/返回空`，再排序。")

    # ---------- 坑 5 ----------
    print()
    print("【坑 5】分母用错：除以「句子总词数」而不是「用上的词数」")
    toks = ["西红柿", "新鲜", "慢", "洋柿子"]
    acc = [0.0] * len(vocab)
    used = 0
    for t in toks:
        v = D.word_vector(mat, vocab, t)
        if v is None:
            continue
        used += 1
        for i, x in enumerate(v):
            acc[i] += x
    right = [x / used for x in acc] if used else acc
    wrong = [x / len(toks) for x in acc]          # 错：除以 4
    q = D.word_vector(mat, vocab, "番茄")

    def dist(a, b):
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

    print("  句子：%s（4 个词，只有 %d 个能进向量）" % (toks, used))
    print("  余弦（除以用上的词数）→ %.4f" % D.cosine(q, right))
    print("  余弦（除以总词数）    → %.4f  ← 一样！" % D.cosine(q, wrong))
    print("  欧氏距离（除以用上的词数）→ %.4f" % dist(q, right))
    print("  欧氏距离（除以总词数）    → %.4f  ← 差了一倍" % dist(q, wrong))
    print("  → 余弦会约掉长度，所以这个 bug 在余弦下**看不出来**；")
    print("    一换欧氏距离（第 20 课聚类就用的它）立刻暴露。")
    print("  → 这就是最阴的一类 bug：换个指标才炸，而且炸在新代码上，")
    print("    你会以为是新代码写错了，回头改半天。")
    print("  → 防法：分母永远用 `used`，不用 `len(tokens)`。")

    sep("一句话总结")
    print("  会报错的错，修起来只要 1 分钟；")
    print("  不报错的错，能让你拿着错误结论去开会。")
    print("  所以每写一个「跳过」「截断」「除」，都问一句：这里静默了没有？")


if __name__ == "__main__":
    main()
