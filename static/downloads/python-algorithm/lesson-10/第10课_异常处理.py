# -*- coding: utf-8 -*-
"""
第10课 异常处理 · 实战主程序：更结实的奶茶店账本
运行命令：python 第10课_异常处理.py
依赖：仅标准库；演示账本 第10课_账本.txt 由程序自动创建
"""

LEDGER = "第10课_账本.txt"


def make_ledger():
    """【准备】写一个账本：3 行正常数据 + 1 行价格写坏的数据。"""
    rows = ["珍珠奶茶,12.0,2", "冰美式,10.0,1", "柠檬水,abc,3", "热可可,15.0,4"]
    with open(LEDGER, "w", encoding="utf-8") as f:
        for line in rows:
            f.write(line + "\n")
    print(f"账本已写好：{len(rows)} 行（柠檬水那行价格故意写成 abc）")


print("=" * 50)
print("第10课 · 异常处理：让程序遇到意外也不慌")
print("=" * 50)

# ---------- 【1】异常是什么：不处理就崩 ----------
print("\n【1】异常 = 程序运行时出的意外；不处理，程序当场停住")
print("-" * 50)
print("第09课学过：读不存在的文件会 FileNotFoundError 直接崩。")
print("这节课就学会「兜住」它，让程序给句人话、继续往下走。")

# ---------- 【2】try/except 基本结构：兜住文件找不到 ----------
print("\n【2】try/except：可能出错的代码放 try，出错就跳到 except")
print("-" * 50)
try:
    with open("这个文件根本不存在.txt", "r", encoding="utf-8") as f:
        f.read()
    print("读取成功")
except FileNotFoundError:
    print("文件没找到——被 except 兜住了，程序没有崩，继续往下跑。")

# ---------- 【3】捕获指定类型：ValueError ----------
print("\n【3】except 指定类型：只对某一种错对症下药")
print("-" * 50)
bad_price = "abc"
try:
    price = float(bad_price)
    print(f"价格是 {price}")
except ValueError:
    print(f"把「{bad_price}」转成数字失败（ValueError）——文字不能当价格。")

# ---------- 【4】多个 except + 兜底 Exception + else/finally ----------
print("\n【4】多个 except 分支 + else + finally 完整结构")
print("-" * 50)


def safe_divide(a, b):
    """安全除法：演示 try/except/else/finally 四个部分各管什么。"""
    try:
        result = a / b
    except ZeroDivisionError:
        return "除数不能为 0"
    except TypeError:
        return "只能用数字相除"
    except Exception as e:
        return f"其他错误：{e}"
    else:
        return f"结果：{result}"
    finally:
        print("   （finally：不管成功还是失败，这一句都会执行）")


print("10 / 2  →", safe_divide(10, 2))
print("10 / 0  →", safe_divide(10, 0))
print('10 / "2" →', safe_divide(10, "2"))

# ---------- 【5】raise：主动抛出异常（了解） ----------
print("\n【5】raise：自己主动抛一个错（数据不合法时主动拦下）")
print("-" * 50)


def set_price(price):
    if price < 0:  # 价格是负数，不合理
        raise ValueError("价格不能是负数")
    return price


try:
    set_price(-5)
except ValueError as e:
    print(f"主动抛出的错被接住了：{e}")
print("拦住坏数据后，程序还能继续做事。")

# ---------- 【6】实战：更结实的账本程序 ----------
print("\n【6】实战：读账本 + 跳过坏行 + 统计营业额")
print("-" * 50)
make_ledger()


def load_and_sum(path):
    """读账本统计营业额：坏行跳过、文件不存在也不崩。"""
    total = 0.0
    cups = 0
    good = 0
    bad = 0
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    name, price, count = line.split(",")
                    price = float(price)  # 坏数据在这里抛 ValueError
                    count = int(count)
                except ValueError:
                    print(f"  跳过坏行：{line}")
                    bad += 1
                    continue
                total += price * count
                cups += count
                good += 1
    except FileNotFoundError:
        print(f"  账本文件不存在：{path}")
        return
    print(
        f"  统计完成：{good} 行正常，{bad} 行坏数据，"
        f"共 {cups} 杯，营业额 {total} 元"
    )


load_and_sum(LEDGER)
print("再读一个不存在的账本试试（不该崩）：")
load_and_sum("不存在的账本.txt")

print("\n" + "=" * 50)
print("程序全部跑完，退出码应为 0。")
