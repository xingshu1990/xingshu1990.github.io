# -*- coding: utf-8 -*-
"""
day33_errors_basics.py —— 第 33 课·第 1 站：异常处理（try / except / raise）语法实验

跑法：python day33_errors_basics.py
看什么：
    1. try / except / else / finally 四个块谁先谁后
    2. 五种最常见的异常长什么样（名字 + 消息）
    3. 子类异常要写在父类前面（JSONDecodeError 是 ValueError 的儿子）
    4. raise：自己主动抛异常，把「不合理」挡在门口
    5. 自定义异常：给错误起名字、带错误码
    6. 异常链 raise ... from ...：保留真凶
    7. 裸 except 的危害：把真 bug 也吞了
"""
import json


def demo_order_ok():
    print("【1】不出错时：try → else → finally")
    try:
        print("  A. try 里：开始算 10 / 2")
        x = 10 / 2
    except ZeroDivisionError:
        print("  B. except 里：不会走到这里")
    else:
        print("  C. else 里：算成功了，x =", x)
    finally:
        print("  D. finally 里：不管成不成功都走这里")


def demo_order_fail():
    print("【2】出错时：try → except → finally（else 不执行）")
    try:
        print("  A. try 里：开始算 10 / 0")
        x = 10 / 0
        print("  B. 这一行永远不会执行")
    except ZeroDivisionError as e:
        print("  C. except 里：抓到", type(e).__name__, "→", e)
    else:
        print("  D. else 里：不会走到这里")
    finally:
        print("  E. finally 里：不管成不成功都走这里")


def demo_types():
    print("【3】五种常见异常，长什么样")
    cases = [
        ("把文字转数字", lambda: int("abc")),
        ("除以零", lambda: 1 / 0),
        ("字典里找不存在的键", lambda: {"a": 1}["b"]),
        ("打开不存在的文件", lambda: open("不存在的文件.txt", encoding="utf-8")),
        ("解析坏掉的 JSON", lambda: json.loads("{bad")),
    ]
    for name, fn in cases:
        try:
            fn()
        except Exception as e:
            print("  %s → %s: %s" % (name, type(e).__name__, e))


def demo_subclass():
    print("【4】子类要写在父类前面：JSONDecodeError 是 ValueError 的儿子")
    print("  issubclass(JSONDecodeError, ValueError) =",
          issubclass(json.JSONDecodeError, ValueError))
    try:
        json.loads("{bad")
    except ValueError:                   # 父类写在前面：先把子类接走了
        print("  父类 except ValueError 写在前面 → 它把 JSONDecodeError 也接住了")
    except json.JSONDecodeError:         # 这行永远轮不到
        print("  这行永远不会执行（死代码）")
    try:
        json.loads("{bad")
    except json.JSONDecodeError as e:    # 子类写前面，才抓得精确
        print("  子类 except JSONDecodeError 写在前面 → 精确抓到", type(e).__name__)


def demo_raise():
    print("【5】raise：自己主动抛异常，把不合理挡在门口")

    def check_age(age):
        if not isinstance(age, int) or isinstance(age, bool):
            raise TypeError("年龄必须是整数，收到 %s" % type(age).__name__)
        if age < 0 or age > 150:
            raise ValueError("年龄不合理：%d" % age)
        return age

    for bad in ["十八", -3, 200]:
        try:
            check_age(bad)
        except (TypeError, ValueError) as e:
            print("  输入 %r → %s: %s" % (bad, type(e).__name__, e))
    print("  输入 30 → 返回", check_age(30))


class ServiceError(Exception):
    """服务层自己的异常：除了消息，还多带两个字段（错误码、HTTP 状态码）"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)        # 让 str(e) 等于 message
        self.code = code                 # 给程序看：EMPTY_TEXT / TOO_LONG ...
        self.message = message           # 给人看：中文说明
        self.http_status = http_status   # 给 HTTP 层看：400 / 413 ...


def demo_custom():
    print("【6】自定义异常：给错误起名字，带上给程序看的错误码")
    try:
        raise ServiceError("EMPTY_TEXT", "消息不能为空", 400)
    except ServiceError as e:
        print("  code=%s http_status=%d message=%s" % (e.code, e.http_status, e.message))
    e2 = ServiceError("TOO_LONG", "消息太长", 413)
    print("  isinstance(e2, Exception) =", isinstance(e2, Exception))
    print("  str(e2) =", str(e2))


def demo_chain():
    print("【7】异常链 raise ... from ...：保留「真凶」")

    def load_config(raw):
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError("配置不是合法 JSON") from e

    try:
        load_config("{oops")
    except ValueError as e:
        print("  外层：%s: %s" % (type(e).__name__, e))
        print("  真凶：%s: %s" % (type(e.__cause__).__name__, e.__cause__))


def demo_bare_except():
    print("【8】裸 except 的危害：把真 bug 也吞了")

    def add_one(x):
        return x + 1

    def swallow_all(fn, *args):
        try:
            return fn(*args)
        except:                       # 裸 except：连 TypeError 都吞掉
            return "出错了"

    def only_type_error(fn, *args):
        try:
            return fn(*args)
        except TypeError as e:        # 只抓自己认识的
            return "TypeError: %s" % e

    print("  swallow_all(add_one, 1) =", swallow_all(add_one, 1))
    print("  swallow_all(add_one, 'a') =", swallow_all(add_one, "a"), "← 错误被吞，调用方以为没事")
    print("  only_type_error(add_one, 'a') =", only_type_error(add_one, "a"))
    # 真正危险的：名字写错也是「错误」，裸 except 一样吞
    def buggy():
        return totle                 # 故意写错：totle 没定义

    try:
        buggy()
    except NameError as e:
        print("  不吞的话能看到：NameError:", e)
    print("  被吞的话只会看到：", swallow_all(buggy), "← 没人知道代码里有拼写错误")


if __name__ == "__main__":
    demo_order_ok()
    demo_order_fail()
    demo_types()
    demo_subclass()
    demo_raise()
    demo_custom()
    demo_chain()
    demo_bare_except()
