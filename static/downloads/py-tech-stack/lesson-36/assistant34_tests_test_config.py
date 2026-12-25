# -*- coding: utf-8 -*-
"""
test_config.py —— 配置分离的测试：默认值 / 环境变量 / 命令行 三层，谁盖谁

跑法（在 code/ 目录下）：
    python -m unittest assistant34.tests.test_config -v
"""
import os
import unittest

from assistant34.config import Config, ConfigError, DEFAULTS, ENV_PREFIX, parse_cli


class TestConfigDefaults(unittest.TestCase):
    """第 1 组：出厂设置长什么样"""

    def test_defaults_values(self):
        """不传任何参数 → 8 个默认值全部就位"""
        cfg = Config()
        self.assertEqual(cfg.host, "127.0.0.1")
        self.assertEqual(cfg.port, 8765)
        self.assertEqual(cfg.max_text, 200)
        self.assertEqual(cfg.max_body, 4096)
        self.assertEqual(cfg.service_name, "assistant34")
        self.assertTrue(cfg.log_path.endswith("服务日志34.log"))
        self.assertTrue(cfg.access_log.endswith("服务访问34.log"))
        self.assertTrue(cfg.page_path.endswith("day33_page.html"))
        self.assertEqual(len(cfg.as_dict()), 8)

    def test_env_prefix_constant(self):
        """环境变量前缀固定是 SHOP_，大小写按「前缀+配置项大写」拼"""
        self.assertEqual(ENV_PREFIX, "SHOP_")
        self.assertEqual(Config.ENV_PREFIX, "SHOP_")
        self.assertEqual(Config.DEFAULTS, DEFAULTS)

    def test_instance_attr_isolated(self):
        """实例属性各管各的：改 a 不影响 b，更不许改到类属性 DEFAULTS"""
        a = Config()
        b = Config()
        a.port = 9999                       # 直接改实例属性
        self.assertEqual(b.port, 8765)      # b 不受影响
        self.assertEqual(Config.DEFAULTS["port"], 8765)   # 出厂设置没被污染
        self.assertEqual(Config().port, 8765)

    def test_as_dict_roundtrip(self):
        """as_dict() 导出的字典可以原样喂回 Config(**...)"""
        cfg = Config(port=9001, max_text=50)
        again = Config(**cfg.as_dict())
        self.assertEqual(cfg.as_dict(), again.as_dict())


class TestConfigValidation(unittest.TestCase):
    """第 2 组：不合法的配置要当场报错，不能等运行到一半才炸"""

    def test_unknown_key_raises(self):
        """写了不认识的配置项 → ConfigError，并提示可用项"""
        with self.assertRaises(ConfigError) as ctx:
            Config(prot=9000)               # 手滑把 port 拼成 prot
        self.assertIn("不认识的配置项", str(ctx.exception))
        self.assertIn("port", str(ctx.exception))

    def test_bad_int_from_env(self):
        """环境变量全是字符串：SHOP_PORT=87o5 转不了整数 → 明确报错并指出是哪来的"""
        with self.assertRaises(ConfigError) as ctx:
            Config.from_env(env={"SHOP_PORT": "87o5"})
        msg = str(ctx.exception)
        self.assertIn("port", msg)
        self.assertIn("87o5", msg)
        self.assertIn("SHOP_PORT", msg)

    def test_port_out_of_range(self):
        """端口范围 0~65535：70000 被拒，0 合法（系统挑空闲端口）"""
        with self.assertRaises(ConfigError):
            Config(port=70000)
        self.assertEqual(Config(port=0).port, 0)

    def test_bool_is_not_int(self):
        """True 在 Python 里也是 int，配置层要专门挡掉"""
        with self.assertRaises(ConfigError):
            Config(max_text=True)

    def test_max_text_zero_rejected(self):
        """上限至少是 1：max_text=0 会把所有消息都判太长"""
        with self.assertRaises(ConfigError):
            Config(max_text=0)


class TestConfigSources(unittest.TestCase):
    """第 3 组：三层来源的优先级 —— 命令行 > 环境变量 > 默认值"""

    def test_env_overrides_default(self):
        """只给环境变量 → 环境变量赢过默认值"""
        cfg = Config.from_env(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"})
        self.assertEqual(cfg.port, 9000)
        self.assertEqual(cfg.max_text, 50)
        self.assertEqual(cfg.max_body, 4096)        # 没设的仍用默认值

    def test_cli_beats_env(self):
        """环境变量说 9000，命令行说 0 → 命令行赢"""
        cfg = Config.resolve(env={"SHOP_PORT": "9000"},
                             cli={"port": 0})[0]
        self.assertEqual(cfg.port, 0)

    def test_resolve_trace_records_source(self):
        """trace 账本：每个值都要写清「默认值 / 环境变量 / 命令行」"""
        cfg, trace = Config.resolve(env={"SHOP_PORT": "9000", "SHOP_MAX_TEXT": "50"},
                                    cli={"port": 0})
        rows = {r["key"]: r for r in trace}
        self.assertEqual(len(trace), 8)
        self.assertEqual(rows["port"]["source"], "命令行")
        self.assertEqual(rows["port"]["env"], "9000")
        self.assertEqual(rows["port"]["final"], 0)
        self.assertEqual(rows["max_text"]["source"], "环境变量 SHOP_MAX_TEXT")
        self.assertEqual(rows["max_text"]["final"], 50)
        self.assertEqual(rows["host"]["source"], "默认值")
        self.assertEqual(cfg.host, "127.0.0.1")

    def test_from_cli_parses_argv(self):
        """命令行字符串 → 整数转换 + 短横线转下划线（--max-body → max_body）"""
        cfg = Config.from_cli(["--port", "0", "--max-body", "10", "--service-name", "demo"],
                              env={})
        self.assertEqual(cfg.port, 0)
        self.assertEqual(cfg.max_body, 10)
        self.assertEqual(cfg.service_name, "demo")

    def test_parse_cli_only_given_keys(self):
        """parse_cli 只返回「用户显式给了」的键，没给的键不出现（这样才不盖掉环境变量）"""
        self.assertEqual(parse_cli(["--port", "0"]), {"port": 0})
        self.assertEqual(parse_cli([]), {})

    def test_empty_env_value_treated_as_missing(self):
        """环境变量设成空串（SHOP_PORT=）等于没设，回落到默认值"""
        cfg = Config.from_env(env={"SHOP_PORT": ""})
        self.assertEqual(cfg.port, 8765)


if __name__ == "__main__":
    unittest.main(verbosity=2)
