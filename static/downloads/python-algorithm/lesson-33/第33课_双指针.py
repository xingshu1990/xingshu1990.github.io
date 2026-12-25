# -*- coding: utf-8 -*-
"""
第 33 课：双指针
================================================
生活引入：奶茶店"凑单"——菜单按价格从低到高排好，
         找两杯刚好凑成预算。用两个"手指"从头尾往中间夹。
本课核心：双指针（Two Pointers）——用两个下标在列表上移动，
         一趟扫描解决查找/去重问题，把 O(n²) 降到 O(n)。
运行环境：python 第33课_双指针.py（Python 3.13）
"""

import timeit

SEP = "=" * 62


def two_sum_brute(arr, target):
    """暴力法：两层循环两两试，返回 (左下标, 右下标, 比较次数)"""
    steps = 0
    n = len(arr)
    for i in range(n):
        for j in range(i + 1, n):
            steps += 1
            if arr[i] + arr[j] == target:
                return i, j, steps
    return None, None, steps


def two_sum_pointer(arr, target, show=False):
    """双指针法：有序数组，左右夹逼，返回 (左下标, 右下标, 比较次数)"""
    left = 0
    right = len(arr) - 1
    steps = 0
    while left < right:
        steps += 1
        total = arr[left] + arr[right]
        if show:
            print(f"    第{steps}步: left={left}({arr[left]}) + right={right}({arr[right]}) = {total}", end="")
            if total == target:
                print("  -> 命中！")
            elif total > target:
                print("  -> 太大，收右边 right-1")
            else:
                print("  -> 太小，抬左边 left+1")
        if total == target:
            return left, right, steps
        elif total > target:
            right -= 1
        else:
            left += 1
    return None, None, steps


def remove_duplicates(arr):
    """同向双指针原地去重：slow 写、fast 读，返回新长度"""
    if len(arr) == 0:
        return 0
    slow = 0
    for fast in range(1, len(arr)):
        if arr[fast] != arr[slow]:
            slow += 1
            arr[slow] = arr[fast]
    return slow + 1


def section1_intro():
    print(SEP)
    print("第 1 段：双指针是什么（生活引入）")
    print(SEP)
    menu = [8, 10, 12, 15, 16, 18, 20]
    print("奶茶店菜单（价格已从低到高排好）：", menu)
    print("顾客预算 28 元，想找两杯刚好凑成 28 元。")
    print()
    print("双指针 = 用两个下标当'手指'：")
    print("  · left（左手指）从最左边往右走")
    print("  · right（右手指）从最右边往左走")
    print("  · 两杯加起来：太大就收右边，太小就抬左边，每次只动一个手指")
    print()
    print(f"开局：left=0 -> {menu[0]} 元，right={len(menu)-1} -> {menu[-1]} 元")
    print(f"合计 {menu[0] + menu[-1]} 元，刚好等于预算 28，第一步就命中！")
    print("换个目标 23 元：8+20=28 太大 -> 收右边到 18 -> 8+18=26 还大 -> 收到 15 -> 8+15=23 命中。")
    print("前提：列表必须有序！这正是上一课归并排序排好的用武之地。")


def section2_compare():
    print()
    print(SEP)
    print("第 2 段：暴力法 vs 双指针法（数比较次数）")
    print(SEP)
    arr = [8, 10, 12, 15, 16, 18, 20]
    target = 28
    bi, bj, bsteps = two_sum_brute(arr, target)
    pi, pj, psteps = two_sum_pointer(arr, target)
    print(f"目标价 {target} 元，菜单 {arr}")
    print(f"暴力法：下标 ({bi},{bj}) = {arr[bi]}+{arr[bj]}，比较 {bsteps} 次")
    print(f"双指针：下标 ({pi},{pj}) = {arr[pi]}+{arr[pj]}，比较 {psteps} 次")
    print(f"-> 同样答案，双指针少比 {bsteps - psteps} 次")
    bi, bj, bsteps = two_sum_brute(arr, 45)
    pi, pj, psteps = two_sum_pointer(arr, 45)
    print()
    print("目标价 45 元（菜单里凑不出）：")
    print(f"暴力法：返回 ({bi},{bj})，比较 {bsteps} 次")
    print(f"双指针：返回 ({pi},{pj})，比较 {psteps} 次")


def section3_trace():
    print()
    print(SEP)
    print("第 3 段：逐轮演示——两个手指怎么移动")
    print(SEP)
    arr = [8, 10, 12, 15, 16, 18, 20]
    print(f"菜单 {arr}，目标 28 元，看每一步怎么走：")
    i, j, steps = two_sum_pointer(arr, 28, show=True)
    print(f"结果：第 {steps} 步命中，下标 ({i},{j})，{arr[i]}+{arr[j]}={arr[i]+arr[j]}")


def section4_complexity():
    print()
    print(SEP)
    print("第 4 段：复杂度 + 边界情况")
    print(SEP)
    print("时间复杂度：")
    print("  · 暴力法：两层循环，最坏 n(n-1)/2 次 -> O(n²)")
    print("  · 双指针：每个元素最多被看一次 -> O(n)")
    print("空间复杂度：只用了 left/right 两个变量 -> O(1)")
    print()
    print("边界测试：")
    cases = [
        ([], 10, "空列表"),
        ([5], 10, "单个元素（不能自己配自己）"),
        ([8, 10, 12, 15, 16, 18, 20], 18, "两数相邻"),
        ([8, 10, 12, 15, 16, 18, 20], 28, "首尾配对"),
    ]
    for arr, target, name in cases:
        i, j, steps = two_sum_pointer(arr, target)
        print(f"  {name}: 目标{target} -> ({i},{j})，比 {steps} 次")
    print()
    arr = [10, 10, 10]
    i, j, steps = two_sum_pointer(arr, 20)
    print(f"有重复 {arr}，目标 20 -> 下标({i},{j}) = {arr[i]}+{arr[j]}（三杯 10 元，取最左最右两杯）")


def section5_same_direction():
    print()
    print(SEP)
    print("第 5 段：另一种双指针——同向去重（原地删重复）")
    print(SEP)
    print("对撞双指针是'两头往中间'，同向双指针是'一快一慢都往右'。")
    print("有序列表里相同数字挨在一起，用 slow 写、fast 读，一趟去掉重复。")
    print()
    arr = [8, 8, 10, 10, 10, 12, 15, 15]
    print(f"原价目（含重复）：{arr}")
    new_len = remove_duplicates(arr)
    print(f"去重后前 {new_len} 个：{arr[:new_len]}")
    print(f"新长度 {new_len}，原来的 8 个 -> 去掉 {8 - new_len} 个重复")


def section6_practical():
    print()
    print(SEP)
    print("第 6 段：实战——奶茶店凑单助手")
    print(SEP)
    orders = [16, 8, 20, 10, 15, 12, 18]
    print(f"今日上架价（乱序）：{orders}")
    menu = sorted(orders)
    print(f"排好序（双指针前提）：{menu}")
    print()
    budgets = [28, 23, 40]
    for b in budgets:
        i, j, steps = two_sum_pointer(menu, b)
        if i is not None:
            print(f"预算 {b} 元 -> 推荐 {menu[i]} 元 + {menu[j]} 元 = {menu[i]+menu[j]} 元（扫 {steps} 步）")
        else:
            print(f"预算 {b} 元 -> 没有刚好凑齐的两杯（扫 {steps} 步）")
    print()
    big = list(range(1, 2001))
    t_brute = timeit.timeit(lambda: two_sum_brute(big, 3999), number=3) / 3
    t_pointer = timeit.timeit(lambda: two_sum_pointer(big, 3999), number=3) / 3
    print("性能实测（2000 个价目找 3999，跑 3 次取平均）：")
    print(f"  暴力法 {t_brute:.6f} 秒 / 双指针 {t_pointer:.6f} 秒 -> 快约 {t_brute/t_pointer:.0f} 倍")
    print("  （一次实测有波动，只看量级差距）")


def main():
    section1_intro()
    section2_compare()
    section3_trace()
    section4_complexity()
    section5_same_direction()
    section6_practical()
    print()
    print(SEP)
    print("本课小结：双指针 = 有序列表上两个下标往中间/同向移动，")
    print("         一趟扫描 O(n) 解决查找配对、去重等问题，比暴力 O(n²) 快。")
    print(SEP)


if __name__ == "__main__":
    main()
