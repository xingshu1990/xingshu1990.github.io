# -*- coding: utf-8 -*-
"""
day31_check.py —— 第 31 课自检：把课文里所有关键数字用断言钉死

跑法：python day31_check.py
全过打印「自检 N 项全通过」；有错就 AssertionError 指出哪条。
"""
import json

import day30_data as D30
import day30_tools as T
import day31_agent as A
import day31_data as D
import day31_handcalc as H
import day31_planner as P

ok = 0


def chk(cond, label):
    global ok
    assert cond, "✗ " + label
    ok += 1
    print("  ✓ " + label)


print("=" * 60)
print("第31课自检")
print("=" * 60)

# ---- 底座复用 ----
chk(len(D30.SCHEMA) == 4, "工具表复用第30课：4 个工具")
chk(len(D.TASKS) == 5, "复合任务 5 条")
chk(len(D.TEST_TASKS) == 2, "留出任务 2 条")
chk(D.plan_len("cost_and_stock") == 3, "cost_and_stock 模板 3 步")
chk(D.plan_len("cheapest") == 2, "cheapest 模板 2 步")

# ---- 五任务轨迹 ----
r1 = A.run_task(D.get_task("T1"))
chk(r1["n_steps"] == 3, "T1 走 3 步")
chk(r1["stop_by"] == "finish", "T1 正常收尾")
chk(len(r1["answer"]) == 3, "T1 答案 3 段")
chk("土豆 三斤 十元" in r1["answer"][0], "T1 第1段是价格结果")
chk("乡下 运费 十元" in r1["answer"][2], "T1 第3段是运费结果")

r2 = A.run_task(D.get_task("T2"))
chk(r2["n_steps"] == 2 and len(r2["answer"]) == 2, "T2 两步比价")
chk("苹果 六元 一斤" in r2["answer"][0], "T2 苹果价格对")
chk("鸡蛋 八元 一斤" in r2["answer"][1], "T2 鸡蛋价格对")

r3 = A.run_task(D.get_task("T3"))
chk(r3["n_steps"] == 1 and len(r3["answer"]) == 1, "T3 单步查库存")
chk("番茄 还剩 十份" in r3["answer"][0], "T3 库存结果对")

r4 = A.run_task(D.get_task("T4"))
calls4 = [x for x in r4["trace"] if x["kind"] == "call"]
chk(r4["n_steps"] == 4, "T4 走 4 步（含 1 次失败重试）")
chk(sum(1 for x in calls4 if not x["ok"]) == 1, "T4 恰 1 次失败")
chk(calls4[0]["arg"] == {"商品": "西瓜"}, "T4 先查西瓜（不存在）")
chk(calls4[1]["arg"] == {"商品": "番茄"}, "T4 改道查番茄")
chk(len(r4["answer"]) == 3, "T4 答案只记 3 段成功结果")
chk(all("西瓜" not in a for a in r4["answer"]), "T4 答案不含失败结果")

r5 = A.run_task(D.get_task("T5"))
chk(r5["n_steps"] == 2 and "A1024" in r5["answer"][0], "T5 查订单+运费")

# ---- 护栏 ----
chk(A.run_task(D.get_task("T1"), max_steps=2)["stop_by"] == "max_steps",
    "max_steps=2 截断 T1")
chk(A.run_task(D.get_task("T1"), max_steps=3)["stop_by"] == "finish",
    "max_steps=3 够 T1（收尾不占额度）")
r4n = A.run_task(D.get_task("T4"), max_retry=0, max_steps=4)
chk(r4n["stop_by"] == "max_steps" and len(r4n["answer"]) == 0,
    "关重试：反复查西瓜到步数耗尽，空手而归")
chk(all(x["arg"] == {"商品": "西瓜"}
        for x in r4n["trace"] if x["kind"] == "call"), "关重试：始终不换路")

# ---- 手算 ----
chk(abs(H.chain_success(0.9, 3) - 0.729) < 1e-9, "0.9^3=0.729")
chk(abs(H.with_retry(0.9, 1) - 0.99) < 1e-9, "重试1次 0.9→0.99")
chk(abs(H.with_retry(0.5, 2) - 0.875) < 1e-9, "0.5 重试2次=0.875")

# ---- 分发器契约 ----
res_bad = T.call_tool({"tool": "查价格", "args": {"商品": "西瓜"}})
chk(res_bad["ok"] is False and res_bad["stage"] == "执行", "call_tool 失败返回字典不抛异常")
res_ok = T.call_tool({"tool": "算运费", "args": {"地址": "乡下"}})
chk(res_ok["ok"] is True and res_ok["tokens"] == ["乡下", "运费", "十元"],
    "call_tool 成功带 tokens")

# ---- 留出集泛化 ----
e1 = A.run_task(D.TEST_TASKS[0])
chk(e1["n_steps"] == 3 and e1["stop_by"] == "finish", "留出 E1 三步收尾")
chk("鸡蛋 八元 一斤" in e1["answer"][0], "留出 E1 价格结果对")
e2 = A.run_task(D.TEST_TASKS[1])
chk(e2["n_steps"] == 2 and e2["stop_by"] == "finish", "留出 E2 两步收尾")

print("-" * 60)
print("自检 %d 项全通过" % ok)
