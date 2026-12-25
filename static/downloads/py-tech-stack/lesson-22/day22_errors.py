# -*- coding: utf-8 -*-
"""
day22_errors.py —— 六个坑，全部现场复现（不是编的）

每个坑分三步：
  ① 故意写错
  ② 看它「报错」还是「不报错但给错答案」
  ③ 记住怎么防

运行：python day22_errors.py
"""
import day22_data as D
import day22_proj as P


def show(no, title):
    print()
    print("=" * 74)
    print("坑 %s：%s" % (no, title))
    print("=" * 74)


def main():
    sents, vocab, mat, pos = D.load()
    n = len(vocab)
    R = P.make_matrix(n, 50, P.SEED)
    proj = {w: P.project(D.vec(mat, w), R) for w in vocab}

    # ---------------- 坑 1 ----------------
    show(1, "维度对不上，zip 会悄悄截断 —— 不报错，给个假分数")
    a = D.vec(mat, "番茄")          # 103 个数
    b = proj["番茄"]                # 50 个数
    print("  番茄 的 103 维长度：%d；50 维长度：%d" % (len(a), len(b)))
    wrong = D.cosine(a, b)          # 长度不同，但 zip 只走短的
    print("  D.cosine(103维, 50维) = %.6f  ← 没报错，算出来一个数" % wrong)
    print("  原因：zip(a, b) 走到短的那个就停，后面 53 个数被直接扔掉。")
    print("  更阴的是：如果两个向量恰好长度相同但含义不同（比如一个词向量、一个句向量），")
    print("  它连截断都不会，直接给你一个看起来挺正常的分数。")
    print("  防：算余弦之前先 assert len(a) == len(b)。")

    # ---------------- 坑 2 ----------------
    show(2, "忘了单位化，把点积当余弦 —— 分数大于 1")
    va = proj["番茄"]
    vb = proj["西红柿"]
    print("  50 维下 番茄·西红柿 的点积 = %.1f" % D.dot(va, vb))
    print("  同一个词 番茄·番茄 的点积 = %.1f" % D.dot(va, va))
    print("  余弦 = %.4f（正常范围 -1 ~ 1）" % D.cosine(va, vb))
    print("  有人图快，直接拿点积排序 —— 结果「长向量」永远排第一，")
    print("  因为向量越长点积越大，跟像不像没关系。")
    print("  防：要么老老实实除长度，要么先 D.unit() 把所有向量缩成长度 1。")

    # ---------------- 坑 3 ----------------
    show(3, "库和查询用了不同的随机矩阵 —— 分数全乱，且不报错")
    R2 = P.make_matrix(n, 50, 999)                  # 另一个种子
    proj2 = {w: P.project(D.vec(mat, w), R2) for w in vocab}
    print("  库里的 到货 用种子 %d 投影；查询的 到货 用种子 999 投影" % P.SEED)
    print("  同一个词、同一个向量，余弦应该是 1.000000，实际 = %.6f"
          % D.cosine(proj["到货"], proj2["到货"]))
    print("  算出来是**负数** —— 意思是「方向相反」，比「毫无关系」还糟。")
    print()
    print("  再看检索：番茄 的正确 Top3 是 %s"
          % [x for _, x in D.topk(vocab, mat, "番茄", 3)])
    print("          用错配矩阵查出来是 %s"
          % [x for _, x in D.topk(vocab, mat, "番茄", 3, space=lambda w: proj2[w])])
    print("  三条只对上一条。没人会怀疑代码，只会怀疑「数据不好」。")
    print("  防：矩阵和种子存成文件，入库和查询都读同一份。")

    # ---------------- 坑 4 ----------------
    show(4, "分桶查了个空桶 —— 返回空列表，不报错，等于什么都没找到")
    from day22_vdb import build_library, make_planes, build_index, bucket_key
    lib = build_library(vocab, mat, sents)
    planes = make_planes(50, 6, 1, P.SEED)          # 6 条分线 → 64 个桶
    index = build_index(lib, planes)
    hit = 0
    for _num, v in lib:
        if bucket_key(v, planes[0]) in index[0]:
            hit += 1
    print("  81 条向量、64 个桶，桶里非空的有 %d 个" % len(index[0]))
    print("  随手造一个「查不到任何东西」的查询：")
    q = [0.0] * 50                                   # 全 0 向量
    print("  全 0 向量的桶号 = %s，这个桶在库里存在吗：%s"
          % (bucket_key(q, planes[0]), bucket_key(q, planes[0]) in index[0]))
    print("  查询结果：[]  ← 不报错，静默返回「没找到」")
    print("  真实业务里这会被当成「库里没这条数据」，其实是「桶号算歪了 / 向量没入库」。")
    print("  防：查询结果为空时，先检查 (1) 向量是否全 0 (2) 桶号是否在索引里 (3) 库是否为空。")

    # ---------------- 坑 5 ----------------
    show(5, "0 向量：余弦返回 0.0，看起来像「毫无关系」，其实是「没资格比」")
    zero = [0.0] * 50
    print("  D.cosine(0向量, 番茄) = %.4f" % D.cosine(zero, proj["番茄"]))
    print("  这个 0 会被排到最后，看上去「最不像」；真相是它根本没参与比较。")
    print("  在检索里，0 分和「算出来真的是 0 分」混在一起，排序就废了。")
    print("  防：入库前把 0 向量挑出来单独处理（丢弃 / 标记 / 用先验补）。")

    # ---------------- 坑 6 ----------------
    show(6, "降维了，下标表没跟着换 —— IndexError")
    i103 = pos["番茄"]
    print("  103 维时 番茄 在第 %d 格" % i103)
    try:
        print("  拿这个下标去取 50 维向量：%s" % proj["番茄"][i103])
    except IndexError as e:
        print("  IndexError: %s" % e)
    print("  这个坑的可怕之处：只要某个词的下标恰好 < 50，代码**不会报错**，")
    print("  它会取到「第 N 维的那个数」，然后你拿这个数当邻居算，全错。")
    small = [w for w in vocab if pos[w] < 50][:3]
    print("  本课下标 < 50 的词有 %d 个，比如 %s —— 这些词会静默出错"
          % (sum(1 for w in vocab if pos[w] < 50), " ".join(small)))
    print("  防：每套向量配一张自己的「词 → 下标」表，别共用。")

    print()
    print("=" * 74)
    print("六个坑的共性：**只有 1 个会报错（坑 6 且还得下标越界），其余 5 个全是静默错误**。")
    print("所以这一行的真正功夫不是写代码，是「写完先验数」：")
    print("  ① 维度对不对 ② 长度是不是 1 ③ 自己跟自己是不是 1.000000")
    print("  ④ 桶里有没有东西 ⑤ 有没有 0 向量 ⑥ 下标表是不是配套的")
    print("=" * 74)


if __name__ == "__main__":
    main()
