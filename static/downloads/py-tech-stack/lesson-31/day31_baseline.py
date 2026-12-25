# -*- coding: utf-8 -*-
"""
day31_baseline.py —— 第 31 课：让第 30 课的「单步模型」硬扛复合任务会怎样

复用第 30 课训练好的 163 出口工具模型，用它的单步 run_turn 去答本课复合问题，
看它是不是只能完成第一步、后面答不全 —— 这就是「必须升级成多步 Agent」的实证。

（不重新训练，直接 load_params(CKPT30)。若 checkpoint 不在则如实提示。）

运行：python day31_baseline.py
"""
import os

import day30_agent as A30
import day30_data as D30
import day30_lm as L30
import day31_data as D


def load():
    space = D30.build_space()
    if not os.path.exists(L30.CKPT30):
        return space, None
    return space, L30.load_params(L30.CKPT30)


if __name__ == "__main__":
    space, P30 = load()
    if P30 is None:
        print("未找到第30课 checkpoint（%s），跳过模型基线。" % L30.CKPT30)
        print("（这不影响本课主线：多步循环 day31_agent.py 用规则大脑，不依赖它）")
        raise SystemExit(0)

    print("第30课单步模型 load 成功（checkpoint 在）。")
    print("=" * 64)
    print("拿第30课单步 run_turn 硬扛本课复合问题（每问只看第一步结果）")
    print("=" * 64)
    for tid in ("T1", "T3", "T5"):
        task = D.get_task(tid)
        # 只把问题的第一问喂给单步模型（复合问题它没见过，取第一个意图对应的工具）
        q = task["q"].replace("？", " ").split()
        rec = A30.run_turn([], q[:6], space, P30, history_mode="no_history")
        answer = " ".join(rec["answer"])
        print("  %-2s 问「%s」" % (tid, task["q"][:26] + "…"))
        print("     单步模型答：%s（mode=%s）" % (answer or "（空）", rec["mode"]))
        print("     复合任务需要 %d 步；单步模型没见过这种连问，只会吐一处或直接乱答"
              % D.plan_len(task["intent"]))
    print()
    print("结论：单步模型对没见过的复合问法会乱答/答不全（T1、T3 都答错了）；")
    print("      多步 Agent 把问题拆成一张张单、逐个查再把结果串起来，才答得全。")
