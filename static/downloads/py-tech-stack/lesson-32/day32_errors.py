# -*- coding: utf-8 -*-
"""
day32_errors.py —— 第 32 课·七个坑（收官项目最容易翻车的地方）

    坑 1  业务动作词盲区：「我要退款」被当成留言反馈，没人去办
    坑 2  空分词：「还行吧」→ 词表里一个词都切不出 → 只能靠先验硬判差评
    坑 3  缺参数硬跑：任务少了 addr → 工具查「addr」失败 → 静默少一段答案
    坑 4  clean_text 会把订单号转小写：A1024 → a1024，再查表就查不到
    坑 5  未登录词静默消失：「车厘子」被切成单字丢掉，关键词里永远没有它
    坑 6  语料内检索的假高分：自己跟自己比 1.0000；新留言 5 条里 3 条低于 0.60
    坑 7  JSON 忘 ensure_ascii=False：中文全变 \\uXXXX，文件胖一大圈
运行：python day32_errors.py
"""
import json

import day18_data as D18
import day31_agent as A31
import day32_assistant as AS
import day32_feedback as FB
import day32_router as R
from day16_clean import clean_text
from day30_data import ORDERS


def pit1():
    print("=" * 72)
    print("坑 1  业务动作词盲区：「我要退款」走去了哪条路")
    print("=" * 72)
    text = "我要退款"
    r = R.route(text)
    rec = AS.handle("P1", text)
    print("  输入：%s" % text)
    print("  路由：%s（%s）" % (r["route"], r["why"]))
    print("  回复：%s" % rec["reply"])
    print("  问题：用户要「办事」，系统只「登记」；「退款」是业务动作词，却不在规则 1~6 里。")
    print("  修法：把「退款 / 补发 / 投诉 / 转人工」登记成 clarify 或人工工单，别让它落进情感模型。\n")


def pit2():
    print("=" * 72)
    print("坑 2  空分词：「还行吧」被硬塞进情感模型")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    for text in ("还行吧", "你好，在吗？"):
        r = A.analyze(text)
        print("  %s → 分词 %s ｜ 情感 %s（%.3f / %.3f）｜ 关键词 %d 个 ｜ 堆 %s" % (
            text, r["tokens"], r["sentiment"], r["good_score"], r["bad_score"],
            len(r["keywords"]), r["cluster"]))
    print("  问题：没有词时，总分 = 先验（好评 -0.629 vs 差评 -0.762）→ 只靠「好评条数多」硬判好评，")
    print("        两边只差 0.133，却照样输出一个像模像样的结论。")
    print("  修法：路由先拦（空分词 → chat / 反问），模型层不做「没证据的判决」。\n")


def pit3():
    print("=" * 72)
    print("坑 3  缺参数硬跑：任务少了 addr 会怎样")
    print("=" * 72)
    bad_task = {"id": "P3", "intent": "cost_and_stock", "product": "土豆",
                "q": "土豆多少钱"}          # 故意不写 addr
    res = A31.run_task(bad_task)
    tools = [t["tool"] for t in res["trace"] if t["kind"] == "call"]
    fails = [t for t in res["trace"] if t["kind"] == "call" and not t["ok"]]
    print("  任务：%s" % bad_task)
    print("  轨迹工具链：%s" % " → ".join(tools))
    print("  失败步：%s" % (["%s(%s) %s" % (t["tool"], t["arg"], t["result"]) for t in fails] or "无"))
    print("  最终：stop_by=%s  n_steps=%d  答案 %d 段：%s" % (
        res["stop_by"], res["n_steps"], len(res["answer"]), res["answer"]))
    print("  问题：ok=%s、stop_by=%s，看着像成功，其实少了一段运费 —— 静默失败。" % (
        res["ok"], res["stop_by"]))
    print("  根因：day31_data.resolve_val 找不到 addr 时把字符串 'addr' 当字面量传给了工具。")
    # 正确做法：build_task 先校验
    try:
        import day32_task as TK
        TK.build_task("P3", {"intent": "cost_and_stock", "params": {"product": "土豆"},
                             "text": "土豆多少钱"})
    except ValueError as e:
        print("  正确做法：build_task 提前拦住 → ValueError: %s\n" % e)


def pit4():
    print("=" * 72)
    print("坑 4  clean_text 会把订单号转小写")
    print("=" * 72)
    raw = "订单A1024的鸡蛋少了一盒"
    washed = clean_text(raw)
    print("  原文        ：%s" % raw)
    print("  clean_text 后：%s" % washed)
    print("  ORDERS 的键 ：%s" % list(ORDERS))
    print("  直接查表 'A1024' in washed → %s（查不到！）" % ("A1024" in washed))
    print("  正确做法：find_order 先 upper() 再找 → %s" % R.find_order(raw))
    print("  教训：清洗函数是给「文本分析」用的，查编号/单号别让它把大小写改掉。\n")


def pit5():
    print("=" * 72)
    print("坑 5  未登录词静默消失：「车厘子很新鲜，满意。」")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    text = "车厘子很新鲜，满意。"
    r = A.analyze(text)
    print("  分词  ：%s（「车厘子」不在词典 → 切成单字 → 被 len<2 过滤掉）" % r["tokens"])
    print("  关键词：%s" % " / ".join("%s %.3f" % (w, s) for w, s in r["keywords"]))
    print("  在 70 词词表里？%s" % {w: (w in A.vocab) for w in ("车厘子", "新鲜", "满意")})
    print("  教训：词表外的词 = 不存在；要么加词典（第 18 课作业 1），要么承认看不见它。\n")


def pit6():
    print("=" * 72)
    print("坑 6  语料内检索的假高分：自比 1.0000，新留言可没这么高")
    print("=" * 72)
    A = FB.FeedbackAnalyzer()
    inside = A.analyze("包装结实，苹果一个没压坏，放心。")
    print("  语料内 025 的 Top1：%s(%.4f) ← 自己跟自己比，必然 1.0" % (
        inside["similar"][0]["num"], inside["similar"][0]["sim"]))
    news = ["苹果有点小，但是很甜，价格便宜。", "鸡蛋破了两个，包装太薄了。",
            "团长辛苦了，回复很及时。", "今天天气不错，出门散步。", "车厘子很新鲜，满意。"]
    sims = []
    for t in news:
        s = A.analyze(t)["similar"][0]
        sims.append(s["sim"])
        print("  新留言：%s → Top1 %s(%.4f)" % (t, s["num"], s["sim"]))
    print("  阈值 0.60 下：语料内 8/8 全过（1.0000），新留言 5 条只有 %d 条过。" % (
        sum(1 for x in sims if x >= 0.60)))
    print("  教训：阈值要在「没见过的留言」上定，别拿语料内的高分骗自己。\n")


def pit7():
    print("=" * 72)
    print("坑 7  JSON 忘写 ensure_ascii=False")
    print("=" * 72)
    rec = AS.handle("M03", "番茄还有货吗？")
    good = json.dumps(rec, ensure_ascii=False)
    bad = json.dumps(rec, ensure_ascii=True)
    print("  ensure_ascii=False：%d 字符，开头 %s" % (len(good), good[:46]))
    print("  ensure_ascii=True ：%d 字符，开头 %s" % (len(bad), bad[:46]))
    print("  差距：%.2f 倍（中文被转成 \\uXXXX，人打开看不懂）" % (len(bad) / len(good)))
    print("  教训：第 10 课的老坑，到收官项目还会再犯；写 JSON 一律 ensure_ascii=False。\n")


def pit8():
    print("=" * 72)
    print("坑 8  办事词和评价词打架：「苹果很新鲜，价格便宜，满意。」")
    print("=" * 72)
    text = "苹果很新鲜，价格便宜，满意。"
    tokens = D18.tokenize18(text)
    old_hit = "价格" in text and bool(tokens)     # 旧规则 6：有「价格」就当办事
    print("  句子：%s" % text)
    print("  分词：%s（含评价词「新鲜」「满意」）" % " ".join(tokens))
    print("  若规则 6 不设守卫：句中有「价格」→ 直接判成 clarify（把夸奖当成了问价）")
    print("  现在（加守卫后）：route = %s（%s）" % (
        R.route(text)["route"], R.route(text)["why"]))
    print("  守卫条件：is_opinion = 有评价词 且 能切出关键词 → 跳过规则 6 去走反馈")
    print("  反面检查：真正的反问句「送到小区要运费吗？」→ %s（守卫没把该拦的放跑）" % (
        R.route("送到小区要运费吗？")["route"]))
    print("  教训：规则词表一定会撞车；每加一条规则，都要拿「容易误伤」的句子回归一遍。\n")


if __name__ == "__main__":
    pit1()
    pit2()
    pit3()
    pit4()
    pit5()
    pit6()
    pit7()
    pit8()
