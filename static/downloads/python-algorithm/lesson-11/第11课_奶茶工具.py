# -*- coding: utf-8 -*-
"""第11课 · 自定义模块：奶茶店「算账工具箱」。

这个文件本身不打印任何东西（除了末尾的 self-test）。
它的作用是把常用的算账函数打包，供主程序 import 后复用。
这就是「模块」——一个 .py 文件就是一个模块。
"""

# 模块级变量：属于整个模块，import 后可用 模块名.变量名 访问
SHOP_NAME = "奶茶小店"


def calc_subtotal(price, count):
    """算小计：单价 × 数量。"""
    return price * count


def apply_discount(total, threshold=50, off=8):
    """满减：满 threshold 减 off。返回（优惠后金额，是否享受优惠）。"""
    if total >= threshold:
        return total - off, True
    return total, False


def format_line(name, price, count):
    """把一行订单格式化成小票文字。"""
    return "  {} x {} = {:.1f} 元".format(name, count, price * count)


# __name__ 演示：被别的文件 import 时，__name__ 是模块名，不等于 "__main__"，
# 下面这段就不执行；只有直接运行本文件时才会打印。
if __name__ == "__main__":
    print("【模块自测】你现在是直接运行工具模块，所以看到这段话。")
    print("  自测：12 元 x 3 杯 =", calc_subtotal(12, 3), "元")
