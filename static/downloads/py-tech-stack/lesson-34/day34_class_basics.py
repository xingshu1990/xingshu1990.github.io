# -*- coding: utf-8 -*-
"""
day34_class_basics.py —— 第 34 课·第 1 站：类（class）到底在讲什么

一句话：类 = 图纸，实例 = 按图纸造出来的东西。
    类属性  写在 class 里、函数外面 —— 所有实例共用一份（出厂设置）
    实例属性 写在 __init__ 里、带 self. —— 每个对象自己一份
    方法    写在 class 里的函数；第一个参数 self 就是「调用它的那个对象」
    @classmethod  第一个参数是 cls（类自己），常用来做「另一种造对象的方式」
    @staticmethod 没有 self 也没有 cls，只是挂在类下面方便调用的普通函数
    继承    class 子类(父类)：子类自动拥有父类的属性和方法，可以加自己的

运行：python day34_class_basics.py
"""
print("=" * 72)
print("① 类属性 vs 实例属性：一个共用，一个各管各")
print("=" * 72)


class ChatServiceLite:
    """迷你版服务：只数单子、查长度"""

    service_name = "assistant34"          # 类属性：写在 class 里、方法外面

    def __init__(self, max_text=200):
        self.max_text = max_text          # 实例属性：每个对象自己一份
        self.requests = 0                 # 实例属性：每个对象自己一份

    def ask(self, text):                  # 方法：self 就是「调用它的那个对象」
        self.requests += 1
        if len(text) > self.max_text:
            return "TOO_LONG（%d 字 > 上限 %d 字）" % (len(text), self.max_text)
        return "OK"

    def __repr__(self):                   # 打印对象时显示什么（不给就显示内存地址）
        return "<ChatServiceLite max_text=%d requests=%d>" % (self.max_text, self.requests)


a = ChatServiceLite()                     # 图纸 A：上限 200
b = ChatServiceLite(max_text=5)           # 图纸 B：上限 5
print("a.ask('番茄还有货吗？') →", a.ask("番茄还有货吗？"))
print("b.ask('番茄还有货吗？') →", b.ask("番茄还有货吗？"))
print("a.requests =", a.requests, "｜ b.requests =", b.requests, "（各数各的，互不影响）")
print("a.service_name =", a.service_name, "｜ b.service_name =", b.service_name)
print("两者读的是同一个类属性 ChatServiceLite.service_name =", ChatServiceLite.service_name)

print()
print("-- 给 b 单独改 service_name：不是改类属性，而是给 b 新建了一个同名实例属性 --")
b.service_name = "b-专用"
print("b.service_name =", b.service_name, "｜ a.service_name =", a.service_name,
      "｜ 类属性 =", ChatServiceLite.service_name)

print()
print("=" * 72)
print("② 可变类属性陷阱：列表写在 class 里，会被所有实例共享")
print("=" * 72)


class BadBox:
    items = []                            # 危险！列表是类属性，所有实例共用同一个

    def add(self, x):
        self.items.append(x)


class GoodBox:
    def __init__(self):
        self.items = []                   # 正确！每个实例在 __init__ 里新建自己的列表

    def add(self, x):
        self.items.append(x)


b1, b2 = BadBox(), BadBox()
b1.add("苹果")
print("BadBox：b1 加了苹果后，b2.items =", b2.items, "（串数据了！）")
g1, g2 = GoodBox(), GoodBox()
g1.add("苹果")
print("GoodBox：g1 加了苹果后，g2.items =", g2.items, "（正常）")

print()
print("=" * 72)
print("③ 继承：子类自动拥有父类的东西，还可以加自己的")
print("=" * 72)


class ServiceError(Exception):
    """继承 Exception：于是它也是一个「异常」，可以被 raise 和 except"""

    def __init__(self, code, message, http_status=400):
        super().__init__(message)         # 让 str(e) 等于 message
        self.code = code
        self.message = message
        self.http_status = http_status


e = ServiceError("TOO_LONG", "消息太长", 413)
print("e.code =", e.code, "｜ e.message =", e.message, "｜ e.http_status =", e.http_status)
print("str(e) =", str(e), "｜ isinstance(e, Exception) =", isinstance(e, Exception))
print("issubclass(ServiceError, Exception) =", issubclass(ServiceError, Exception))

try:
    raise e
except Exception as ex:                   # 用父类 Exception 也能接住子类
    print("用 except Exception 接住了子类：", type(ex).__name__, str(ex))

print()
print("=" * 72)
print("④ @classmethod vs @staticmethod")
print("=" * 72)


class Temperature:
    scale = "C"

    def __init__(self, deg):
        self.deg = deg

    @classmethod
    def from_fahrenheit(cls, f):          # cls = 类本身，方便以后被子类继承
        return cls((f - 32) * 5 / 9)

    @staticmethod
    def c_to_f(c):                        # 没有 self / cls，纯工具函数
        return c * 9 / 5 + 32


t = Temperature.from_fahrenheit(212)      # 用类直接调 classmethod，不用先造对象
print("212°F →", round(t.deg, 4), "°C")
print("100°C →", Temperature.c_to_f(100), "°F（staticmethod 直接当工具用）")

print()
print("=" * 72)
print("⑤ 本节小结（对照 assistant34/config.py 看）")
print("=" * 72)
print("- Config.DEFAULTS 是类属性（出厂设置，别改）")
print("- cfg.port 是实例属性（每个 Config 对象自己一份）")
print("- Config.from_env / from_cli 是 classmethod（另一种造对象的方式）")
print("- Config._coerce 是 classmethod（所有入口共用的校验关）")
print("- ConfigError 继承 ValueError（所以 except ValueError 能接住它）")
