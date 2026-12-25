# -*- coding: utf-8 -*-
"""第11课 · 包内的模块：库存管理。

放在「第11课_奶茶包」文件夹里，用 from 包 import 模块 的方式导入。
"""

# 模块级字典：商品 -> 剩余杯数
STOCK = {"珍珠奶茶": 20, "冰美式": 15, "柠檬水": 30}


def check_stock(name):
    """查库存：没有这个商品就当 0 杯。"""
    return STOCK.get(name, 0)


def sell(name, count):
    """卖货：库存够就扣减并返回 True，不够就返回 False。"""
    if check_stock(name) >= count:
        STOCK[name] -= count
        return True
    return False
