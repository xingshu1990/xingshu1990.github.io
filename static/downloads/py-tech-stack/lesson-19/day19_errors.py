# -*- coding: utf-8 -*-
"""
day19_errors.py —— 第 19 课：7 个必踩的坑，全部现场复现
每个坑都用 try/except 抓住，把「真实的报错原文」打印出来，再给出改法。
运行：python day19_errors.py
"""
from collections import Counter
from day19_data import load_sentences
from day19_graph import build_graph
from day19_textrank import textrank


def line(title):
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


# ---------- 坑 1：孤立词 → 除零 ----------
def pit1():
    line("坑 1：有人连着一个「自己谁都不认识」的词 → ZeroDivisionError")
    graph = {"苹果": {"包装": 1, "孤词": 1}, "包装": {"苹果": 1}, "孤词": {}}
    try:
        for w in graph:
            for nb, weight in graph[w].items():
                total = sum(graph[nb].values())     # 孤词没邻居 → total = 0
                _ = weight / total                  # ← 炸在这里
    except ZeroDivisionError as e:
        print("真实报错：ZeroDivisionError: %s" % e)
    print()
    print("为什么会这样：苹果 连着 孤词，轮到 nb='孤词' 时 sum({}.values()) = 0，0 不能当除数。")
    print("注意：只遍历 孤词 自己是不会炸的（它没有邻居，循环体一次都不执行），")
    print("      炸的是「别人指向它」的那一次——所以这种 bug 往往在你加了新数据后才出现。")
    print("改法：除以 total 之前先 if total == 0: continue")
    total = sum(graph["孤词"].values())
    print("验证：sum(graph['孤词'].values()) = %d → 跳过它，不参与投票" % total)


# ---------- 坑 2：KeyError ----------
def pit2():
    line("坑 2：图里没有这个词，却去取它的邻居 → KeyError")
    graph = {"苹果": {"包装": 1}, "包装": {"苹果": 1}}
    try:
        print(graph["退款"])
    except KeyError as e:
        print("真实报错：KeyError: %s" % e)
    print()
    print("改法 A（先问一句）：if '退款' in graph:")
    print("改法 B（要默认值）：graph.get('退款', {})  → 返回 %s" % graph.get("退款", {}))
    print("注意：这和 dict 那节课一样——方括号取值，键不存在就报错；get 不报错但给默认值。")


# ---------- 坑 3：忘写 (1-d) ----------
def pit3():
    line("坑 3：公式漏了「保底分 (1-d)」→ 分数全部塌成 0")
    graph = {"苹果": {"包装": 1}, "包装": {"苹果": 1}, "孤岛": {}}
    # 错误版：只有 d × 票，没有 (1-d)
    score = {w: 1.0 for w in graph}
    for _ in range(50):
        new = {}
        for w in graph:
            v = 0.0
            for nb, wt in graph[w].items():
                t = sum(graph[nb].values())
                if t == 0:
                    continue
                v += wt / t * score[nb]
            new[w] = 0.85 * v            # ← 少了 (1 - d)
        score = new
    print("漏写 (1-d) 跑 50 轮：%s" % {k: round(v, 10) for k, v in score.items()})
    print("总分 = %.10f（本该是 3.0）" % sum(score.values()))
    print()
    print("为什么：每轮总分 = 0.85 × 上轮总分，越乘越小，50 轮后基本归零。")
    print("这就是 (1-d) 的作用：它不是装饰，是给每个词「不被饿死」的保底分。")
    print("对照：加上 (1-d) 后，" + str({k: round(v, 6) for k, v in textrank(graph, verbose=False)[0].items()}))


# ---------- 坑 4：边只加一半 ----------
def pit4():
    line("坑 4：只加单向边（忘了反向）→ 不报错，但排名全错")
    sents = load_sentences()
    g_und = build_graph(sents, directed=False)
    g_dir = build_graph(sents, directed=True)
    a, _ = textrank(g_und, verbose=False)
    b, _ = textrank(g_dir, verbose=False)
    print("无向图（正确）前 3：%s" % "、".join("%s %.3f" % (w, s) for w, s in sorted(a.items(), key=lambda kv: -kv[1])[:3]))
    print("有向图（错）  前 3：%s" % "、".join("%s %.3f" % (w, s) for w, s in sorted(b.items(), key=lambda kv: -kv[1])[:3]))
    print()
    print("有向图里「只出现在句子最后一个词」会拿到 0 票（没人指向它），分数掉到底。")
    print("教训：这类 bug 不抛异常，只能靠「结果合不合理」发现——所以每课都要有自检脚本。")


# ---------- 坑 5：边遍历边改字典 ----------
def pit5():
    line("坑 5：遍历图的时候往里加新词 → RuntimeError")
    graph = {"苹果": {"包装": 1}}
    try:
        for w in graph:
            graph.setdefault("新词", {})    # ← 边遍历边加键
    except RuntimeError as e:
        print("真实报错：RuntimeError: %s" % e)
    print()
    print("改法：先把要加的词收集到列表，遍历完再统一加；或者用 list(graph) 复制一份键再遍历。")
    graph2 = {"苹果": {"包装": 1}}
    for w in list(graph2):
        graph2.setdefault("新词", {})
    print("用 list(graph) 后正常结束，节点：%s" % list(graph2))


# ---------- 坑 6：window 传错类型 ----------
def pit6():
    line("坑 6：window 传了字符串 → TypeError")
    try:
        sents = [("X", ["苹果", "包装"])]
        build_graph(sents, window="5")
    except TypeError as e:
        print("真实报错：TypeError: %s" % e)
    print()
    print("原因：min(i+1+window, n) 里 window 是字符串，数字加字符串不合法。")
    print("改法：window = int(window)，或者干脆别从 input() 直接传（input 拿到的是文字）。")


# ---------- 坑 7：拿分数做相等比较 ----------
def pit7():
    line("坑 7：用 == 比较分数 → 看起来该相等，其实不相等")
    sents = load_sentences()
    g = build_graph(sents)
    s1, _ = textrank(g, verbose=False)
    s2, _ = textrank(g, verbose=False)
    print("两次跑出来的 退款 分数：%.17f / %.17f" % (s1["退款"], s2["退款"]))
    print("s1['退款'] == s2['退款'] → %s（同一段程序跑两遍，过程完全一样，所以相等）" % (s1["退款"] == s2["退款"]))
    print()
    print("但拿它跟课文里打印的 6 位小数比：")
    print("s1['退款'] == 2.803311 → %s" % (s1["退款"] == 2.803311))
    print("abs(差) = %.17f" % abs(s1["退款"] - 2.803311))
    print("abs(差) < 1e-6 → %s" % (abs(s1["退款"] - 2.803311) < 1e-6))
    print()
    print("经典现场：0.1 + 0.2 == 0.3 → %s" % (0.1 + 0.2 == 0.3))
    print("原因：小数是用二进制近似存的，0.1 存进去就已经不精确，第 16 位之后不可信。")
    print("规矩：判断两个小数「是不是一样」，一律写成 abs(a - b) < 1e-9，绝不写 ==")


if __name__ == "__main__":
    pit1()
    pit2()
    pit3()
    pit4()
    pit5()
    pit6()
    pit7()
    print()
    print("=" * 72)
    print("七个坑的共同点：只有 4 个会报错（1/2/5/6），另外 3 个（3/4/7）安静地给你错答案。")
    print("所以真正的排查顺序是：先看结果合不合理，再看代码对不对。")
    print("=" * 72)
