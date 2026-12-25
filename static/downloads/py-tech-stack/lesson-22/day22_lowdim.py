# -*- coding: utf-8 -*-
"""
day22_lowdim.py —— 降维之后，检索还能不能用

上一节只证明了「余弦差不多」。可我们要的不是余弦，是**检索**：
问一句话，把 81 条留言里最像的 3 条捞出来。

本脚本让三个空间同台比赛：
  空间 A：103 维原版（第 21 课）
  空间 B：50 维随机投影（本课）
  空间 C：4 维人定轴（本课第一节）

比三件事：
  ① Top1 是不是同一条（和 A 对齐）
  ② Top3 三条是不是同一批
  ③ 有多少条留言「一句话都算不出分」（向量变成 0）

运行：python day22_lowdim.py
"""
import day22_data as D
import day21_data as D21
from day22_proj import make_matrix, project
from day22_axis import axis_vector

QUERIES = [
    ("Q1", "番茄甜不甜"),
    ("Q2", "退钱三天了还没到账"),
    ("Q3", "什么时候到货"),
    ("Q4", "压坏了能赔吗"),
    ("Q5", "西红柿便宜吗"),
]

K = 50
SEED = 20261212


def sent_vec(tokens, word_vec):
    """
    句向量 = 这条留言所有词向量加起来 ÷ 词数。
    词向量取不到（None 或 0 向量）就跳过 —— 这是第 21 课 skip_oov 的做法。
    """
    acc = None
    used = 0
    for t in tokens:
        v = word_vec(t)
        if v is None or D.l2(v) == 0:
            continue
        if acc is None:
            acc = [0.0] * len(v)
        for i, x in enumerate(v):
            acc[i] += x
        used += 1
    if acc is None:
        return None, 0
    return [x / used for x in acc], used


def build_spaces(vocab, mat, pos):
    """把三个空间的「词 -> 向量」函数准备好"""
    R = make_matrix(len(vocab), K, SEED)
    proj = {w: project(D.vec(mat, w), R) for w in vocab}
    return {
        "103维": lambda w: D.vec(mat, w),
        "50维投影": lambda w: proj.get(w),
        "4维轴": lambda w: axis_vector(mat, pos, w),
    }


def rank(query, sents, word_vec):
    """返回 ([(分数, 编号), ...] 从大到小, 查询用了几个词, 零分条数)"""
    q_tokens = D21.tokenize21(query)
    qv, used = sent_vec(q_tokens, word_vec)
    if qv is None:
        return [], 0, len(sents)
    scored = []
    zeros = 0
    for num, toks in sents:
        sv, _ = sent_vec(toks, word_vec)
        if sv is None:
            scored.append((0.0, num))
            zeros += 1
            continue
        c = D.cosine(qv, sv)
        if c == 0.0:
            zeros += 1
        scored.append((c, num))
    scored.sort(reverse=True)
    return scored, used, zeros


def main():
    sents, vocab, mat, pos = D.load()
    text_of = {n: "".join(t) for n, t in sents}
    spaces = build_spaces(vocab, mat, pos)

    print("=" * 80)
    print("降维之后，检索还能不能用（81 条留言，5 个问句，三个空间）")
    print("=" * 80)
    print("三个空间：103 维原版 / %d 维随机投影 / 4 维人定轴" % K)
    print()

    summary = []
    for tag, q in QUERIES:
        print("=" * 80)
        print("%s  %s" % (tag, q))
        print("=" * 80)
        tops = {}
        for name, wv in spaces.items():
            scored, used, zeros = rank(q, sents, wv)
            if not scored:
                print("  %-8s 查询词一个都没进空间 → 全 0，检索失效" % name)
                tops[name] = []
                continue
            top3 = [(s, n) for s, n in scored[:3]]
            tops[name] = [n for _, n in top3]
            print("  %-8s 用词 %d，零分 %2d/%d 条" % (name, used, zeros, len(sents)))
            for s, n in top3:
                print("        %.4f  %s  %s" % (s, n, text_of[n]))
        base = tops.get("103维", [])
        for name in ["50维投影", "4维轴"]:
            t = tops.get(name, [])
            same1 = 1 if t and base and t[0] == base[0] else 0
            same3 = len(set(t) & set(base))
            print("  对比 %-8s Top1 一致：%s   Top3 重合：%d/3"
                  % (name, "是" if same1 else "否", same3))
            summary.append((name, same1, same3))
        print()

    print("=" * 80)
    print("五句汇总")
    print("=" * 80)
    for name in ["50维投影", "4维轴"]:
        rows = [r for r in summary if r[0] == name]
        s1 = sum(r[1] for r in rows)
        s3 = sum(r[2] for r in rows)
        print("  %-8s Top1 一致 %d/%d，Top3 重合 %d/%d（%.0f%%）"
              % (name, s1, len(rows), s3, 3 * len(rows), 100 * s3 / (3 * len(rows))))

    print()
    print("结论：")
    print("  1. 50 维投影基本能顶替 103 维：Top3 重合约九成，而内存省一半。")
    print("  2. 4 维轴不行：Top1 经常换人，Top3 重合很低，还一堆零分。")
    print("  3. 原因不是「4 比 50 小」，而是 4 维把不同的词压到同一个点上（上一节已实测）。")
    print("  4. 所以真实系统都用 100～300 维：既省，又不至于把词挤成一团。")


if __name__ == "__main__":
    main()
