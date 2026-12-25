# -*- coding: utf-8 -*-
"""
第35课：递归
第三阶段 · 常见算法与设计思想
本课主线：一个函数调用自己来解题 —— 基线条件、递归条件、调用栈
生活场景：奶茶店的"套娃式"问题（倒数、阶乘、嵌套订单、价目表查找）
"""
import sys


# ============ 第1段：递归是什么 —— 函数自己调自己 ============
def countdown(n):
    """从 n 倒数到 1：每打印一个数，就调用自己处理 n-1。"""
    if n <= 0:            # 基线条件：到 0 就不再往下调用
        print("到 0 停！")
        return
    print(n, end=" -> ")
    countdown(n - 1)      # 递归条件：调用自己，但参数更接近基线


print("=== 第1段：倒数（递归就是自己调自己）===")
countdown(5)


# ============ 第2段：递归三要素 —— 阶乘 ============
def factorial(n):
    """n! = n × (n-1) × … × 1，规定 0! = 1。"""
    # 要素1 基线条件：n 为 0 或 1 时直接给答案，不再递归
    if n <= 1:
        return 1
    # 要素2 递归条件：把问题缩小一格，交给自己
    # 要素3 向基线靠近：n-1 比 n 小，总有一天走到 n<=1
    return n * factorial(n - 1)


print("\n=== 第2段：阶乘（递归三要素）===")
for k in [0, 1, 3, 5, 6]:
    print(f"{k}! = {factorial(k)}")


# ============ 第3段：调用栈 —— 看清"递"和"归" ============
def factorial_trace(n, depth=0):
    """带缩进打印调用过程：先一层层'递'下去，再一层层'归'上来。"""
    indent = "  " * depth
    print(f"{indent}进入 factorial({n})")
    if n <= 1:
        print(f"{indent}  到基线，返回 1")
        return 1
    sub = factorial_trace(n - 1, depth + 1)   # 递下去：先算 n-1
    result = n * sub
    print(f"{indent}  返回：{n} × {sub} = {result}")   # 归上来：拿结果算自己
    return result


print("\n=== 第3段：调用栈（3! 的递与归）===")
ans = factorial_trace(3)
print("最终结果:", ans)


# ============ 第4段：斐波那契 —— 递归不一定高效 ============
def fib_recursive(n, counter=None):
    """递归版斐波那契：fib(0)=0, fib(1)=1, fib(n)=fib(n-1)+fib(n-2)。"""
    if counter is not None:
        counter[0] += 1          # 数这个函数一共被调用了多少次
    if n <= 1:
        return n                 # 基线条件
    return fib_recursive(n - 1, counter) + fib_recursive(n - 2, counter)


def fib_loop(n):
    """循环版斐波那契：同样的结果，但每个数只算一次。"""
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


print("\n=== 第4段：斐波那契（递归 vs 循环）===")
for k in [0, 1, 5, 6, 10]:
    c = [0]
    r = fib_recursive(k, c)
    print(f"fib({k}) = 递归 {r} / 循环 {fib_loop(k)}，递归调用 {c[0]} 次")


# ============ 第5段：复杂度与边界 —— 递归的坑 ============
print("\n=== 第5段：复杂度与边界 ===")
print("阶乘边界: 0! =", factorial(0), "/ 1! =", factorial(1))
print("斐波那契边界: fib(0)=", fib_recursive(0), "fib(1)=", fib_recursive(1))


def no_base(n):
    """故意不写基线条件：一路调下去，直到 Python 主动喊停。"""
    return no_base(n + 1)


print("演示没有基线条件的递归（会抛 RecursionError）:")
try:
    no_base(0)
except RecursionError:
    print("  捕获 RecursionError：递归太深，Python 主动喊停（默认上限约 1000 层）")


# ============ 第6段：实战 —— 奶茶店嵌套订单 + 递归二分查找 ============
def sum_orders(order):
    """嵌套订单求和：订单里可能套着小篮（列表），递归把所有金额加起来。"""
    total = 0
    for item in order:
        if isinstance(item, list):        # 遇到小篮，递归进去算
            total += sum_orders(item)
        else:
            total += item                 # 遇到单个金额，直接加
    return total


def binary_search_recursive(arr, target, low=0, high=None):
    """递归二分查找（承接第27课）：有序价目表里找目标价，返回下标或 -1。"""
    if high is None:
        high = len(arr) - 1
    if low > high:
        return -1                          # 基线：找完了，没找到
    mid = (low + high) // 2
    if arr[mid] == target:
        return mid                         # 基线：正好命中
    elif arr[mid] > target:
        return binary_search_recursive(arr, target, low, mid - 1)   # 去左半边
    else:
        return binary_search_recursive(arr, target, mid + 1, high)  # 去右半边


print("\n=== 第6段：实战 ===")
nested = [12, [15, 8], [[20, 10], 18]]
print("嵌套订单:", nested, "-> 合计", sum_orders(nested), "元")
prices = [8, 10, 12, 15, 16, 18, 20]
for t in [15, 20, 9]:
    print(f"价目表 {prices} 找 {t} 元 -> 下标 {binary_search_recursive(prices, t)}")
