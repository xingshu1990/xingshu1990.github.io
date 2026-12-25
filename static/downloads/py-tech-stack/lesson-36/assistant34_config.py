# -*- coding: utf-8 -*-
"""
assistant34/config.py —— 第 34 课·第 1 站：配置分离

为什么要单独一个文件放配置？
    端口、上限、日志路径这些「一换机器就要改」的数字，如果散落在 service.py / server.py 里，
    改一次要翻三个文件，还容易漏。收进 Config 一个类之后：
        默认值  →  环境变量（SHOP_*）  →  命令行参数
    右边盖左边：命令行最优先，环境变量其次，都没给才用默认值。

优先级（低 → 高）：
    1. 默认值      Config.DEFAULTS（类属性，出厂设置）
    2. 环境变量    SHOP_PORT=9000 / SHOP_MAX_TEXT=50 / ...
    3. 命令行      --port 0 / --max-text 50 / ...

用法：
    cfg = Config()                              # 全用默认值
    cfg = Config(port=9000, max_text=50)        # 代码里直接改
    cfg = Config.from_env()                     # 默认值 + 环境变量
    cfg = Config.from_cli(["--port", "0"])      # 默认值 + 环境变量 + 命令行
    cfg, trace = Config.resolve(cli={"port": 0})  # 还要看「每个值到底来自哪一层」
"""
import argparse
import os

from .resources import asset_path      # 第 36 课：包内资产定位（网页随包走）

# ---- 两个目录（第 36 课改）：包目录 + 运行目录，不再假设「包旁边就是 code/」 ----
# 第 35 课的写法是 CODE_DIR = 包的上一级：源码树里是 code/，装进 site-packages 后变成 site-packages/，
# 日志会写进安装目录、page_path 指向不存在的 code/day33_page.html → GET / 直接 500。
PKG_DIR = os.path.dirname(os.path.abspath(__file__))      # .../assistant34（装好后在 site-packages 里）
RUN_DIR = os.getcwd()                                      # 启动命令时所在目录：日志默认写这里

ENV_PREFIX = "SHOP_"                                       # 环境变量统一前缀，免得和系统变量撞名

# 出厂设置：键名固定，顺序即打印顺序
DEFAULTS = {
    "host": "127.0.0.1",                                   # 只在本机监听
    "port": 8765,                                          # 端口（0 = 让系统挑一个空闲端口）
    "max_text": 200,                                       # 服务层：单条消息最多 200 字
    "max_body": 4096,                                      # HTTP 层：请求体最多 4096 字节
    "service_name": "assistant34",                         # 服务名（/api/health 里显示）
    "log_path": os.path.join(RUN_DIR, "服务日志34.log"),    # 业务日志（写到运行目录）
    "access_log": os.path.join(RUN_DIR, "服务访问34.log"),  # 访问日志（写到运行目录）
    "page_path": asset_path("day33_page.html"),             # 网页文件：已放进 assets/，随包走
}

INT_KEYS = ("port", "max_text", "max_body")                # 这三个必须转成整数
LIMITS = {"port": (0, 65535), "max_text": (1, 100000), "max_body": (1, 10000000)}


class ConfigError(ValueError):
    """配置值不合法：给程序员看的明确报错（而不是等运行到一半才炸）"""


def parse_cli(argv=None):
    """命令行参数 → 只含「用户显式给了」的配置项（没给的键根本不出现）"""
    ap = argparse.ArgumentParser(
        prog="assistant34",
        description="配置来源：默认值 < 环境变量 SHOP_* < 命令行参数")
    ap.add_argument("--host", help="监听地址（默认 127.0.0.1）")
    ap.add_argument("--port", type=int, help="端口（0 = 让系统挑空闲端口）")
    ap.add_argument("--max-text", dest="max_text", type=int, help="单条消息最多多少字（默认 200）")
    ap.add_argument("--max-body", dest="max_body", type=int, help="请求体最多多少字节（默认 4096）")
    ap.add_argument("--service-name", dest="service_name", help="服务名（/api/health 显示）")
    ap.add_argument("--log-path", dest="log_path", help="业务日志文件路径")
    ap.add_argument("--access-log", dest="access_log", help="访问日志文件路径")
    ap.add_argument("--page-path", dest="page_path", help="首页 HTML 文件路径")
    ns = ap.parse_args(argv)
    return {k: v for k, v in vars(ns).items() if v is not None}


class Config:
    """一份配置 = 8 个实例属性；类属性 DEFAULTS 是出厂设置，谁都不许改它"""

    DEFAULTS = DEFAULTS            # 类属性：所有实例共用同一份「出厂设置」
    ENV_PREFIX = ENV_PREFIX
    INT_KEYS = INT_KEYS
    LIMITS = LIMITS

    def __init__(self, **overrides):
        # 第 1 步：先把出厂设置抄成「自己的」实例属性（每个对象一份，互不影响）
        for key, value in self.DEFAULTS.items():
            setattr(self, key, value)
        # 第 2 步：再把调用方给的覆盖项逐条校验后写进去
        for key, value in overrides.items():
            setattr(self, key, self._coerce(key, value, "构造参数"))

    # ---------- 校验 + 转型：所有入口都走这一关 ----------
    @classmethod
    def _coerce(cls, key, raw, source):
        if key not in cls.DEFAULTS:
            raise ConfigError("不认识的配置项：%s（可用：%s）" % (key, ", ".join(cls.DEFAULTS)))
        if key in cls.INT_KEYS:
            if isinstance(raw, bool):                      # True/False 也是 int 的子类，先挡掉
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            try:
                val = int(raw)
            except (TypeError, ValueError):
                raise ConfigError("配置项 %s 必须是整数，收到 %r（来自%s）" % (key, raw, source))
            lo, hi = cls.LIMITS[key]
            if not (lo <= val <= hi):
                raise ConfigError("配置项 %s 超出范围 %d~%d，收到 %d（来自%s）" % (key, lo, hi, val, source))
            return val
        if not isinstance(raw, str):
            raise ConfigError("配置项 %s 必须是字符串，收到 %r（来自%s）" % (key, raw, source))
        return raw

    # ---------- 三层来源合成一份配置，并留下「每个值从哪来」的账 ----------
    @classmethod
    def resolve(cls, env=None, cli=None):
        """返回 (Config, trace)；trace 每行 = {key, default, env, cli, final, source}"""
        env = os.environ if env is None else env
        cli = cli or {}
        values, trace = {}, []
        for key, default in cls.DEFAULTS.items():
            env_key = cls.ENV_PREFIX + key.upper()
            env_raw = env.get(env_key)                     # 环境变量全是字符串
            cli_raw = cli.get(key)                         # 命令行没给就是 None
            if cli_raw is not None:                        # ① 命令行最优先
                raw, source = cli_raw, "命令行"
            elif env_raw not in (None, ""):                # ② 其次环境变量
                raw, source = env_raw, "环境变量 " + env_key
            else:                                          # ③ 最后默认值
                raw, source = default, "默认值"
            val = cls._coerce(key, raw, source)
            values[key] = val
            trace.append({
                "key": key, "default": default,
                "env": "—" if env_raw in (None, "") else env_raw,
                "cli": "—" if cli_raw is None else cli_raw,
                "final": val, "source": source,
            })
        return cls(**values), trace

    @classmethod
    def from_env(cls, env=None):
        """默认值 + 环境变量（不读命令行）"""
        return cls.resolve(env=env, cli={})[0]

    @classmethod
    def from_cli(cls, argv=None, env=None):
        """默认值 + 环境变量 + 命令行（优先级最高）"""
        return cls.resolve(env=env, cli=parse_cli(argv))[0]

    def as_dict(self):
        """导出成普通字典（打印、写日志、比较都方便）"""
        return {key: getattr(self, key) for key in self.DEFAULTS}

    def __repr__(self):
        return ("Config(host=%r, port=%r, max_text=%r, max_body=%r, service_name=%r)"
                % (self.host, self.port, self.max_text, self.max_body, self.service_name))

