# -*- coding: utf-8 -*-
"""
test_regression.py —— 回归测试：重构完，行为必须和第 32 课一模一样

怎么证明「搬进包、改成相对导入、又搬进 legacy 子包」没有改坏任何东西？
    把 19 条混合消息同时喂给两边：
        旧：assistant34.legacy.day32_assistant.handle（第 32 课原文件，只改了导入路径，逻辑一字未动）
        新：assistant34.handle（包化 + legacy 化之后的版本）
    逐条对比 route / intent / reply —— 19 条全部逐字相同才算通过。

第 36 课改动：OLD 从 `import day32_assistant` 改成 `from assistant34.legacy import day32_assistant`，
因为第 32 课的旧文件已经搬进包里当「对照标本」了；版本号断言同步 2.2.0。

跑法（源码树或装好的 venv 里都行）：
    python -m unittest assistant34.tests.test_regression -v
"""
import unittest

import assistant34
from assistant34 import data as D
from assistant34.assistant import evaluate, handle
from assistant34.legacy import day32_assistant as OLD


class TestRegression(unittest.TestCase):
    """新旧对照 + 第 32 课验收数字不变"""

    def test_01_version_and_exports(self):
        """包门面：版本号 v2.2.0（第 36 课可独立分发），__init__ 暴露了 Config / ChatService / handle"""
        self.assertEqual(assistant34.__version__, "2.2.0")
        for name in ("Config", "ChatService", "handle", "evaluate", "batch"):
            self.assertTrue(hasattr(assistant34, name), name)

    def test_02_route_all_19(self):
        """路由 19 / 19：新包的 route 与第 32 课的 gold_route 完全一致"""
        from assistant34.router import route
        ok = 0
        for m in D.MESSAGES:
            r = route(m["text"])
            if r["route"] == m["gold_route"] and (m["gold_intent"] is None
                                                   or r["intent"] == m["gold_intent"]):
                ok += 1
        self.assertEqual(ok, 19)

    def test_03_handle_matches_legacy(self):
        """回归核心：19 条消息，新包 handle 与旧 day32_assistant.handle 逐字相同"""
        diff = []
        for m in D.MESSAGES:
            new = handle(m["id"], m["text"])
            old = OLD.handle(m["id"], m["text"])
            if (new["route"], new["intent"], new["reply"]) != (old["route"], old["intent"], old["reply"]):
                diff.append(m["id"])
        self.assertEqual(diff, [], "这些消息新旧结果不一致：%s" % diff)

    def test_04_metrics_same_as_lesson32(self):
        """指标不变：路由 19/19、办事 8/8、反馈 7/8、闲聊反问 3/3、端到端 18/19"""
        records = [handle(m["id"], m["text"]) for m in D.MESSAGES]
        met = evaluate(records, D.MESSAGES)
        self.assertEqual((met["n"], met["route_ok"]), (19, 19))
        self.assertEqual((met["task_ok"], met["task"]), (8, 8))
        self.assertEqual((met["fb_ok"], met["fb"]), (7, 8))
        self.assertEqual((met["chat_ok"], met["chat"]), (3, 3))
        end_to_end = met["task_ok"] + met["fb_ok"] + met["chat_ok"]
        self.assertEqual(end_to_end, 18)
        self.assertEqual(round(100.0 * end_to_end / 19, 2), 94.74)

    def test_05_key_replies(self):
        """三条代表性回复：办事 / 反馈（判错的 025）/ 反问澄清"""
        r_task = handle("M03", "番茄还有货吗？")
        self.assertEqual(r_task["route"], "task")
        self.assertIn("查库存(番茄)=番茄 还剩 十份", r_task["reply"])

        r_fb = handle("M10", "包装结实，苹果一个没压坏，放心。")
        self.assertEqual(r_fb["route"], "feedback")
        self.assertIn("已登记为【差评】", r_fb["reply"])

        r_clar = handle("M09", "送到小区要运费吗？")
        self.assertEqual(r_clar["route"], "clarify")
        self.assertIn("还缺信息", r_clar["reply"])

    def test_06_data_unchanged(self):
        """原料仓没被搬坏：19 条消息、6 个主题名、路由分布 8/8/1/2"""
        self.assertEqual(len(D.MESSAGES), 19)
        self.assertEqual(len(D.CLUSTER_NAMES), 6)
        cnt = D.route_counts()
        self.assertEqual((cnt["task"], cnt["feedback"], cnt["clarify"], cnt["chat"]), (8, 8, 1, 2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
