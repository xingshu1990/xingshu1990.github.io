# -*- coding: utf-8 -*-
"""
day32_compare.py —— 第 32 课·六组对照实验（每组只改一个东西，看数字怎么变）

    实验 1  路由顺序：先问「订单」 vs 把「运费」抢到前面 → 看哪两条办事被误伤
    实验 2  路由关掉、全走反馈：11 条非反馈消息被硬塞进情感模型会怎样
    实验 3  训练集 30 条 vs 40 条：留出 90% vs 自测 100%（泄漏长什么样）
    实验 4  1-NN 检索当分类器（留一法）vs 朴素贝叶斯 90%
    实验 5  相似度阈值拒答：5 条新留言（含 1 条毫不相干的）在各阈值下拒几条
    实验 6  拿「堆号」当情感标签：72.5% vs 90%（聚类不认态度）
运行：python day32_compare.py
"""
import day32_assistant as AS
import day32_data as D
import day32_feedback as FB
import day32_router as R
import day18_data as D18
import day18_predict as P18
import day18_train as T18
from day32_feedback import FeedbackAnalyzer


def exp1_route_order():
    print("=" * 72)
    print("实验 1  路由顺序：把「运费」规则挪到「订单」前面会怎样")
    print("=" * 72)

    def wrong_route(text):
        """故意写错的顺序：先看「运费/送到」，再看订单"""
        if ("运费" in text or "送到" in text) and not any(p in text for p in R.PRODUCTS):
            return "clarify", None
        r = R.route(text)
        return r["route"], r["intent"]

    good = 0
    for m in D.MESSAGES:
        rt, it = wrong_route(m["text"])
        ok = rt == m["gold_route"] and (m["gold_intent"] is None or it == m["gold_intent"])
        good += ok
        if not ok:
            print("  × %s 应为 %s/%s，错序后变成 %s/%s  ← %s" % (
                m["id"], m["gold_route"], m["gold_intent"], rt, it, m["text"]))
    print("  正确顺序：19 / 19；错序后：%d / 19（掉了 %d 条）" % (good, 19 - good))
    print("  教训：规则路由是「单行道」，最具体的规则必须放最前面。\n")
    return good


def exp2_no_router():
    print("=" * 72)
    print("实验 2  路由关掉、19 条全塞给反馈专线（情感模型 + 检索）")
    print("=" * 72)
    A = FeedbackAnalyzer()
    non_fb = [m for m in D.MESSAGES if m["gold_route"] != "feedback"]
    empty_kw = 0
    for m in non_fb:
        r = A.analyze(m["text"])
        kw = len(r["keywords"])
        empty_kw += (kw == 0)
        top1 = r["similar"][0]
        print("  %s [应为 %-8s] 情感=%-2s 关键词=%d 个 最像=%s(%.3f) 堆=%s" % (
            m["id"], m["gold_route"], r["sentiment"], kw,
            top1["num"], top1["sim"], r["cluster"] or "-"))
    print()
    print("  11 条非反馈消息里：关键词为空的 %d 条；其余 %d 条都被硬判了好评/差评。" % (
        empty_kw, len(non_fb) - empty_kw))
    print("  教训：模型不会说「这不该我管」。没有路由，它会把办事请求也硬判成好评/差评。\n")
    return len(non_fb) - empty_kw


def exp3_leak():
    print("=" * 72)
    print("实验 3  训练集 30 条（留出） vs 训练集 40 条（自测 = 泄漏）")
    print("=" * 72)
    rows = D18.load_corpus()
    tr, te = D18.split_data(rows)
    m30 = T18.train(tr)
    _, _, ok30 = P18.evaluate(m30, te)
    m40 = T18.train(rows)
    _, _, ok40 = P18.evaluate(m40, rows)
    print("  训练 30 条 → 留出 10 条：%d / 10 = %.1f%%（第 18 课的数字）" % (ok30, ok30 * 10))
    print("  训练 40 条 → 同一批 40 条：%d / 40 = %.1f%%  ← 自己考自己，必然虚高" % (
        ok40, ok40 / 40 * 100))
    print("  教训：训练集接近 100%%（这次 97.5%%，只错 025 那条）不是好消息，是警报；")
    print("        报成绩必须报「没见过的数据」。\n")
    return ok30, ok40


def exp4_1nn():
    print("=" * 72)
    print("实验 4  拿「最像的那条留言的标签」当预测（1-NN，留一法）")
    print("=" * 72)
    A = FeedbackAnalyzer()
    rows = D18.load_corpus()
    _, te = D18.split_data(rows)
    num_idx = {n: i for i, n in enumerate(A.nums)}
    ok = 0
    for num, text, label in te:
        r = A.analyze(text)
        # 留一法：跳过自己那条，取剩下的最像
        cand = [s for s in r["similar"] if s["num"] != num]
        # similar 只取了 Top3，若自己不在 Top3 之外被挤掉也没关系
        if len(cand) < 1:
            cand = sorted(
                [{"num": n, "sim": A.cosine(r["vector"], A.vectors[num_idx[n]])}
                 for n in A.nums if n != num], key=lambda x: -x["sim"])[:1]
        pred = cand[0]["label"]
        hit = pred == label
        ok += hit
        print("  %s 真实=%-2s 最近邻=%s(%.3f, %s) → %s %s" % (
            num, label, cand[0]["num"], cand[0]["sim"], pred,
            "✓" if hit else "×", text[:20]))
    print()
    print("  1-NN 留一：%d / 10 = %.1f%%；朴素贝叶斯留出：9 / 10 = 90.0%%" % (ok, ok * 10))
    print("  教训：检索能找「像的」，但判态度要靠学出来的词权重；两件事别混。\n")
    return ok


def exp5_threshold():
    print("=" * 72)
    print("实验 5  低置信拒答：新留言的最高相似度低于阈值就不硬归堆")
    print("=" * 72)
    A = FeedbackAnalyzer()
    news = [
        ("N1", "苹果有点小，但是很甜，价格便宜。"),
        ("N2", "鸡蛋破了两个，包装太薄了。"),
        ("N3", "团长辛苦了，回复很及时。"),
        ("N4", "今天天气不错，出门散步。"),
        ("N5", "车厘子很新鲜，满意。"),
    ]
    res = []
    for nid, text in news:
        r = A.analyze(text)
        top1 = r["similar"][0]
        res.append(top1["sim"])
        print("  %s 最高相似=%.4f 最像=%s 堆=%s 关键词=%s | %s" % (
            nid, top1["sim"], top1["num"], r["cluster"] or "-",
            " ".join(w for w, _ in r["keywords"]) or "（无）", text))
    for th in (0.20, 0.30, 0.50):
        reject = [news[i][0] for i, s in enumerate(res) if s < th]
        print("  阈值 %.2f → 拒答 %d / 5：%s" % (
            th, len(reject), "、".join(reject) if reject else "无"))
    print("  教训：阈值是「业务旋钮」——调高少犯错但多拒答，调低多回答但容易硬凑。\n")
    return res


def exp6_cluster_label():
    print("=" * 72)
    print("实验 6  拿「堆号多数票」当情感标签，准确率多少")
    print("=" * 72)
    A = FeedbackAnalyzer()
    ok = 0
    for k in range(1, 7):
        info = A.cluster_info[k]
        guess = "好评" if info["好评"] >= info["差评"] else "差评"
        ok += max(info["好评"], info["差评"])
        print("  堆%d %-12s %2d 条（好评 %2d / 差评 %2d）→ 多数票猜「%s」，对 %d 条" % (
            k, D.CLUSTER_NAMES[k], info["size"], info["好评"], info["差评"],
            guess, max(info["好评"], info["差评"])))
    print()
    print("  堆号多数票：%d / 40 = %.1f%%；朴素贝叶斯留出：9 / 10 = 90.0%%" % (
        ok, ok / 40 * 100))
    print("  教训：聚类按「用词」分堆，不按「态度」分堆；堆号只能当主题，不能当标签。\n")
    return ok


if __name__ == "__main__":
    exp1_route_order()
    exp2_no_router()
    exp3_leak()
    exp4_1nn()
    exp5_threshold()
    exp6_cluster_label()
