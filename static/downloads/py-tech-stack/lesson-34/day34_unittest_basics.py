# -*- coding: utf-8 -*-
"""
day34_unittest_basics.py —— 第 34 课·第 2 站：unittest 长什么样

第 33 课的自检是「一串 if + print」：坏了也只会打印 FAIL，程序照样退出 0，
不能挑着跑、不能只看失败项、别人也不敢信「全过了」。
unittest 是标准库自带的「自动质检流水线」：
    ① 一个测试 = 一个继承 unittest.TestCase 的类里的一个 test_ 开头的方法
    ② 断言（assertEqual / assertTrue / assertRaises / assertIn …）不成立 → 抛 AssertionError
    ③ 运行器自动统计：Ran N tests / OK / FAILED (failures=?, errors=?)
    ④ 有失败时退出码 = 1（CI、定时任务靠它判断要不要报警）

本文件故意放了 1 个失败、1 个报错、1 个跳过，用来看真实的红字长什么样。
运行：python day34_unittest_basics.py
"""
import unittest


class TestDemo(unittest.TestCase):
    """演示 5 种结局：通过 / 失败 / 报错 / 跳过 / 子测试"""

    def test_01_pass(self):
        """会通过：断言成立"""
        self.assertEqual(1 + 1, 2)
        self.assertTrue("番茄" in "番茄还有货吗？")
        self.assertAlmostEqual(0.1 + 0.2, 0.3, places=9)     # 浮点数用 almost

    def test_02_assert_raises(self):
        """会通过：断言「这段代码确实抛了某种异常」"""
        with self.assertRaises(ValueError):
            int("不是数字")

    def test_03_fail(self):
        """会失败：期望 3 实际 2 → FAIL（AssertionError）"""
        self.assertEqual(1 + 1, 3)

    def test_04_error(self):
        """会报错：测试代码自己炸了 → ERROR（ZeroDivisionError）"""
        x = 1 / 0

    @unittest.skip("演示：这条先不跑，运行器会记成 skipped")
    def test_05_skipped(self):
        self.assertEqual(1, 1)

    def test_06_subtests(self):
        """子测试：一个方法里循环检查多组数据，失败的会单独报出是哪一组"""
        cases = [("番茄还有货吗？", 7), ("苹果和鸡蛋哪个便宜？", 10)]
        for text, n in cases:
            with self.subTest(text=text):
                self.assertEqual(len(text), n)


if __name__ == "__main__":
    # exit=False：演示脚本，红字照打但脚本本身正常结束（真实测试别加 exit=False）
    unittest.main(verbosity=2, exit=False)
