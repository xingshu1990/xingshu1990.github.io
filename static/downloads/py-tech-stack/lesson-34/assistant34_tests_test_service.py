# -*- coding: utf-8 -*-
"""
test_service.py —— 服务层 ChatService 的测试（对应第 33 课自检 C 组 18 项）

核心套路：
    setUp()    每个测试方法前跑一次：新建临时目录 + 一份独立 Config + 一个 ChatService
    tearDown() 每个测试方法后跑一次：关掉日志文件、删掉临时目录（测试之间互不污染）
    每个 test_ 方法只验证一件事；失败时 unittest 会精确告诉你「哪一条、期望什么、实际什么」

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_service -v
"""
import os
import shutil
import tempfile
import unittest

from assistant34.config import Config
from assistant34.service import ChatService, ServiceError

OK_KEYS = {"ok", "rid", "code", "route", "intent", "reply", "elapsed_ms"}
FAIL_KEYS = {"ok", "rid", "code", "error", "http_status", "elapsed_ms"}


def boom_handler(rid, text):
    """假 handler：一被调用就抛异常，用来测 500 兜底"""
    raise RuntimeError("模拟后端崩溃")


def echo_handler(rid, text):
    """假 handler：不管说什么都回同一句话，用来测「依赖可替换」"""
    return {"id": rid, "route": "task", "intent": "echo", "reply": "收到：" + text}


class TestServiceBase(unittest.TestCase):
    """公共夹具：临时日志 + 独立配置（上限用默认 200）"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="assistant34_test_")
        self.log_path = os.path.join(self.tmp, "服务日志.log")
        self.cfg = Config(log_path=self.log_path,
                          access_log=os.path.join(self.tmp, "服务访问.log"),
                          service_name="assistant34-test")
        self.svc = ChatService(config=self.cfg)

    def tearDown(self):
        # 先让 logging 松开文件句柄，Windows 上才能删掉临时目录
        import logging
        lg = logging.getLogger("assistant34.service")
        for h in list(lg.handlers):
            lg.removeHandler(h)
            h.close()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestServiceOk(TestServiceBase):
    """第 1 组：正常办成的单子"""

    def test_ok_task_shape(self):
        """办事问句：返回 7 个字段、ok=True、code=OK、编号 W0001"""
        r = self.svc.ask("番茄还有货吗？")
        self.assertEqual(set(r), OK_KEYS)
        self.assertTrue(r["ok"])
        self.assertEqual(r["code"], "OK")
        self.assertEqual(r["rid"], "W0001")
        self.assertEqual(r["route"], "task")
        self.assertEqual(r["intent"], "stock_check")
        self.assertIn("查库存(番茄)", r["reply"])
        self.assertGreaterEqual(r["elapsed_ms"], 0)

    def test_ok_feedback_025(self):
        """反馈留言 025：走反馈线，判成差评（第 18 课那条经典错例，重构后结果不变）"""
        r = self.svc.ask("包装结实，苹果一个没压坏，放心。")
        self.assertTrue(r["ok"])
        self.assertEqual(r["route"], "feedback")
        self.assertIn("已登记为【差评】", r["reply"])
        self.assertIn("好评 -18.078 / 差评 -17.085", r["reply"])
        self.assertIn("堆1", r["reply"])

    def test_handler_can_be_replaced(self):
        """依赖注入：传一个假 handler，不用真的跑第 32 课模型也能测服务层"""
        svc = ChatService(config=self.cfg, handler=echo_handler)
        r = svc.ask("随便一句话")
        self.assertTrue(r["ok"])
        self.assertEqual(r["intent"], "echo")
        self.assertEqual(r["reply"], "收到：随便一句话")


class TestServiceRejects(TestServiceBase):
    """第 2 组：预料之中的错（ServiceError → 400 / 413）"""

    def test_bad_type(self):
        """数字 123 → BAD_TYPE 400（不让 AttributeError 漏出去）"""
        r = self.svc.ask(123)
        self.assertEqual(set(r), FAIL_KEYS)
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "BAD_TYPE")
        self.assertEqual(r["http_status"], 400)
        self.assertIn("int", r["error"])

    def test_none_is_bad_type(self):
        """None 也是类型不对 → BAD_TYPE"""
        self.assertEqual(self.svc.ask(None)["code"], "BAD_TYPE")

    def test_empty_text(self):
        """空串 → EMPTY_TEXT 400"""
        r = self.svc.ask("")
        self.assertEqual((r["code"], r["http_status"]), ("EMPTY_TEXT", 400))
        self.assertEqual(r["error"], "消息不能为空")

    def test_spaces_only_is_empty(self):
        """全空格：先 strip 再判 → 还是 EMPTY_TEXT"""
        self.assertEqual(self.svc.ask("   ")["code"], "EMPTY_TEXT")

    def test_boundary_200_ok(self):
        """边界值：正好 200 字 → 放行（用假 handler 避免真模型跑长文本）"""
        svc = ChatService(config=self.cfg, handler=echo_handler)
        r = svc.ask("长" * 200)
        self.assertTrue(r["ok"])

    def test_too_long_201(self):
        """边界值：201 字 → TOO_LONG 413，报错里写明字数和上限"""
        r = self.svc.ask("长" * 201)
        self.assertEqual((r["code"], r["http_status"]), ("TOO_LONG", 413))
        self.assertEqual(r["error"], "消息太长（201 字），上限 200 字")

    def test_max_text_comes_from_config(self):
        """上限跟着配置走：max_text=5 时 7 字问句被拒、4 字放行"""
        cfg = Config(max_text=5, log_path=self.log_path, service_name="assistant34-test")
        svc = ChatService(config=cfg, handler=echo_handler)
        r_long = svc.ask("番茄还有货吗？")       # 7 字
        r_ok = svc.ask("番茄还有")              # 4 字
        self.assertEqual(r_long["code"], "TOO_LONG")
        self.assertEqual(r_long["error"], "消息太长（7 字），上限 5 字")
        self.assertTrue(r_ok["ok"])


class TestServiceInternal(TestServiceBase):
    """第 3 组：没预料到的错（Exception → 500 INTERNAL）与记账"""

    def test_internal_500_hides_traceback(self):
        """handler 崩溃 → INTERNAL 500；给用户只留请求编号，不给 Traceback"""
        svc = ChatService(config=self.cfg, handler=boom_handler)
        r = svc.ask("随便说点什么")
        self.assertEqual(set(r), FAIL_KEYS)
        self.assertEqual((r["code"], r["http_status"]), ("INTERNAL", 500))
        self.assertIn("W0001", r["error"])
        self.assertNotIn("Traceback", r["error"])

    def test_crash_stack_only_in_log(self):
        """堆栈只进日志：ERROR + rid=W0001 crash RuntimeError + Traceback"""
        svc = ChatService(config=self.cfg, handler=boom_handler)
        svc.ask("随便说点什么")
        with open(self.log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("ERROR", text)
        self.assertIn("rid=W0001 crash RuntimeError: 模拟后端崩溃", text)
        self.assertIn("Traceback (most recent call last)", text)

    def test_rid_increments(self):
        """请求编号一单一号：W0001 → W0002 → W0003，也可以手动指定 mid"""
        self.assertEqual(self.svc.ask("番茄还有货吗？")["rid"], "W0001")
        self.assertEqual(self.svc.ask("")["rid"], "W0002")
        self.assertEqual(self.svc.ask("苹果和鸡蛋哪个便宜？", mid="ADHOC")["rid"], "ADHOC")

    def test_stats_counts(self):
        """stats 记账：2 成 3 败，requests=5，service 名来自配置"""
        self.svc.ask("番茄还有货吗？")
        self.svc.ask("苹果和鸡蛋哪个便宜？")
        self.svc.ask("")
        self.svc.ask(123)
        self.svc.ask("长" * 201)
        st = self.svc.stats()
        self.assertEqual((st["requests"], st["ok"], st["errors"]), (5, 2, 3))
        self.assertEqual(st["service"], "assistant34-test")
        self.assertGreaterEqual(st["avg_ms"], 0)
        self.assertGreaterEqual(st["max_ms"], st["avg_ms"] - 1e-9)

    def test_log_lines_written(self):
        """业务日志：成功记 INFO 带 route/rid，被拒记 WARNING 带错误码"""
        self.svc.ask("番茄还有货吗？")
        self.svc.ask("")
        with open(self.log_path, encoding="utf-8") as f:
            text = f.read()
        self.assertIn("INFO", text)
        self.assertIn("rid=W0001 ok route=task intent=stock_check chars=7", text)
        self.assertIn("WARNING", text)
        self.assertIn("rid=W0002 fail code=EMPTY_TEXT http=400", text)

    def test_repr(self):
        """__repr__：打印对象时一眼看清是哪个服务、上限多少、处理了几单"""
        self.svc.ask("番茄还有货吗？")
        self.assertEqual(repr(self.svc), "<ChatService service=assistant34-test max_text=200 requests=1>")


class TestServiceError(unittest.TestCase):
    """第 4 组：自定义异常 ServiceError 本身"""

    def test_fields(self):
        """三个字段：code 给程序 / message 给人 / http_status 给 HTTP 层"""
        e = ServiceError("TOO_LONG", "消息太长", 413)
        self.assertEqual((e.code, e.message, e.http_status), ("TOO_LONG", "消息太长", 413))
        self.assertEqual(str(e), "消息太长")
        self.assertIsInstance(e, Exception)


if __name__ == "__main__":
    unittest.main(verbosity=2)
