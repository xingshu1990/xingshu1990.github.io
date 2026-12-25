# -*- coding: utf-8 -*-
"""
day31_agent.py —— 第 31 课的核心：多步 Agent 循环（规划→调用→观察→再调用→收尾）

一句话概括 Agent：
    Agent = 一个 while 循环 + 一个大脑(planner) + 一双手(tools) + 一本账(memory)

第 30 课：run_turn 里调一次工具就结束。
第 31 课：run_task 里循环——
    ┌─────────────────────────────────────────────┐
    │  ① 大脑 decide()：下一步调工具 / 收尾        │
    │        │ call                                │
    │  ② 双手 call_tool(办事单)  ← 复用第30课，永不抛异常
    │        │                                    │
    │  ③ 观察 observe(结果)：成功推进 / 失败改道重试│
    │        │                                    │
    │  ④ 记账 memory：整段轨迹存下来               │
    │        └──────────── 回到 ① ──────────────── │
    └─────────────────────────────────────────────┘
    退出条件：收尾 / 步数用尽(max_steps) / 无进展保护

三条护栏（这课的三个考点）：
    · 步数上限 max_steps：防止大脑抽风无限调用
    · 失败重试 max_retry：上一步炸了换条路，不直接崩
    · 结果传递 observations：每一步结果进账，收尾时能汇总

运行：python day31_agent.py
"""
import json

import day30_tools as T
import day31_data as D
import day31_planner as P


# ============================================================
# 核心函数：跑完一个复合任务，返回完整轨迹
# ============================================================
def run_task(task, max_steps=8, max_retry=1, verbose=False):
    """
    多步 Agent 主循环。

    参数：
        task       复合任务（day31_data.TASKS 里的一条）
        max_steps  最多走几步（护栏①：防死循环）
        max_retry  每步最多改道几次（护栏②：失败重试）
        verbose    True 时逐步打印思考痕迹

    返回 dict：
        ok        是否走到收尾
        answer    最终答案（词列表）
        trace     每一步的记录（大脑决定 / 办事单 / 执行结果 / 观察）
        n_steps   实际走了几步
        stop_by   为什么停（finish / max_steps / stuck）
    """
    brain = P.Planner(task, max_retry=max_retry)
    memory = []           # 只放「成功的观察结果」，收尾汇总用
    trace = []            # 完整的逐步账本（含失败、改道），给人看
    stop_by = None
    answer = []
    n_calls = 0           # 已调用工具次数（max_steps 数的就是这个）
    step = 0              # 账本用的步号

    # max_steps 的语义：最多调用几次工具。收尾（decide=finish）不占额度。
    # 所以 3 步任务给 max_steps=3 就够：3 次调用后，第 4 次 decide 成功收尾。
    while True:
        # ---------- ① 大脑决策 ----------
        action, payload = brain.decide()

        if action == "finish":
            stop_by = "finish"
            answer = P.summarize(task, memory)
            trace.append({"step": step + 1, "kind": "finish",
                          "note": "信息齐全，停止调用并收尾", "answer": answer})
            if verbose:
                print("  [收尾] → %s" % answer)
            break

        # 护栏①：工具调用数达上限，还没收尾 → 强制停
        if n_calls >= max_steps:
            stop_by = "max_steps"
            answer = P.summarize(task, memory)
            trace.append({"kind": "stop",
                          "note": "步数用尽（%d 次调用），强制收尾" % max_steps})
            break

        # ---------- ② 双手执行（复用第30课的分发器，永不抛异常）----------
        step += 1
        n_calls += 1
        res = T.call_tool(payload)
        obj = json.loads(payload) if isinstance(payload, str) else payload
        tool = obj.get("tool", "?")
        arg = obj.get("args", {})

        rec = {"step": step, "kind": "call", "tool": tool, "arg": arg,
               "payload": payload, "ok": bool(res.get("ok")),
               "result": res.get("data") if res.get("ok") else res.get("error"),
               "stage": res.get("ok") and "执行" or res.get("stage")}
        if verbose:
            mark = "✓" if rec["ok"] else "✗"
            print("  第%d步 [调用] %-6s %-12s %s %s"
                  % (step, tool, json.dumps(arg, ensure_ascii=False),
                     mark, rec["result"]))

        # ---------- ③ 观察 + 记账 ----------
        brain.observe(res)
        trace.append(rec)

        if res.get("ok"):
            # 成功：推进游标，结果进账（传给后面的收尾汇总）
            full = dict(res)
            full["arg"] = arg
            memory.append(full)
            brain.mark_success()
        else:
            # 失败：不推进，交给下一轮 decide() 去改道
            # （planner.decide 会看 last_result 决定重试还是跳过）
            pass

    return {"ok": stop_by == "finish" or bool(memory), "answer": answer,
            "trace": trace, "n_steps": n_calls,
            "stop_by": stop_by, "n_memory": len(memory), "task_id": task["id"]}


def fmt_result(r, task):
    """把一次运行结果打印成一段易读的文字"""
    lines = []
    lines.append("【%s】%s" % (task["id"], task["q"]))
    for t in r["trace"]:
        if t["kind"] == "call":
            mark = "✓" if t["ok"] else "✗"
            extra = "（%s）" % t["stage"] if not t["ok"] else ""
            lines.append("  步%d %-6s %s %s%s" % (
                t["step"], t["tool"], json.dumps(t["arg"], ensure_ascii=False),
                mark, extra))
            lines.append("        → %s" % t["result"])
        elif t["kind"] == "finish":
            lines.append("  收尾：%s" % t["note"])
        elif t["kind"] == "stop":
            lines.append("  停止：%s" % t["note"])
    lines.append("  共 %d 步工具调用，停于 %s，答案 %d 段"
                 % (r["n_steps"], r["stop_by"], len(r["answer"])))
    return "\n".join(lines)


if __name__ == "__main__":
    print("=" * 64)
    print("多步 Agent 循环演示")
    print("=" * 64)
    print()
    for tid in ("T1", "T2", "T3", "T4", "T5"):
        task = D.get_task(tid)
        r = run_task(task, verbose=False)
        print(fmt_result(r, task))
        print()
    print("=" * 64)
    print("护栏演示：T1 只给 1 步上限（看 max_steps 强制收尾）")
    print("=" * 64)
    r = run_task(D.get_task("T1"), max_steps=1, verbose=False)
    print(fmt_result(r, D.get_task("T1")))
