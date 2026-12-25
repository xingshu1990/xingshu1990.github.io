# -*- coding: utf-8 -*-
"""
assistant34/task.py —— 第 34 课重构：原 day32_task.py 搬进包（相对导入 router / data）

第 31 课的入口是「一条已经拆好的任务字典」（TASKS 里那 5 条）：
    {"id":"T1","intent":"cost_and_stock","product":"土豆","addr":"乡下",...}
现实里用户不会递字典，只会说人话：
    「我要买土豆送到乡下，一共要多少钱？还有货吗？」
本文件干两件事：
    ① build_task()：把路由抽出来的参数，装成第 31 课认识的「任务字典」
    ② run_task_text()：交给 day31_agent.run_task 跑，再把答案拼成人话
不重写规划器、不重写循环、不重写工具 —— 全部复用。
运行：python day32_task.py   （把 8 条办事消息跑一遍）
"""
from .legacy import day31_agent as A31         # 第 36 课：老模块已搬进 assistant34/legacy/
from .legacy import day31_data as D31
from . import router as R

# 每种意图「必须带哪些参数」，缺一个就交不出差（和 day31_data.PLANS 一一对应）
REQUIRED = {
    "cost_and_stock": ["product", "addr"],
    "cheapest": ["product", "product2"],
    "stock_check": ["product"],
    "with_retry": ["bad_product", "product", "addr"],
    "order_and_freight": ["order_id", "addr"],
}


def build_task(mid, r):
    """
    路由结果 r（route == "task"）→ 第 31 课格式的任务字典。
    参数不够就抛 ValueError —— 宁可当场报错，也不要带着半截参数去跑工具。
    """
    intent = r["intent"]
    if intent not in REQUIRED:
        raise ValueError("不认识的意图：%s" % intent)
    params = dict(r["params"])
    missing = [k for k in REQUIRED[intent] if k not in params]
    if missing:
        raise ValueError("%s 缺少参数：%s" % (intent, missing))

    task = {"id": mid, "intent": intent, "q": r.get("text", "")}
    task.update(params)
    if intent == "with_retry" and "fallback_product" not in task:
        task["fallback_product"] = task["product"]     # 失败时的退路：换回正常商品
    return task


def run_task_text(mid, r, max_steps=8, max_retry=1):
    """自然语言（经路由）→ 跑完多步 Agent → 返回结果字典"""
    task = build_task(mid, r)
    res = A31.run_task(task, max_steps=max_steps, max_retry=max_retry)
    reply = "；".join(res["answer"]) if res["answer"] else "（没查到可用信息）"
    return {"task": task, "res": res, "reply": reply}


if __name__ == "__main__":
    from . import data as D
    print("=" * 72)
    print("8 条办事消息 → 任务字典 → 第 31 课 Agent 跑完")
    print("=" * 72)
    ok = 0
    for m in D.MESSAGES:
        if m["gold_route"] != "task":
            continue
        r = R.route(m["text"])
        out = run_task_text(m["id"], r)
        res = out["res"]
        tools = [t["tool"] for t in res["trace"] if t["kind"] == "call"]
        good = res["stop_by"] == "finish" and tools == m["gold_tools"]
        ok += good
        print("%s %s [%s] 共 %d 步，停于 %s" % (
            "✓" if good else "×", m["id"], out["task"]["intent"],
            res["n_steps"], res["stop_by"]))
        print("     工具链：%s" % " → ".join(tools))
        print("     回答  ：%s" % out["reply"])
    print()
    print("办事端到端通过：%d / 8" % ok)
