# -*- coding: utf-8 -*-
"""
day32_check.py —— 第 32 课·自检：把收官项目的关键数字逐条对一遍

分六组：数据 / 路由 / 反馈专线 / 办事专线 / 总调度与落盘 / 对照实验
任何一条对不上就打印 ×，最后汇总「N / N 项通过」。
运行：python day32_check.py
"""
import json
import os

import day32_data as D
import day32_router as R
import day32_feedback as FB
import day32_task as TK
import day32_assistant as AS
import day32_compare as C
from day32_feedback import FeedbackAnalyzer

HERE = os.path.dirname(os.path.abspath(__file__))
PASS = []
FAIL = []


def ck(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("  ✓ %s" % name)
    else:
        FAIL.append(name)
        print("  × %s  %s" % (name, detail))


print("=" * 72)
print("一、数据（day32_data）")
print("=" * 72)
ck("消息 19 条", len(D.MESSAGES) == 19, len(D.MESSAGES))
rc = D.route_counts()
ck("办事 8 / 反馈 8 / 反问 1 / 闲聊 2",
   rc["task"] == 8 and rc["feedback"] == 8 and rc["clarify"] == 1 and rc["chat"] == 2, dict(rc))
ck("办事意图覆盖 5 种", len({m["gold_intent"] for m in D.MESSAGES if m["gold_route"] == "task"}) == 5)
ck("反馈好评 5 / 差评 3", sum(1 for m in D.MESSAGES if m["gold_label"] == "好评") == 5
   and sum(1 for m in D.MESSAGES if m["gold_label"] == "差评") == 3)
try:
    D.get_message("M99")
    ck("get_message 不存在的编号报 KeyError", False)
except KeyError:
    ck("get_message 不存在的编号报 KeyError", True)

print()
print("=" * 72)
print("二、路由（day32_router）")
print("=" * 72)
ok = 0
for m in D.MESSAGES:
    r = R.route(m["text"])
    ok += (r["route"] == m["gold_route"]
           and (m["gold_intent"] is None or r["intent"] == m["gold_intent"]))
ck("19 条路由全对", ok == 19, ok)
r4 = R.route(D.get_message("M04")["text"])
ck("M04 → with_retry（西瓜→番茄→小区）",
   r4["intent"] == "with_retry" and r4["params"] == {
       "bad_product": "西瓜", "product": "番茄", "addr": "小区", "fallback_product": "番茄"}, r4["params"])
r5 = R.route(D.get_message("M05")["text"])
ck("M05 → order_and_freight（A1024 / 公司）",
   r5["intent"] == "order_and_freight" and r5["params"] == {"order_id": "A1024", "addr": "公司"},
   r5["params"])
r8 = R.route(D.get_message("M08")["text"])
ck("M08 → order_and_freight（A1025 / 小区）",
   r8["intent"] == "order_and_freight" and r8["params"] == {"order_id": "A1025", "addr": "小区"},
   r8["params"])
ck("M09 → clarify", R.route(D.get_message("M09")["text"])["route"] == "clarify")
ck("空字符串 → clarify", R.route("")["route"] == "clarify")
ck("小写订单号也能认出：a1024 → A1024",
   R.find_order("订单 a1024 到哪了") == "A1024")
ck("单独「点赞」→ chat（礼貌词分支）", R.route("点赞")["route"] == "chat")
ck("带「谢谢」的长句仍走反馈",
   R.route("今天的蔬菜很新鲜，谢谢团长，下次还买。")["route"] == "feedback")

print()
print("=" * 72)
print("三、反馈专线（day32_feedback）")
print("=" * 72)
A = FeedbackAnalyzer()
ck("语料 40 / 训练 30 / 测试 10", len(A.rows) == 40 and len(A.test_rows) == 10)
ck("词表 70", len(A.vocab) == 70, len(A.vocab))
ck("6 堆条数 [11,9,6,6,4,4]",
   [len(c) for c in A.clusters] == [11, 9, 6, 6, 4, 4], [len(c) for c in A.clusters])
ck("堆1 好评 2 / 差评 9", A.cluster_info[1]["好评"] == 2 and A.cluster_info[1]["差评"] == 9)
ck("堆3 团长服务·缺货含 007/021/004/026/032/035",
   A.cluster_info[3]["nums"] == ["007", "021", "004", "026", "032", "035"], A.cluster_info[3]["nums"])
r025 = A.analyze("包装结实，苹果一个没压坏，放心。")
ck("025 分词 4 个", r025["tokens"] == ["包装", "苹果", "压坏", "放心"], r025["tokens"])
ck("025 判差评（模型判错）", r025["sentiment"] == "差评")
ck("025 分数 -18.078 / -17.085",
   abs(r025["good_score"] + 18.078) < 0.001 and abs(r025["bad_score"] + 17.085) < 0.001,
   (r025["good_score"], r025["bad_score"]))
ck("025 关键词第 1 是放心 0.9989",
   r025["keywords"][0][0] == "放心" and abs(r025["keywords"][0][1] - 0.9989) < 0.0002,
   r025["keywords"][0])
ck("025 最像 025(1.0000) / 006(0.6628) / 037(0.6335)",
   [s["num"] for s in r025["similar"]] == ["025", "006", "037"]
   and abs(r025["similar"][1]["sim"] - 0.6628) < 0.0002,
   [(s["num"], round(s["sim"], 4)) for s in r025["similar"]])
ck("025 归 堆1，平均相似 0.2702",
   r025["cluster"] == 1 and abs(r025["cluster_avg"] - 0.2702) < 0.0002, r025["cluster_avg"])
r_empty = A.analyze("还行吧")
ck("空分词：好评 -0.629 / 差评 -0.762，堆 None",
   r_empty["tokens"] == [] and abs(r_empty["good_score"] + 0.6286) < 0.001
   and abs(r_empty["bad_score"] + 0.7621) < 0.001 and r_empty["cluster"] is None)
r_che = A.analyze("车厘子很新鲜，满意。")
ck("未登录词「车厘子」消失：分词只剩 新鲜/满意", r_che["tokens"] == ["新鲜", "满意"], r_che["tokens"])

print()
print("=" * 72)
print("四、办事专线（day32_task）")
print("=" * 72)
m04 = D.get_message("M04")
out4 = TK.run_task_text("M04", R.route(m04["text"]))
ck("M04 走 4 步并正常收尾",
   out4["res"]["n_steps"] == 4 and out4["res"]["stop_by"] == "finish",
   (out4["res"]["n_steps"], out4["res"]["stop_by"]))
ck("M04 回答 3 段（失败那步不入账）", len(out4["res"]["answer"]) == 3, out4["res"]["answer"])
ck("M04 回答首段是番茄价格", out4["res"]["answer"][0] == "查价格(番茄)=番茄 五元 一斤")
try:
    TK.build_task("X", {"intent": "cost_and_stock", "params": {"product": "土豆"}, "text": "x"})
    ck("build_task 缺 addr 抛 ValueError", False)
except ValueError:
    ck("build_task 缺 addr 抛 ValueError", True)
out3 = TK.run_task_text("M03", R.route("番茄还有货吗？"))
ck("M03 一步收尾：番茄 还剩 十份",
   out3["res"]["n_steps"] == 1 and out3["reply"] == "查库存(番茄)=番茄 还剩 十份", out3["reply"])

print()
print("=" * 72)
print("五、总调度与落盘（day32_assistant）")
print("=" * 72)
recs, met = AS.batch(write=True)
ck("路由 19/19", met["route_ok"] == 19, met["route_ok"])
ck("办事 8/8", met["task_ok"] == 8 and met["task"] == 8, (met["task_ok"], met["task"]))
ck("反馈情感 7/8（错 M10）",
   met["fb_ok"] == 7 and met["fb"] == 8
   and [r["id"] for r in recs if r["route"] == "feedback"
        and r["detail"]["sentiment"] != D.get_message(r["id"])["gold_label"]] == ["M10"])
ck("闲聊/反问 3/3", met["chat_ok"] == 3 and met["chat"] == 3)
m10 = [r for r in recs if r["id"] == "M10"][0]
ck("M10 回复含「差评」与「堆1」", "差评" in m10["reply"] and "堆1" in m10["reply"])
m09 = [r for r in recs if r["id"] == "M09"][0]
ck("M09 回复是反问（含「还缺信息」）", "还缺信息" in m09["reply"])
m18 = [r for r in recs if r["id"] == "M18"][0]
ck("M18 回复是兜底话术（含「我可以帮您」）", "我可以帮您" in m18["reply"])
ck("报告文件已写出", os.path.exists(os.path.join(HERE, "助手报告.md")))
ck("记录 JSON 已写出", os.path.exists(os.path.join(HERE, "助手记录.json")))
data = json.load(open(os.path.join(HERE, "助手记录.json"), encoding="utf-8"))
ck("JSON 有 19 条记录 + metrics", len(data["records"]) == 19 and data["metrics"]["route_ok"] == 19)
md = open(os.path.join(HERE, "助手报告.md"), encoding="utf-8").read()
ck("报告含「19 / 19」与「7 / 8」", "19 / 19" in md and "7 / 8" in md)
ck("JSON 中文未被转义（直接能读）", "番茄还有货吗" in json.dumps(data, ensure_ascii=False)
   and "\\u756a" not in open(os.path.join(HERE, "助手记录.json"), encoding="utf-8").read())

print()
print("=" * 72)
print("六、对照实验（day32_compare）")
print("=" * 72)
import io
import contextlib


def quiet(fn):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        v = fn()
    return v, buf.getvalue()


v1, _ = quiet(C.exp1_route_order)
v2, _ = quiet(C.exp2_no_router)
v3, _ = quiet(C.exp3_leak)
v4, _ = quiet(C.exp4_1nn)
v5, _ = quiet(C.exp5_threshold)
v6, _ = quiet(C.exp6_cluster_label)
ck("实验1 错序后路由 17/19", v1 == 17, v1)
ck("实验2 非反馈被硬判 7 条", v2 == 7, v2)
ck("实验3 留出 9/10、自测 39/40", v3 == (9, 39), v3)
ck("实验4 1-NN 留一 5/10", v4 == 5, v4)
ck("实验5 阈值 0.50 拒答 2 条", sum(1 for x in v5 if x < 0.50) == 2, [round(x, 4) for x in v5])
ck("实验6 堆号多数票 29/40", v6 == 29, v6)

print()
print("=" * 72)
print("自检结果：%d / %d 项通过，失败 %d 项" % (len(PASS), len(PASS) + len(FAIL), len(FAIL)))
if FAIL:
    print("失败项：", FAIL)
print("=" * 72)
