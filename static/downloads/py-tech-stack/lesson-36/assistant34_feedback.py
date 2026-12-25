# -*- coding: utf-8 -*-
"""
assistant34/feedback.py —— 第 34 课重构：原 day32_feedback.py 搬进包（相对导入 data）

把一条留言丢进来，依次过五道工序，全部复用前面课的老零件：
    ① 分词     tokenize18（第 16 课清洗 + 第 18 课扩展词典）
    ② 情感     day18 朴素贝叶斯（30 条训练、10 条测试，留出 9/10）
    ③ 关键词   day17 TF-IDF（语料 40 条的 idf，词只认 70 词词表）
    ④ 相似检索 余弦相似度（第 17 课）找 40 条里最像的 3 条
    ⑤ 主题堆   第 20 课层次聚类第 34 轮喊停的 6 堆 → 看它「平均最像哪一堆」

五道工序都是「读」：不改任何文件、不训练任何新东西。
运行：python day32_feedback.py   （体检 + 分析 025 那条）
"""
import math
from collections import Counter

# 第 36 课：7 个老模块已搬进 assistant34/legacy/，全部改成包内相对导入
from .legacy import day18_data as D18
from .legacy import day18_predict as P18
from .legacy import day18_train as T18
from .legacy import day20_data as D20
from .legacy import day20_cluster as C20
from .legacy.day17_data import doc_freq, compute_idf
from .legacy.day17_tfidf import compute_tf, compute_tfidf

HERE_STOP_AT = 34            # 第 20 课定的：合到第 34 轮喊停 → 6 堆


def snapshot(history, n, stop_after):
    """把合并历史重放一遍，合到第 stop_after 轮就停，返回当前所有堆（成员下标）"""
    clusters = [[i] for i in range(n)]
    for step, d, left, right, merged in history:
        if step > stop_after:
            break
        for idx in [c for c in clusters if c == left or c == right]:
            clusters.remove(idx)
        clusters.append(merged)
    return clusters


class FeedbackAnalyzer:
    """反馈专线：初始化一次，之后每条留言都能 analyze()"""

    def __init__(self):
        # ---------- 语料 40 条（编号、原文、标签）----------
        self.rows = D18.load_corpus()
        self.text_of = {num: text for num, text, _ in self.rows}
        self.label_of = {num: label for num, _, label in self.rows}

        # ---------- ② 情感模型：30 条训练（固定种子 42，和第 18 课完全一样）----------
        train_rows, self.test_rows = D18.split_data(self.rows)
        self.nb = T18.train(train_rows)

        # ---------- ③④ 向量：复用第 20 课的 40×70 TF-IDF 矩阵 ----------
        m = D20.build_matrix()
        self.nums = m["nums"]          # 40 个编号
        self.docs = m["docs"]          # 40 条分词
        self.vocab = m["vocab"]        # 70 个词
        self.vectors = m["vectors"]    # 40 行 × 70 列
        idf = compute_idf(doc_freq(self.docs), len(self.docs))
        self.idf = idf

        # ---------- ⑤ 聚类：第 20 课层次聚类，第 34 轮喊停 ----------
        n = len(self.nums)
        dist = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                d = D20.distance(self.vectors[i], self.vectors[j])
                dist[i][j] = d
                dist[j][i] = d
        self.history = C20.agglomerate(dist, n, link="average")
        raw = snapshot(self.history, n, HERE_STOP_AT)
        # 排序规则写死：条数多的在前；条数相同按「最小成员下标」排 → 每次运行堆号不变
        raw.sort(key=lambda c: (-len(c), c[0]))
        self.clusters = raw                       # [[下标...], ...] 6 堆
        self.cluster_of = {}                      # 语料下标 → 堆号 1..6
        for k, members in enumerate(raw, 1):
            for i in members:
                self.cluster_of[i] = k
        self.cluster_info = {}                    # 堆号 → 条数 / 好评数 / 差评数 / 成员编号
        for k, members in enumerate(raw, 1):
            nums = [self.nums[i] for i in members]
            cnt = Counter(self.label_of[x] for x in nums)
            self.cluster_info[k] = {"size": len(nums), "好评": cnt["好评"], "差评": cnt["差评"],
                                    "nums": nums}

    # ---------- 工具：余弦（第 17 课原样）----------
    @staticmethod
    def cosine(a, b):
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        if na == 0 or nb == 0:
            return 0.0
        return sum(x * y for x, y in zip(a, b)) / (na * nb)

    def analyze(self, text):
        """一条留言 → 五道工序的结果字典"""
        # ① 分词
        tokens = D18.tokenize18(text)

        # ② 情感（和 day18_predict 同一个函数）
        label, good_score, bad_score, _ = P18.predict(self.nb, text)

        # ③ 关键词：tf 的分母用「这条的全部词数」；词不在 70 词词表里就没有 idf
        tf = compute_tf(tokens)
        row = compute_tfidf(tf, self.idf)
        keywords = sorted([(w, s) for w, s in row.items() if s > 0],
                          key=lambda kv: -kv[1])[:3]

        # ④ 相似检索：把这条也铺成 70 维向量，和 40 条逐条算余弦
        vec = [row.get(w, 0.0) for w in self.vocab]
        sims = [self.cosine(vec, v) for v in self.vectors]
        order = sorted(range(len(sims)), key=lambda i: -sims[i])
        similar = [{"num": self.nums[i], "sim": sims[i],
                    "label": self.label_of[self.nums[i]],
                    "text": self.text_of[self.nums[i]]} for i in order[:3]]

        # ⑤ 主题堆：对每一堆算「和堆内成员的平均相似度」，取最高的那堆
        cluster_id, cluster_avg = None, 0.0
        if any(vec):                                    # 空向量不进堆（全是 0 没法定）
            best = None
            for k, members in enumerate(self.clusters, 1):
                avg = sum(sims[i] for i in members) / len(members)
                if best is None or avg > best[0] + 1e-12:
                    best = (avg, k)
            cluster_avg, cluster_id = best

        return {
            "text": text, "tokens": tokens,
            "sentiment": label, "good_score": good_score, "bad_score": bad_score,
            "keywords": keywords, "vector": vec, "similar": similar,
            "cluster": cluster_id, "cluster_avg": cluster_avg,
            "cluster_name": D.CLUSTER_NAMES.get(cluster_id, "未归类"),
            "cluster_size": self.cluster_info[cluster_id]["size"] if cluster_id else 0,
        }


from . import data as D   # 第 34 课：改成包内相对导入（不再需要延迟导入）


if __name__ == "__main__":
    A = FeedbackAnalyzer()
    print("语料 %d 条 ｜ 训练 %d / 测试 %d ｜ 词表 %d" % (
        len(A.rows), len(A.rows) - len(A.test_rows), len(A.test_rows), len(A.vocab)))
    print()
    print("6 堆（第 34 轮喊停，按条数排序）：")
    for k in range(1, 7):
        info = A.cluster_info[k]
        print("  堆%d %-12s %2d 条（好评 %2d / 差评 %2d）：%s" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            ",".join(info["nums"])))
    print()
    demo = "包装结实，苹果一个没压坏，放心。"
    r = A.analyze(demo)
    print("分析示例：%s" % demo)
    print("  分词  ：%s" % " ".join(r["tokens"]))
    print("  情感  ：%s（好评 %.3f / 差评 %.3f）" % (r["sentiment"], r["good_score"], r["bad_score"]))
    print("  关键词：%s" % " / ".join("%s %.4f" % (w, s) for w, s in r["keywords"]))
    print("  相似  ：%s" % " / ".join("%s %.4f" % (s["num"], s["sim"]) for s in r["similar"]))
    print("  主题堆：堆%d %s（平均相似度 %.4f，共 %d 条）" % (
        r["cluster"], r["cluster_name"], r["cluster_avg"], r["cluster_size"]))
