# -*- coding: utf-8 -*-
"""
day17_check.py —— 第 17 课自检脚本：跑完前面的脚本后，用代码验算一遍
运行：python day17_check.py
"""
import math
import os
from day17_data import load_docs, build_vocab, doc_freq, compute_idf, make_pos, to_vector
from day17_tfidf import compute_tf, compute_tfidf
from day17_similar import dot, norm, cosine

ok = 0
bad = 0


def check(title, cond, detail=""):
    global ok, bad
    if cond:
        ok += 1
        print("[通过] %s  %s" % (title, detail))
    else:
        bad += 1
        print("[失败] %s  %s" % (title, detail))


pairs = load_docs()
names = [n for n, _ in pairs]
docs = [t for _, t in pairs]
vocab = build_vocab(docs)
pos = make_pos(vocab)
df = doc_freq(docs)
idf = compute_idf(df, len(docs))

print("=" * 66)
print("第 17 课自检：%d 条留言 / %d 个词" % (len(docs), len(vocab)))
print("=" * 66)

# ---------- 1. 数据结构 ----------
check("留言条数", len(docs) == 12, "实际 %d" % len(docs))
check("词典无重复", len(vocab) == len(set(vocab)), "实际 %d 个" % len(vocab))
check("词典已排序", vocab == sorted(vocab))
check("每条留言至少 1 个词", all(len(t) >= 1 for t in docs),
      "最短 %d 个词" % min(len(t) for t in docs))

# ---------- 2. 向量 ----------
v0 = to_vector(docs[0], pos, len(vocab))
check("向量长度=词典大小", len(v0) == len(vocab), "%d = %d" % (len(v0), len(vocab)))
check("向量非零格数=该条词种数", sum(1 for x in v0 if x > 0) == len(set(docs[0])),
      "%d 格" % sum(1 for x in v0 if x > 0))
check("向量求和=该条词总数", sum(v0) == len(docs[0]), "%d = %d" % (sum(v0), len(docs[0])))

# ---------- 3. TF ----------
tfs = [compute_tf(t) for t in docs]
check("每条 TF 之和=1.0", all(abs(sum(tf.values()) - 1.0) < 1e-9 for tf in tfs),
      "最大误差 %.2e" % max(abs(sum(tf.values()) - 1.0) for tf in tfs))
check("空文档 TF 返回空字典", compute_tf([]) == {})

# ---------- 4. IDF ----------
check("df 不超过总条数", all(1 <= d <= len(docs) for d in df.values()),
      "df 最大 %d" % max(df.values()))
check("df 越大 idf 越小（同 N 下单调）",
      all((df[a] < df[b]) == (idf[a] > idf[b]) for a in df for b in df if df[a] != df[b]))
check("idf 最小值 ≥ 1（因为加了 1）", min(idf.values()) >= 1.0, "最小 %.4f" % min(idf.values()))
check("df=总条数时 idf 正好=1", all(abs(idf[w] - 1.0) < 1e-9 for w in df if df[w] == len(docs)))
check("'退款' 的 df 与手算一致", df["退款"] == 5, "df = %d" % df["退款"])
check("'退款' 的 IDF 与手算一致", abs(idf["退款"] - 1.8755) < 1e-4, "%.4f" % idf["退款"])

# ---------- 5. TF-IDF ----------
tfidf = [compute_tfidf(tf, idf) for tf in tfs]
total = {}
for row in tfidf:
    for w, s in row.items():
        total[w] = total.get(w, 0.0) + s
top1 = max(total, key=total.get)
check("TF-IDF 总分第一名", top1 == "退款", "第一名 %s = %.4f" % (top1, total[top1]))
check("所有 TF-IDF 分数 > 0", all(s > 0 for row in tfidf for s in row.values()))
check("TF-IDF 分数不超过 TF 最大值（因 idf 有上限）",
      all(s <= max(tf.values()) * max(idf.values()) + 1e-9 for tf, row in zip(tfs, tfidf) for s in row.values()))

# ---------- 6. 向量运算 ----------
check("自己和自己比 = 1.0", abs(cosine(v0, v0) - 1.0) < 1e-12, "%.12f" % cosine(v0, v0))
check("和全零向量比 = 0.0", cosine(v0, [0.0] * len(vocab)) == 0.0)
check("余弦值落在 0~1（留浮点容差）", all(
    -1e-9 <= cosine(to_vector(docs[i], pos, len(vocab)), to_vector(docs[j], pos, len(vocab))) <= 1.0 + 1e-9
    for i in range(len(docs)) for j in range(len(docs))),
    "最大值 %.16f" % max(cosine(to_vector(docs[i], pos, len(vocab)), to_vector(docs[j], pos, len(vocab)))
                       for i in range(len(docs)) for j in range(len(docs))))
check("点积交换律", abs(dot([1, 2, 3], [4, 5, 6]) - dot([4, 5, 6], [1, 2, 3])) < 1e-12)
check("长度公式 √14", abs(norm([1, 2, 3]) - math.sqrt(14)) < 1e-12, "%.4f" % norm([1, 2, 3]))

# ---------- 7. 产出文件 ----------
for fn in ("TFIDF表.csv", "TFIDF报告.md"):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), fn)
    check("产出文件 %s" % fn, os.path.exists(p) and os.path.getsize(p) > 100,
          "%d 字节" % (os.path.getsize(p) if os.path.exists(p) else 0))

print("-" * 66)
print("合计：通过 %d 项，失败 %d 项" % (ok, bad))
print("结论：%s" % ("全部通过，本课数字可信" if bad == 0 else "有失败项，需检查"))
