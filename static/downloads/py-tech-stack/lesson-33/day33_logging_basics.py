# -*- coding: utf-8 -*-
"""
day33_logging_basics.py —— 第 33 课·第 1 站：日志（logging）基础实验

跑法：python -u day33_logging_basics.py 2>&1
看什么：
    1. 默认只有 WARNING 及以上能打出来
    2. basicConfig(level=...) 控制「门槛」
    3. 写进文件：FileHandler + Formatter（时间、级别、名字、消息）
    4. 父子 logger 的冒泡（propagate）
    5. 为什么不能一直用 print
"""
import logging
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "日志实验.log")


def demo_default():
    print("【1】什么都不配置：只有 WARNING 及以上才打出来（默认门槛 WARNING=30）")
    logging.warning("我是 WARNING，默认能看到")
    logging.info("我是 INFO，默认看不到")
    logging.error("我是 ERROR，默认能看到")


def demo_debug():
    print("【2】basicConfig 设成 DEBUG(10)：五个级别全出来")
    logging.basicConfig(level=logging.DEBUG,
                        format="  %(levelname)-8s | %(name)s | %(message)s",
                        stream=sys.stdout, force=True)
    logging.debug("DEBUG：给开发自己看的细节（每个变量值）")
    logging.info("INFO：正常业务流水（收到请求、处理完成）")
    logging.warning("WARNING：不太对劲但还能跑（请求被拒 400）")
    logging.error("ERROR：出错了，这件事没办成（500 崩溃）")
    logging.critical("CRITICAL：整个服务要挂了")


def demo_warning_only():
    print("【3】门槛调到 WARNING(30)：INFO 和 DEBUG 被挡在门外（5 条只剩 3 条）")
    logging.basicConfig(level=logging.WARNING,
                        format="  %(levelname)-8s | %(name)s | %(message)s",
                        stream=sys.stdout, force=True)
    logging.debug("DEBUG 被挡")
    logging.info("INFO 被挡")
    logging.warning("WARNING 能出")
    logging.error("ERROR 能出")
    logging.critical("CRITICAL 能出")


def demo_file():
    print("【4】写进文件：FileHandler + Formatter（时间已打码成 HH:MM:SS）")
    if os.path.exists(LOG_PATH):
        os.remove(LOG_PATH)
    logger = logging.getLogger("day33.file_demo")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    fh = logging.FileHandler(LOG_PATH, mode="w", encoding="utf-8")
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s", "%H:%M:%S"))
    logger.addHandler(fh)

    logger.info("服务启动 port=8765")
    logger.info("rid=W0001 route=task ms=0.4")
    logger.warning("rid=W0002 code=EMPTY_TEXT 消息不能为空")
    logger.error("rid=W0003 后端崩溃 RuntimeError: 模拟")
    fh.close()
    logger.removeHandler(fh)

    raw = open(LOG_PATH, encoding="utf-8").read().strip().split("\n")
    masked = [re.sub(r"^\d\d:\d\d:\d\d", "HH:MM:SS", line) for line in raw]
    for line in masked:
        print("  " + line)
    print("  文件里实际有 %d 行，每行都带时间戳（这里打码了）" % len(raw))


def demo_propagate():
    print("【5】父子 logger：子记录默认往父记录器「冒泡」")
    parent = logging.getLogger("demo5")
    child = logging.getLogger("demo5.service")
    parent.setLevel(logging.INFO)
    parent.propagate = False
    child.setLevel(logging.INFO)
    h_parent = logging.StreamHandler(sys.stdout)
    h_parent.setFormatter(logging.Formatter("  [父] %(name)s: %(message)s"))
    h_child = logging.StreamHandler(sys.stdout)
    h_child.setFormatter(logging.Formatter("  [子] %(name)s: %(message)s"))
    parent.addHandler(h_parent)
    child.addHandler(h_child)

    print("  propagate=True（默认）：父和子各打一次，同一条消息出现两遍 →")
    child.info("下单成功")
    child.propagate = False
    print("  propagate=False：只打子的一次 →")
    child.info("下单成功")
    parent.removeHandler(h_parent)
    child.removeHandler(h_child)


def demo_print_vs_log():
    print("【6】为什么不能一直用 print")
    print("  print：没有级别（关不掉）、没有时间、没有出处、不能同时写文件")
    print("  logging：有级别可开关、有时间、有 logger 名字、能同时打屏幕+写文件")


if __name__ == "__main__":
    demo_default()
    demo_debug()
    demo_warning_only()
    demo_file()
    demo_propagate()
    demo_print_vs_log()
