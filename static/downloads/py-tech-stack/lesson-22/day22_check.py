# -*- coding: utf-8 -*-
"""
day22_check.py —— 本课自检：把课文里写过的每个数字都重新验一遍

设计思路（和第 16～21 课一样）：
  不验「代码能不能跑」，验「结论对不对」。
  每一条都是「如果这条挂了，课文里哪句话就是假的」。

运行：python day22_check.py
"""
import math
import os

import day22_data as D
import day22_proj as P
import day22_lowdim as L
import day22_vdb as V
from day22_axis import axis_vector

HERE = os.path.dirname(os.path.abspath(__file__))
ok = 0
bad = []


def check(name, cond, detail=""):
    global ok
    if cond:
        ok += 1
        print("  [OK]   %s" % name)
    else:
        bad.append(name)
        print("  [FAIL] %s  %s" % (name, detail))


def near(a, b, tol=1e-4):
    return abs(a - b) <= tol


def main():
    sents, vocab, mat, pos = D.load()
    n = len(vocab)

    print("=" * 74)
    print("第 22 课自检：数据底座")
    print("=" * 74)
    check("留言 81 条", len(sents) == 81, len(sents))
    check("词表 103 个", n == 103, n)
    check("共现矩阵 10609 格", n * n == 10609)
    nz = sum(1 for w in vocab for x in mat[w] if x)
    check("非零 574 格（5.4%）", nz == 574, nz)
    check("番茄 103 维长度 3.6056", near(D.l2(D.vec(mat, "番茄")), 3.6056, 1e-3),
          D.l2(D.vec(mat, "番茄")))
    t = D.topk(vocab, mat, "番茄", 1)
    check("番茄 103 维最近邻居是 西红柿", t[0][1] == "西红柿", t)
    check("番茄↔西红柿 余弦 0.8771", near(t[0][0], 0.8771, 1e-3), t[0][0])

    print()
    print("=" * 74)
    print("自检：4 维人定轴")
    print("=" * 74)
    v4 = axis_vector(mat, pos, "番茄")
    check("番茄 4 维坐标 = (0, 2, 1, 4)", [int(x) for x in v4] == [0, 2, 1, 4], v4)
    zeros = [w for w in vocab if D.l2(axis_vector(mat, pos, w)) == 0]
    check("4 维里 15 个词被压成原点", len(zeros) == 15, len(zeros))
    c4 = D.cosine(axis_vector(mat, pos, "番茄"), axis_vector(mat, pos, "西红柿"))
    check("4 维 番茄↔西红柿 = 0.8018", near(c4, 0.8018, 1e-3), c4)
    c4b = D.cosine(axis_vector(mat, pos, "退款"), axis_vector(mat, pos, "退钱"))
    check("4 维 退款↔退钱 = 1.0000（撞成同一点）", near(c4b, 1.0, 1e-6), c4b)
    hit4 = 0
    for w in vocab:
        a = [x for _, x in D.topk(vocab, mat, w, 5)]
        b = [x for _, x in D.topk(vocab, mat, w, 5, space=lambda y: axis_vector(mat, pos, y))]
        hit4 += len(set(a) & set(b))
    check("4 维 Top5 平均重合 1.16", near(hit4 / n, 1.16, 0.02), hit4 / n)

    print()
    print("=" * 74)
    print("自检：50 维随机投影")
    print("=" * 74)
    R = P.make_matrix(n, 50, P.SEED)
    check("随机矩阵 103×50", len(R) == 103 and len(R[0]) == 50)
    check("矩阵里只有 +1/-1", all(x in (1, -1) for row in R for x in row))
    R_again = P.make_matrix(n, 50, P.SEED)
    check("同种子两次结果完全相同", R == R_again)
    R_other = P.make_matrix(n, 50, 1)
    check("换种子结果不同", R != R_other)

    errs, proj = P.all_pairs_cos_error(vocab, mat, R)
    check("词对 5253 对", len(errs) == 5253, len(errs))
    check("平均误差 0.1150", near(sum(errs) / len(errs), 0.1150, 5e-4),
          sum(errs) / len(errs))
    check("误差 <0.10 占 50.8%",
          near(100 * sum(1 for e in errs if e < 0.10) / len(errs), 50.8, 0.2))
    avg5, _ = P.top5_overlap(vocab, mat, proj)
    check("Top5 平均重合 3.47", near(avg5, 3.47, 0.03), avg5)

    v = D.vec(mat, "番茄")
    pv = P.project(v, R)
    ratio = D.l2(pv) / D.l2(v)
    check("投影后长度放大 ≈ √50 = 7.07（实测 7.53）",
          near(ratio, 7.53, 0.05), ratio)
    check("余弦对长度缩放不变（缩放后余弦不变）",
          near(D.cosine(v, D.vec(mat, "西红柿")),
               D.cosine([x * 3 for x in v], D.vec(mat, "西红柿")), 1e-9))

    print()
    print("=" * 74)
    print("自检：维数取舍（单调性）")
    print("=" * 74)
    table = {}
    for k in [4, 10, 25, 50, 80, 103]:
        Rk = P.make_matrix(n, k, P.SEED)
        ek, pk = P.all_pairs_cos_error(vocab, mat, Rk)
        ak, _ = P.top5_overlap(vocab, mat, pk)
        table[k] = (sum(ek) / len(ek), ak)
    check("4 维误差 0.3983", near(table[4][0], 0.3983, 5e-4), table[4][0])
    check("50 维误差 0.1150", near(table[50][0], 0.1150, 5e-4), table[50][0])
    check("103 维仍有 0.0776 误差（随机旋转也会扰动）",
          near(table[103][0], 0.0776, 5e-4), table[103][0])
    keys = [4, 10, 25, 50, 80, 103]
    check("维数越大误差越小（严格单调）",
          all(table[keys[i]][0] > table[keys[i + 1]][0] for i in range(len(keys) - 1)),
          [(k, round(table[k][0], 4)) for k in keys])
    check("维数越大 Top5 重合越高（严格单调）",
          all(table[keys[i]][1] < table[keys[i + 1]][1] for i in range(len(keys) - 1)),
          [(k, round(table[k][1], 2)) for k in keys])

    print()
    print("=" * 74)
    print("自检：检索对比")
    print("=" * 74)
    spaces = L.build_spaces(vocab, mat, pos)
    s1 = {"50维投影": 0, "4维轴": 0}
    s3 = {"50维投影": 0, "4维轴": 0}
    for _tag, q in L.QUERIES:
        tops = {}
        for name, wv in spaces.items():
            scored, _used, _z = L.rank(q, sents, wv)
            tops[name] = [x[1] for x in scored[:3]]
        base = tops["103维"]
        for name in ["50维投影", "4维轴"]:
            if tops[name] and base and tops[name][0] == base[0]:
                s1[name] += 1
            s3[name] += len(set(tops[name]) & set(base))
    check("50 维 Top1 一致 4/5", s1["50维投影"] == 4, s1)
    check("50 维 Top3 重合 13/15", s3["50维投影"] == 13, s3)
    check("4 维 Top1 一致 0/5", s1["4维轴"] == 0, s1)
    check("4 维 Top3 重合 7/15", s3["4维轴"] == 7, s3)

    print()
    print("=" * 74)
    print("自检：向量库分桶")
    print("=" * 74)
    lib = V.build_library(vocab, mat, sents)
    check("库 81 条 × 50 维", len(lib) == 81 and len(lib[0][1]) == 50)
    check("库内向量全部长度 1（已单位化）",
          all(near(D.l2(v), 1.0, 1e-9) for _n, v in lib))
    planes = V.make_planes(50, 4, 3, P.SEED)
    index = V.build_index(lib, planes)
    cs, h = 0, 0
    for _num, v in lib:
        got, cnt = V.search_bucketed(v, lib, planes, index)
        cs += cnt
        ans, _ = V.search_brute(v, lib)
        h += len(set(x[1] for x in got) & set(x[1] for x in ans))
    check("4位3表 平均候选 26.38", near(cs / len(lib), 26.38, 0.05), cs / len(lib))
    check("4位3表 Top3 召回 93.8%", near(100 * h / (3 * len(lib)), 93.8, 0.2),
          100 * h / (3 * len(lib)))

    cands = []
    for bits in [2, 3, 4, 5, 6]:
        pl = V.make_planes(50, bits, 1, P.SEED)
        idx = V.build_index(lib, pl)
        c = sum(V.search_bucketed(v, lib, pl, idx)[1] for _n, v in lib) / len(lib)
        cands.append(c)
    check("分线越多候选越少（严格单调）",
          all(cands[i] > cands[i + 1] for i in range(len(cands) - 1)),
          [round(x, 2) for x in cands])

    recs = []
    for tables in [1, 2, 3, 5]:
        pl = V.make_planes(50, 4, tables, P.SEED)
        idx = V.build_index(lib, pl)
        hh = 0
        for _num, v in lib:
            got, _c = V.search_bucketed(v, lib, pl, idx)
            ans, _ = V.search_brute(v, lib)
            hh += len(set(x[1] for x in got) & set(x[1] for x in ans))
        recs.append(hh / (3 * len(lib)))
    check("表越多召回越高（严格单调）",
          all(recs[i] < recs[i + 1] for i in range(len(recs) - 1)),
          [round(100 * x, 1) for x in recs])
    check("5 张表召回 98.8%", near(100 * recs[-1], 98.8, 0.2), 100 * recs[-1])

    print()
    print("=" * 74)
    print("自检：单位化与退化情形")
    print("=" * 74)
    u = D.unit(D.vec(mat, "番茄"))
    check("单位化后长度 = 1", near(D.l2(u), 1.0, 1e-9), D.l2(u))
    check("单位化后 点积 == 余弦",
          near(D.dot(u, D.unit(D.vec(mat, "西红柿"))),
               D.cosine(D.vec(mat, "番茄"), D.vec(mat, "西红柿")), 1e-9))
    check("0 向量余弦返回 0.0", D.cosine([0.0] * 50, proj["番茄"]) == 0.0)
    check("0 向量单位化不崩（原样返回）", D.unit([0.0] * 5) == [0.0] * 5)
    check("维度不同时 zip 静默截断（103 vs 50 不报错）",
          abs(D.cosine(D.vec(mat, "番茄"), proj["番茄"]) - 0.0) > 1e-9)

    print()
    print("=" * 74)
    print("自检：产物文件")
    print("=" * 74)
    rp = os.path.join(HERE, "词向量与向量库报告.md")
    check("报告文件存在", os.path.exists(rp))
    if os.path.exists(rp):
        txt = open(rp, encoding="utf-8").read()
        check("报告含「103 → 50」章节", "随机投影 103 → 50" in txt)
        check("报告含分桶召回表", "Top3 召回" in txt)

    print()
    print("=" * 74)
    total = ok + len(bad)
    print("自检结果：%d / %d 通过" % (ok, total))
    if bad:
        print("未通过：%s" % bad)
    else:
        print("全部通过 —— 课文里写的每个数字都对得上。")
    print("=" * 74)


if __name__ == "__main__":
    main()
