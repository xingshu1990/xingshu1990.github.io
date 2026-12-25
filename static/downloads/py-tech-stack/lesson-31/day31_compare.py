# -*- coding: utf-8 -*-
"""
day31_compare.py —— 第 31 课的对照实验：三道护栏各有什么用

做四组对照，全部本机实跑，数字写进课文：
  实验1 单步 vs 多步：第30课一句话一张单 vs 第31课一句话多张单，谁覆盖的需求多
  实验2 有重试 vs 无重试：遇到「西瓜不存在」会怎样
  实验3 max_steps 松紧：给 1/2/3/8 步上限，够不够完成任务
  实验4 结果入账 vs 不入账：收尾时能不能汇总到每一步的信息

运行：python day31_compare.py
"""
import json

import day30_agent as A30
import day30_data as D30
import day30_lm as L30
import day31_agent as A
import day31_data as D
import day31_planner as P


def bench_load():
    """加载第30课的工具模型（若 checkpoint 在），否则造一个热的"""
    import os
    space = D30.build_space()
    P30 = (L30.load_params(L30.CKPT30) if os.path.exists(L30.CKPT30)
           else L30.make_params(warm=True))
    return space, P30


if __name__ == "__main__":
    # ---------- 实验 1：单步 vs 多步 ----------
    print("=" * 64)
    print("实验1  单步（第30课）vs 多步（第31课）：一句话能办几件事")
    print("=" * 64)
    print("  第30课 run_turn：一趟只调 1 次工具，答 1 个问题")
    print("  第31课 run_task：一趟连调多次，答 1 个复合问题")
    for t in D.TASKS:
        r = A.run_task(t)
        print("  %-2s 「%s」→ %d 步工具调用，最终 %d 段答案"
              % (t["id"], t["q"][:22] + "…", r["n_steps"], len(r["answer"])))
    print("  → 复合问题（T1/T4/T5）单步模型根本答不全，必须多步")
    print()

    # ---------- 实验 2：有重试 vs 无重试 ----------
    print("=" * 64)
    print("实验2  西瓜不存在：有重试 vs 无重试")
    print("=" * 64)
    t = D.get_task("T4")
    for retry in (0, 1):
        r = A.run_task(t, max_retry=retry)
        fails = [x for x in r["trace"] if x["kind"] == "call" and not x["ok"]]
        print("  max_retry=%d → 失败 %d 次，最终 %d 步，答案 %s"
              % (retry, len(fails), r["n_steps"], " / ".join(r["answer"])))
    print("  → 无重试：西瓜那步失败却不会换路，反复重试同一张单直到步数耗尽、空手而归；")
    print("     有重试：改查番茄，任务救回。所以「重试」的关键是「换路」不是「重复」。")
    print()

    # ---------- 实验 3：max_steps 松紧 ----------
    print("=" * 64)
    print("实验3  max_steps 给多少才够（T1 需要 3 步）")
    print("=" * 64)
    for ms in (1, 2, 3, 4, 8):
        r = A.run_task(D.get_task("T1"), max_steps=ms)
        print("  max_steps=%d → 实走%d步，停于%-9s，答案%d段 %s"
              % (ms, r["n_steps"], r["stop_by"], len(r["answer"]),
                 "（够）" if r["stop_by"] == "finish" else "（不够，被截断）"))
    print()

    # ---------- 实验 4：结果入账 vs 不入账 ----------
    print("=" * 64)
    print("实验4  收尾汇总：入账 memory vs 不入账")
    print("=" * 64)
    brain = P.Planner(D.get_task("T1"))
    brain.done = 3   # 假装三步都做完了
    empty_memory = []
    full_memory = [
        {"tool": "查价格", "data": "土豆 三斤 十元", "arg": {"商品": "土豆"}},
        {"tool": "查库存", "data": "土豆 还剩 五份", "arg": {"商品": "土豆"}},
        {"tool": "算运费", "data": "乡下 运费 十元", "arg": {"地址": "乡下"}},
    ]
    print("  不入账 → summarize = %s" % P.summarize(D.get_task("T1"), empty_memory))
    print("  入  账 → summarize = %s" % P.summarize(D.get_task("T1"), full_memory))
    print("  → 账本空了，收尾就是空话；每一步结果必须记进 memory，才能汇总")
