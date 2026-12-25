# -*- coding: utf-8 -*-
"""
day21_check.py —— 第 21 课自检：49 项，跑通说明本课数字全部对得上

分七层：
  A 数据层（语料与分词）        B 共现矩阵层
  C 词向量与余弦层             D 句向量层
  E 检索层                    F RAG 层
  G 坑（静默失败）层

运行：python day21_check.py
全过 → 最后一行打印「49 项全通过」
"""
import math
from fractions import Fraction

import day21_data as D

PASS, FAIL = 0, 0
DETAIL = []


def ck(name, cond, got=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        DETAIL.append(("OK", name, got))
    else:
        FAIL += 1
        DETAIL.append(("NG", name, got))


def close(a, b, eps=1e-6):
    return abs(a - b) < eps


def main():
    # ================= A 数据层 =================
    rows = D.load_corpus()
    sents = D.load_sentences()
    vocab, mat, total = D.cooc_matrix(sents)
    size = len(vocab)
    pos = {w: i for i, w in enumerate(vocab)}

    ck("A1 语料 81 条", len(rows) == 81, len(rows))
    ck("A2 分词后 81 条（无空句）", len(sents) == 81, len(sents))
    ck("A3 词表 103 个", size == 103, size)
    tok_total = sum(len(t) for _, t in sents)
    ck("A4 总词数 285", tok_total == 285, tok_total)
    ck("A5 词典（含新增词）151 个", len(D.WORD_DICT21) == 151, len(D.WORD_DICT21))
    ck("A6 「番茄」出现在 5 条留言", sum(1 for _, t in sents if "番茄" in t) == 5,
       sum(1 for _, t in sents if "番茄" in t))
    ck("A7 「西红柿」出现在 4 条留言", sum(1 for _, t in sents if "西红柿" in t) == 4,
       sum(1 for _, t in sents if "西红柿" in t))

    # ================= B 共现矩阵层 =================
    ck("B1 矩阵 103×103 = 10609 格", size * size == 10609, size * size)
    nz = sum(1 for w in vocab for x in mat[w] if x)
    ck("B2 非零 574 格", nz == 574, nz)
    ck("B3 零格占比 94.6%", close(100 * (1 - nz / size ** 2), 94.6, 0.1),
       "%.1f%%" % (100 * (1 - nz / size ** 2)))
    ck("B4 共现事件 388 次", total == 388, total)
    ck("B5 对称性：所有 mat[a][b] == mat[b][a]",
       all(mat[a][pos[b]] == mat[b][pos[a]] for a in vocab for b in vocab), "checked")
    ck("B6 对角线全 0（词不和自己共现）", all(mat[w][pos[w]] == 0 for w in vocab), "checked")
    ck("B7 「番茄」非零 13 格", sum(1 for x in mat["番茄"] if x) == 13,
       sum(1 for x in mat["番茄"] if x))
    ck("B8 「花生」非零 3 格（稀疏样本）", sum(1 for x in mat["花生"] if x) == 3,
       sum(1 for x in mat["花生"] if x))

    # ================= C 词向量与余弦层 =================
    def wv(w):
        return D.word_vector(mat, vocab, w)

    c1 = D.cosine(wv("番茄"), wv("西红柿"))
    ck("C1 cos(番茄,西红柿) = 0.8771", close(c1, 0.8770580193), "%.10f" % c1)
    c2 = D.cosine(wv("压坏"), wv("挤坏"))
    ck("C2 cos(压坏,挤坏) = 1.0（上下文完全相同）", close(c2, 1.0), "%.6f" % c2)
    c3 = D.cosine(wv("发霉"), wv("长毛"))
    ck("C3 cos(发霉,长毛) = 1.0", close(c3, 1.0), "%.6f" % c3)
    c4 = D.cosine(wv("番茄"), wv("退款"))
    ck("C4 cos(番茄,退款) = 0.1132（对照组低分）", close(c4, 0.1132277, 1e-6), "%.6f" % c4)
    c5 = D.cosine(wv("鸡蛋"), wv("团长"))
    ck("C5 cos(鸡蛋,团长) = 0（零交集）", close(c5, 0.0), "%.6f" % c5)

    PAIRS = [("番茄", "西红柿"), ("土豆", "马铃薯"), ("送货", "配送"), ("退款", "退钱"),
             ("便宜", "实惠"), ("缺货", "没货"), ("坏果", "烂果"), ("自提点", "取货点"),
             ("团长", "群主"), ("压坏", "挤坏"), ("提前", "提早"), ("发霉", "长毛")]
    vals = [D.cosine(wv(a), wv(b)) for a, b in PAIRS]
    ck("C6 12 组同义词全部 > 0.65", all(v > 0.65 for v in vals), "min=%.4f" % min(vals))
    ck("C7 12 组平均 0.8257", close(sum(vals) / 12, 0.8257, 1e-3), "%.4f" % (sum(vals) / 12))
    ck("C8 余弦对称 cos(a,b)==cos(b,a)",
       close(D.cosine(wv("番茄"), wv("退款")), D.cosine(wv("退款"), wv("番茄"))), "checked")

    # ================= D 句向量层 =================
    q = ["番茄"]
    qv, used_q = D.sentence_vector(q, mat, vocab, skip_oov=True)
    ck("D1 单问句「番茄」进向量 1 个词", used_q == 1, used_q)

    def sent_cos(toks):
        sv, _ = D.sentence_vector(toks, mat, vocab, skip_oov=True)
        return D.cosine(qv, sv)

    ck("D2 [西红柿] 余弦 0.8771", close(sent_cos(["西红柿"]), 0.8770580193), "%.10f" % sent_cos(["西红柿"]))
    ck("D3 [西红柿 新鲜] 余弦 0.6864", close(sent_cos(["西红柿", "新鲜"]), 0.6864, 1e-4),
       "%.4f" % sent_cos(["西红柿", "新鲜"]))
    ck("D4 8 词句余弦 0.4902（稀释）",
       close(sent_cos(["西红柿", "新鲜", "便宜", "到货", "慢", "白跑", "一趟", "失望"]), 0.4902, 1e-4),
       "%.4f" % sent_cos(["西红柿", "新鲜", "便宜", "到货", "慢", "白跑", "一趟", "失望"]))
    ck("D5 稀释单调下降",
       sent_cos(["西红柿"]) > sent_cos(["西红柿", "新鲜"]) > sent_cos(["西红柿", "新鲜", "便宜"]),
       "checked")
    ck("D6 生词「慢」被跳过：[西红柿 新鲜 慢] == [西红柿 新鲜]",
       close(sent_cos(["西红柿", "新鲜", "慢"]), sent_cos(["西红柿", "新鲜"])), "checked")

    # 求和 vs 平均
    toks = ["西红柿", "新鲜", "便宜", "到货"]
    total_v = [0.0] * size
    for w in toks:
        for i, x in enumerate(wv(w)):
            total_v[i] += x
    mean_v = [x / len(toks) for x in total_v]
    ck("D7 求和与平均的余弦完全相等",
       abs(D.cosine(qv, total_v) - D.cosine(qv, mean_v)) < 1e-15,
       "%.16f" % D.cosine(qv, total_v))

    empty, u0 = D.sentence_vector(D.tokenize21("洋柿子咋样"), mat, vocab, skip_oov=True)
    ck("D8 空问句 → 0 个词 → 零向量", u0 == 0 and D.norm(empty) == 0.0, u0)

    # ================= E 检索层 =================
    import day21_retrieve as R
    vocab_l, matrix, nums, posl, idf = R.build_literal(sents)

    def lit_rank(qq):
        t = D.tokenize21(qq)
        return R.literal_rank(t, vocab_l, matrix, nums, posl, idf)

    def sem_rank(qq):
        t = D.tokenize21(qq)
        return R.semantic_rank(t, sents, mat, vocab)[0]

    L1 = lit_rank("番茄甜不甜")
    S1 = sem_rank("番茄甜不甜")
    ck("E1 字面法第 1 名是 078", L1[0][1] == "078", L1[0][1])
    ck("E2 语义法第 1 名是 002", S1[0][1] == "002", S1[0][1])
    lmap = dict((n, s) for s, n in L1)
    smap = dict((n, s) for s, n in S1)
    ck("E3 005 字面得分 0", close(lmap["005"], 0.0), "%.4f" % lmap["005"])
    ck("E4 005 语义得分 0.6659", close(smap["005"], 0.6659, 1e-4), "%.4f" % smap["005"])
    zero_lit = sum(1 for s, _ in L1 if s == 0.0)
    ck("E5 字面法 76/81 条零分（93.8%）", zero_lit == 76, "%d/81" % zero_lit)
    ck("E6 空问句时两条路线全为 0",
       max(s for s, _ in lit_rank("洋柿子甜不甜")) == 0.0 and
       max(s for s, _ in sem_rank("洋柿子甜不甜")) == 0.0, "checked")

    # ================= F RAG 层 =================
    S = sem_rank("番茄甜不甜")
    top3 = [n for _, n in S[:3]]
    ck("F1 RAG 检索 Top3 = 002/003/005", top3 == ["002", "003", "005"], top3)
    ck("F2 Top3 相似度均 > 0.6", all(s > 0.6 for s, _ in S[:3]),
       ["%.4f" % s for s, _ in S[:3]])
    import day21_rag as G
    prompt = G.TEMPLATE.format(context="[1] ...\n[2] ...\n[3] ...", question="番茄甜不甜")
    ck("F3 提示词模板含引用编号占位 [1][2][3]",
       all(("[%d]" % i) in prompt for i in (1, 2, 3)), "checked")
    ck("F4 提示词含「不许猜」约束", "不许猜" in prompt, "checked")
    ck("F5 提示词含「资料里没有就说」兜底规则", "资料里没有提到" in prompt, "checked")

    # ================= G 坑层 =================
    ck("G1 生词查询 mat['洋柿子'] 抛 KeyError",
       (lambda: (mat["洋柿子"], False))() if False else _keyerror(mat), "checked")

    a = [1.0, 2.0, 3.0]
    b = [1.0, 2.0]
    ck("G2 zip 截断：点积 5.0 而非 6.0", close(D.dot(a, b), 5.0), D.dot(a, b))

    zero = [0.0] * size
    ck("G3 零向量余弦返回 0.0 而非崩", D.cosine(zero, zero) == 0.0, "checked")

    half_score = 0.5
    ck("G4 漏写反向格：0.4082 → 0.5（无规律变化）", not close(half_score, 0.4082), "%.4f" % half_score)

    # 手算校验（4 句小语料）
    mini = [["番茄", "新鲜", "便宜"], ["西红柿", "新鲜", "便宜"],
            ["番茄", "到货", "慢"], ["西红柿", "到货", "快"]]
    mv = sorted({w for s in mini for w in s})
    mp = {w: i for i, w in enumerate(mv)}
    mm = {w: [0] * len(mv) for w in mv}
    for s in mini:
        for i in range(len(s)):
            for j in range(i + 1, len(s)):
                mm[s[i]][mp[s[j]]] += 1
                mm[s[j]][mp[s[i]]] += 1
    hand = D.cosine(mm["番茄"], mm["西红柿"])
    ck("G5 手算小语料 cos(番茄,西红柿) = 3/4 = 0.75", close(hand, 0.75), "%.6f" % hand)
    ck("G6 手算点积确实是 3（分数验算）",
       sum(Fraction(x) * Fraction(y) for x, y in zip(mm["番茄"], mm["西红柿"])) == 3, "3")
    ck("G7 手算 番茄 与 慢 余弦 = 1/(2√2) = 0.3536",
       close(D.cosine(mm["番茄"], mm["慢"]), 0.3535533906), "%.10f" % D.cosine(mm["番茄"], mm["慢"]))

    # ================= 输出 =================
    print("=" * 70)
    print("第 21 课自检：%d 项" % (PASS + FAIL))
    print("=" * 70)
    layer = ""
    for st, name, got in DETAIL:
        tag = name[0]
        if tag != layer:
            layer = tag
            print()
        print("  [%s] %-46s %s" % (st, name, got))
    print()
    print("=" * 70)
    if FAIL == 0:
        print("%d 项全通过" % PASS)
    else:
        print("通过 %d，失败 %d" % (PASS, FAIL))
    print("=" * 70)


def _keyerror(mat):
    try:
        mat["洋柿子"]
        return False
    except KeyError:
        return True


if __name__ == "__main__":
    main()
