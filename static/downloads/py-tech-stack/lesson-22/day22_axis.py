# -*- coding: utf-8 -*-
"""
day22_axis.py —— 第一层降维：人定 4 个格子（103 维 → 4 维）

思路一句话：
  原来一个词有 103 个坐标（每个坐标 = 跟某个词的共现次数），
  现在我不管具体是哪个词，只问「这堆词总共跟它一起出现过几次」，
  于是 103 个坐标被压成 4 个：售后 / 物流 / 品质 / 口感。

为什么先做这一版？
  因为它是「降维」最笨、最好懂、又能手算的样子。
  看懂这一版，再看随机投影（机器自己定的格子）就不会慌。

运行：python day22_axis.py
"""
import day22_data as D

ANCHORS = ["番茄", "西红柿", "退款", "退钱", "到货", "新鲜", "压坏", "挤坏"]


def axis_vector(mat, pos, word, axes=None):
    """
    把一个词的 103 维向量，压成 4 维。
    第 k 个数 = 这个词跟「第 k 条轴里所有词」的共现次数之和。
    轴里某个词如果不在词表里（pos 查不到），直接跳过，不报错。
    """
    if axes is None:
        axes = D.AXES
    if word not in mat:
        return None
    row = mat[word]
    out = []
    for name in D.AXIS_NAMES:
        total = 0
        for m in axes[name]:
            j = pos.get(m)              # 用 get，查不到给 None，不抛 KeyError
            if j is not None:
                total += row[j]
        out.append(total)
    return [float(x) for x in out]


def main():
    sents, vocab, mat, pos = D.load()

    print("=" * 78)
    print("第一层降维：103 个格子 → 4 个我自己看得懂的格子")
    print("=" * 78)
    print("四条轴：")
    for name in D.AXIS_NAMES:
        print("  %s（%d 词）：%s" % (name, len(D.AXES[name]), " ".join(D.AXES[name])))

    # ---- 1. 摊开看：一个词的 4 维坐标是怎么算出来的 ----
    print()
    print("=" * 78)
    print("一、摊开算：番茄 的 4 个坐标")
    print("=" * 78)
    row = mat["番茄"]
    for name in D.AXIS_NAMES:
        parts = []
        total = 0
        for m in D.AXES[name]:
            j = pos.get(m)
            c = row[j] if j is not None else 0
            if c:
                parts.append("%s×%d" % (m, c))
                total += c
        print("  %s 轴 = %s = %d"
              % (name, " + ".join(parts) if parts else "0（一个都没有）", total))

    # ---- 2. 4 维坐标表 ----
    print()
    print("=" * 78)
    print("二、8 个词的 4 维坐标（103 个数 → 4 个数）")
    print("=" * 78)
    print("  %-6s %6s %6s %6s %6s   长度" % tuple(["词"] + D.AXIS_NAMES))
    print("  " + "-" * 46)
    for w in ANCHORS:
        v = axis_vector(mat, pos, w)
        print("  %-6s %6.0f %6.0f %6.0f %6.0f   %.4f"
              % (w, v[0], v[1], v[2], v[3], D.l2(v)))

    # ---- 3. 余弦还准不准 ----
    print()
    print("=" * 78)
    print("三、压成 4 维以后，余弦还准不准？")
    print("=" * 78)
    print("  %-16s %10s %10s" % ("词对", "103 维", "4 维"))
    print("  " + "-" * 40)
    pairs = [("番茄", "西红柿"), ("退款", "退钱"), ("压坏", "挤坏"),
             ("番茄", "退款"), ("到货", "退款"), ("新鲜", "压坏")]
    for a, b in pairs:
        c103 = D.cosine(D.vec(mat, a), D.vec(mat, b))
        c4 = D.cosine(axis_vector(mat, pos, a), axis_vector(mat, pos, b))
        print("  %-16s %10.4f %10.4f" % ("%s ↔ %s" % (a, b), c103, c4))

    # ---- 4. 邻居榜还准不准 ----
    print()
    print("=" * 78)
    print("四、邻居榜：103 维 vs 4 维，前 5 名重合几个")
    print("=" * 78)
    space4 = lambda w: axis_vector(mat, pos, w)
    hit_sum = 0
    for w in ANCHORS:
        t103 = [x for _, x in D.topk(vocab, mat, w, 5)]
        t4 = [x for _, x in D.topk(vocab, mat, w, 5, space=space4)]
        hit = len(set(t103) & set(t4))
        hit_sum += hit
        print("  %-6s 103维：%s" % (w, " ".join(t103)))
        print("  %-6s   4维：%s   （重合 %d/5）" % ("", " ".join(t4), hit))
    print()
    print("  8 个锚词平均重合 %.2f / 5 = %.0f%%" % (hit_sum / len(ANCHORS), 100 * hit_sum / len(ANCHORS) / 5))

    # ---- 5. 代价：有多少词被压成了「原点」 ----
    print()
    print("=" * 78)
    print("五、这一版的代价：信息被压掉了多少")
    print("=" * 78)
    zeros = [w for w in vocab if D.l2(axis_vector(mat, pos, w)) == 0]
    print("  坐标全是 0 的词：%d / %d（%.1f%%）—— 这些词在 4 维空间里没法比"
          % (len(zeros), len(vocab), 100 * len(zeros) / len(vocab)))
    print("  全 0 的词举例：%s" % " ".join(zeros[:14]))
    groups = {}
    for w in vocab:
        key = tuple(axis_vector(mat, pos, w))
        groups.setdefault(key, []).append(w)
    big = sorted(groups.items(), key=lambda kv: -len(kv[1]))[:3]
    print()
    print("  4 维坐标完全一样的词（撞在同一个点上）：")
    for key, ws in big:
        print("    (%s) → %d 个词：%s" % (", ".join("%.0f" % x for x in key), len(ws), " ".join(ws[:10])))
    print()
    print("  结论：4 维能保住「大类」（售后/物流/品质/口感），但保不住「细分」。")
    print("        想要既少又不丢，就得让机器自己去找格子 —— 下一节：随机投影。")


if __name__ == "__main__":
    main()
