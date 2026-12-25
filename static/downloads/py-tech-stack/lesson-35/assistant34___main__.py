# -*- coding: utf-8 -*-
"""
assistant34/__main__.py —— 第 35 课新增：命令行入口

有了这个文件，就有两种等价的启动方式：
    ① python -m assistant34 --version          （不用安装，只要在 code/ 目录下）
    ② shop-assistant --version                 （pip install -e . 之后，任何目录都能用）

为什么单独放一个文件？
    __init__.py 是「门面」，导入包时就会执行；如果把命令行逻辑写进 __init__.py，
    别人只要 import assistant34 就会顺带跑一堆命令行代码。所以入口单独一个文件，
    pyproject.toml 里的 [project.scripts] 指向它：assistant34.__main__:main。
"""
import sys

from . import __version__
from .config import Config
from .service import ChatService

USAGE = """社区团购小助手 assistant34 {ver}

用法：
  python -m assistant34 --version              看版本号
  python -m assistant34 --ask "番茄还有货吗？"   单条问答（走 ChatService，含校验与日志）
  python -m assistant34 --help                 看这份说明

更多用法（在 code/ 目录下）：
  python -m unittest discover -s assistant34/tests -t .   跑 75 个单元测试
  python -m assistant34.server --port 8765                起网页 + JSON 接口
""".format(ver=__version__)


def main(argv=None):
    """命令行入口：返回退出码（0 成功 / 1 业务失败 / 2 用法错误），不直接 sys.exit"""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        print(USAGE, end="")
        return 0
    if argv[0] in ("-V", "--version"):
        print("assistant34 %s" % __version__)
        return 0
    if argv[0] == "--ask":
        text = " ".join(argv[1:]).strip()
        if not text:
            print("用法：python -m assistant34 --ask \"番茄还有货吗？\"")
            return 2
        svc = ChatService(config=Config())      # 默认配置：max_text=200，日志写当前目录的服务日志34.log
        res = svc.ask(text)
        if res["ok"]:
            print("[%s] 去向=%s 意图=%s" % (res["rid"], res["route"], res["intent"] or "-"))
            print("助手：%s" % res["reply"])
            return 0
        print("[%s] 失败 %s：%s" % (res["rid"], res["code"], res["error"]))
        return 1
    print("不认识的参数：%s\n" % argv[0])
    print(USAGE, end="")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
