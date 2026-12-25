# -*- coding: utf-8 -*-
"""
day31_planner.py —— 第 31 课的「大脑」：决定下一步干什么

第 30 课的模型只会吐一张办事单就停。
第 31 课要它「连续决策」：每一步都看一眼当前进度，然后三选一：
    ① 还要调工具 → 吐下一张办事单
    ② 信息够了   → 收尾，拼最终答案
    ③ 上一步失败 → 改道（换个商品/工具）重试

这里不训练神经网络（那是第 30 课的事），而是用一个透明的「规则大脑」：
把意图拆成 PLANS 里的步骤序列，按序执行；失败时按 fallback 改道。
好处：每一步都能打印「为什么这么决定」，学员看得见 Agent 的思考痕迹。
（第 27-30 课已经证明小模型能吐单子；这课单步吐单子那一环直接复用第 30 课，
  重点放在「多步之间怎么传结果、怎么停、怎么重试」。）

运行：python day31_planner.py   （打印 T1 的逐步决策）
"""
import json

import day30_data as D30
import day31_data as D


def step_call(task, idx):
    """按模板第 idx 步，生成一张办事单（JSON 字符串）"""
    tool, key, src = D.PLANS[task["intent"]][idx]
    val = D.resolve_val(task, src)
    return json.dumps({"tool": tool, "args": {key: val}}, ensure_ascii=False)


class Planner:
    """
    规则大脑：盯着「已经成功几步」和「最近一次结果」，决定下一步。

    state 就是一段记忆：
        done     已经成功完成的工具步数（决定现在轮到第几步）
        log      每一步的决定痕迹（给人看）
        retried  每个步骤改道过几次（防止无限重试）
    """

    def __init__(self, task, max_retry=1):
        self.task = task
        self.total = D.plan_len(task["intent"])
        self.max_retry = max_retry
        self.done = 0          # 成功步数 = 当前该做第几步（0 起）
        self.log = []
        self.retried = {}      # {step_idx: 次数}
        self.last_result = None

    def observe(self, result):
        """观察器：把上一步工具的结果记进状态"""
        self.last_result = result
        return self

    def decide(self):
        """
        决策：返回 (action, payload)
            ("call", 办事单JSON)  继续调工具
            ("finish", 最终答案词列表)  收尾
        """
        # —— 情形 A：上一步失败 → 改道重试 ——
        if self.last_result is not None and not self.last_result.get("ok"):
            idx = self.done                       # 失败的是「正要做」的这一步
            n = self.retried.get(idx, 0)
            if n < self.max_retry:
                self.retried[idx] = n + 1
                alt = self.task.get("fallback_product")
                if alt:
                    # 换商品重试：仍是同一工具，参数换掉
                    tool, key, _src = D.PLANS[self.task["intent"]][idx]
                    payload = json.dumps({"tool": tool, "args": {key: alt}},
                                         ensure_ascii=False)
                    why = "上一步失败（%s），按备选改成 %s(%s) 重试第 %d/%d 次" % (
                        self.last_result.get("error", "?"), tool, alt, n + 1, self.max_retry)
                    self.log.append(("改道", why, payload))
                    return "call", payload
                # 没有备选 → 放弃这一步，跳过（记一笔）
                why = "上一步失败且无备选，跳过这一步：%s" % self.last_result.get("error", "?")
                self.log.append(("跳过", why, None))
                self.done += 1
                self.last_result = None
                return self.decide()

        self.last_result = None

        # —— 情形 B：还有步骤没做 → 吐下一张单 ——
        if self.done < self.total:
            payload = step_call(self.task, self.done)
            tool = D.PLANS[self.task["intent"]][self.done][0]
            why = "第 %d/%d 步：按意图 %s 下一步该「%s」" % (
                self.done + 1, self.total, self.task["intent"], tool)
            self.log.append(("调用", why, payload))
            return "call", payload

        # —— 情形 C：做完了 → 收尾 ——
        return "finish", None

    def mark_success(self):
        """执行成功后推进游标"""
        self.done += 1
        self.last_result = None


def summarize(task, observations):
    """
    收尾器：把多步观察拼成一句人话（词列表，和第 30 课口径一致）。
    observations: [{tool, data, tokens, arg}, ...] —— 只放成功的结果。
    这里统一按「顺序拼接」，并把每步结果标上来源，学员能看清哪句来自哪步。
    """
    parts = []
    for o in observations:
        arg = o.get("arg", {})
        val = next(iter(arg.values()), "") if isinstance(arg, dict) else ""
        parts.append("%s(%s)=%s" % (o["tool"], val, o["data"]))
    return parts


if __name__ == "__main__":
    t = D.get_task("T1")
    p = Planner(t)
    print("任务：%s" % t["q"])
    print("模板：%s（共 %d 步）" % (" → ".join(x[0] for x in D.PLANS[t["intent"]]), p.total))
    print()
    for _ in range(10):
        action, payload = p.decide()
        if action == "finish":
            print("  [收尾] 共决策 %d 次" % (len(p.log) + 1))
            break
        print("  [调用] %s" % payload)
        # 演示用：直接假定成功并推进（真实执行在 day31_agent.py 里）
        p.mark_success()
