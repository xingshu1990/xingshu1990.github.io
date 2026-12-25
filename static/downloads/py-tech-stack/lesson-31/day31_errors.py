# -*- coding: utf-8 -*-
"""
day31_errors.py —— 第 31 课的「报错排查」：多步 Agent 六个常见坑

每个坑都能在本机复现，给出现象 → 原因 → 修法。
学员数学/英语弱，术语都用大白话。

坑 1  忘记把结果记账 → 收尾时汇总为空
坑 2  失败后没换路 → 反复调同一个错工具直到步数耗尽
坑 3  max_steps 给太小 → 任务做一半被截断
坑 4  大脑永远不会说 finish → 循环到步数耗尽（缺退出条件）
坑 5  把 call_tool 的异常当自己抛 → 其实它永不抛，误加 try 反而吞信号
坑 6  收尾把失败结果也拼进去 → 答案里混进「没有这个商品：西瓜」

运行：python day31_errors.py
"""
import json

import day30_data as D30
import day30_tools as T
import day31_agent as A
import day31_data as D
import day31_planner as P


def demo1():
    print("【坑 1】忘记把结果记账 → 收尾汇总为空")
    t = D.get_task("T1")
    # 正确：run_task 会 memory.append
    r = A.run_task(t)
    print("  正确：答案 %d 段 → %s" % (len(r["answer"]), " / ".join(r["answer"])))
    # 错误模拟：收尾时故意传空账本
    print("  错误：收尾时 memory=[] → summarize = %s（啥也没有）"
          % P.summarize(t, []))
    print("  修法：每步成功后 full=dict(res); full['arg']=arg; memory.append(full)")
    print()


def demo2():
    print("【坑 2】失败后没换路 → 反复同一张单")
    t = D.get_task("T4")
    r = A.run_task(t, max_retry=0, max_steps=4)
    calls = [x for x in r["trace"] if x["kind"] == "call"]
    print("  关重试：4 步全在查「西瓜」→ %s"
          % [x["arg"] for x in calls])
    print("  开重试：%s"
          % [x["arg"] for x in A.run_task(t, max_retry=1)["trace"]
             if x["kind"] == "call"])
    print("  修法：planner 看 last_result.ok=False → 换成 fallback_product 再试")
    print()


def demo3():
    print("【坑 3】max_steps 给太小 → 做一半被截断")
    t = D.get_task("T1")     # 需要 3 步
    r = A.run_task(t, max_steps=2)
    print("  max_steps=2 → 停于 %s，只汇总到 %d 段（漏了运费）"
          % (r["stop_by"], len(r["answer"])))
    print("  修法：上限 ≥ 模板步数（T1 是 3）。宁可给宽一点，靠 finish 正常退出")
    print()


def demo4():
    print("【坑 4】大脑不会说 finish → 空转到步数耗尽")
    brain = P.Planner(D.get_task("T3"))

    # 造一个「坏大脑」：永远返回 call（假装忘了写 finish 分支）
    def bad_decide():
        return "call", json.dumps({"tool": "查库存", "args": {"商品": "番茄"}},
                                  ensure_ascii=False)

    brain.decide = bad_decide
    n = 0
    for _ in range(5):
        payload = brain.decide()[1]
        T.call_tool(payload)       # 结果一直成功，但大脑不推进、不收尾
        n += 1
    print("  坏大脑调了 %d 次同一个工具，永远不结束 → 只能靠 max_steps 兜底" % n)
    print("  修法：done 达到 total 必须返回 ('finish', None)；循环要有退出条件")
    print()


def demo5():
    print("【坑 5】误以为 call_tool 会抛异常，乱加 try 吞掉信号")
    # call_tool 永不抛：就算工具函数 1/0，它也返回 ok=False 字典
    T.TOOLS["会炸"] = lambda x: 1 / 0
    D30.SCHEMA["会炸"] = ("商品", {}, "boom")
    res = T.call_tool({"tool": "会炸", "args": {"商品": "土豆"}})
    print("  工具内部 1/0 → call_tool 返回 ok=%s stage=%s（没抛出来！）"
          % (res["ok"], res["stage"]))
    print("  错误写法：try: res=call_tool() except: res={'ok':True}  ← 把失败伪装成成功")
    print("  修法：直接看 res['ok']，不要 try 包，更不要把失败改成成功")
    del T.TOOLS["会炸"]
    del D30.SCHEMA["会炸"]
    print()


def demo6():
    print("【坑 6】收尾把失败结果也拼进去 → 答案混进报错")
    t = D.get_task("T4")
    r = A.run_task(t, max_retry=1)
    print("  正确（只记成功）：%s" % " / ".join(r["answer"]))
    bad = [x for x in r["trace"] if x["kind"] == "call"]   # 含失败那条
    mixed = ["%s=%s" % (x["tool"], x["result"]) for x in bad]
    print("  错误（全记）    ：%s" % " / ".join(mixed))
    print("  修法：只有 res['ok'] 为 True 才 memory.append；失败只进 trace 给人看")
    print()


if __name__ == "__main__":
    print("=" * 64)
    print("多步 Agent 六大坑（现象 → 原因 → 修法）")
    print("=" * 64)
    print()
    for f in (demo1, demo2, demo3, demo4, demo5, demo6):
        f()
