# -*- coding: utf-8 -*-
"""第41课 常见字符串匹配算法：在一大段文字里快速找一句话。
朴素匹配 BF（Brute Force） + KMP（靠前缀表失配不回退）。
本课只用已学知识：字符串、列表、切片、for/while、if、函数、len、time，不引入新语法。
"""

import time

# ============================================================
# 段1：生活引入 + 朴素（暴力）匹配 BF
# 场景：在一段文章里找关键词「发货」第一次出现的位置（Ctrl+F 干的事）
# 术语：text = 主串（大段文字）；pat = 模式串（要找的短词）
#       下标从 0 开始；找到返回起始下标，找不到返回 -1
# ============================================================
print("=" * 64)
print("段1：朴素匹配 BF —— 把短词对齐长文每个起点，逐个字符比")
print("=" * 64)


def brute_force(text, pat):
    """返回 pat 在 text 中第一次出现的下标，找不到返回 -1。"""
    n, m = len(text), len(pat)
    if m == 0:                      # 边界：空模式串约定返回 0
        return 0
    for i in range(n - m + 1):      # i 是对齐起点，最后一个起点是 n - m（含）
        j = 0
        while j < m and text[i + j] == pat[j]:
            j += 1
        if j == m:                  # m 个字符全部相等 = 匹配成功
            return i
    return -1


news = "今日发货通知：上午发货三单，下午发货两单，请查收。"
for kw in ["发货", "到货", "今日", "请查收"]:
    print(f"  在文章中找「{kw}」-> 下标 {brute_force(news, kw)}")
print("  说明：下标是字符在整串里的位置（从 0 数），-1 表示没找到。")

# ============================================================
# 段2：BF 逐起点演示 + 比较次数统计（看清它为什么慢）
# ============================================================
print()
print("=" * 64)
print("段2：BF 逐起点演示（经典例：text=ABABDABACDABABCABAB, pat=ABABCABAB）")
print("=" * 64)


def brute_force_trace(text, pat):
    """打印每个起点比了几个字符，并统计总比较次数。"""
    n, m = len(text), len(pat)
    cmp = 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            cmp += 1                     # 每做一次字符比较就记 1 次
            if text[i + j] != pat[j]:
                break
            j += 1
        print(f"  起点 {i:>2}: 片段 {text[i:i + m]:<{m}} -> 对了 {j}/{m} 个字符")
        if j == m:
            print(f"  => 命中，返回下标 {i}，累计字符比较 {cmp} 次")
            return i, cmp
    print(f"  => 未命中，累计字符比较 {cmp} 次")
    return -1, cmp


T = "ABABDABACDABABCABAB"
P = "ABABCABAB"
idx_bf, cmp_bf = brute_force_trace(T, P)

# ============================================================
# 段3：前缀表 lps（最长相等真前后缀长度）—— KMP 的核心
# 术语：真前后缀 = 不能是整串本身；lps[i] = pat[0:i+1] 里
#       「既是前缀又是后缀」的最长长度。失配时用它决定模式串往右滑多少。
# ============================================================
print()
print("=" * 64)
print("段3：构建前缀表 lps —— 让模式串自己告诉自己「能滑多远」")
print("=" * 64)


def build_lps(pat):
    """返回 lps 列表：lps[i] 是 pat[:i+1] 的最长相等真前后缀长度。"""
    m = len(pat)
    lps = [0] * m
    length = 0          # 当前已确认的最长相等前后缀长度
    i = 1
    while i < m:
        if pat[i] == pat[length]:
            length += 1
            lps[i] = length
            i += 1
        elif length > 0:
            length = lps[length - 1]   # 回退到次长前后缀，主下标 i 不动
        else:
            lps[i] = 0
            i += 1
    return lps


def show_lps(pat):
    lps = build_lps(pat)
    print(f"  模式串: {' '.join(pat)}")
    print(f"  下标  : {' '.join(str(k) for k in range(len(pat)))}")
    print(f"  lps   : {' '.join(str(v) for v in lps)}")
    return lps


lps_demo = show_lps("ABABACA")
print("  读法：lps[4]=3 表示 ABABA 的前 3 位 ABA 与后 3 位 ABA 相同。")
print("  用途：失配时 j 不用归 0，直接退到 lps[j-1]，已比过的前缀不用重比。")
lps_p = show_lps(P)

# ============================================================
# 段4：KMP 匹配主过程 —— 主串指针 i 永不回退
# ============================================================
print()
print("=" * 64)
print("段4：KMP 匹配 —— i 一直往前走，失配只挪 j（靠 lps）")
print("=" * 64)


def kmp_search(text, pat):
    """返回 (首次下标, 字符比较次数)。找不到返回 (-1, cmp)。"""
    n, m = len(text), len(pat)
    if m == 0:
        return 0, 0
    lps = build_lps(pat)
    i = j = 0           # i 指向主串，j 指向模式串
    cmp = 0
    while i < n:
        cmp += 1
        if text[i] == pat[j]:
            i += 1
            j += 1
            if j == m:              # 模式串全部比完 = 命中
                return i - j, cmp   # 起点 = 当前 i 减去模式串长度
        elif j > 0:
            j = lps[j - 1]          # 关键：j 跳到 lps[j-1]，i 不回退
        else:
            i += 1                  # j 已是 0 还失配，主串往前一步
    return -1, cmp


def kmp_trace(text, pat):
    """逐字符演示 i、j 怎么走，返回 (下标, cmp)。"""
    n, m = len(text), len(pat)
    lps = build_lps(pat)
    i = j = 0
    cmp = 0
    while i < n:
        cmp += 1
        if text[i] == pat[j]:
            print(f"  i={i:>2} {text[i]} == pat[{j}] {pat[j]} -> 同进 i={i+1}, j={j+1}")
            i += 1
            j += 1
            if j == m:
                print(f"  => j=={m} 命中，起点 i-j = {i}-{m} = {i - j}，比较 {cmp} 次")
                return i - j, cmp
        elif j > 0:
            old = j
            j = lps[j - 1]
            print(f"  i={i:>2} {text[i]} != pat[{old}] {pat[old]} -> j 从 {old} 退到 lps[{old-1}]={j}，i 不动")
        else:
            print(f"  i={i:>2} {text[i]} != pat[0] {pat[0]} 且 j=0 -> 主串进 i={i+1}")
            i += 1
    print(f"  => 未命中，比较 {cmp} 次")
    return -1, cmp


idx_kmp, cmp_kmp = kmp_trace(T, P)
print(f"  核对：BF 得 {idx_bf}（{cmp_bf} 次比较），KMP 得 {idx_kmp}（{cmp_kmp} 次比较），一致 = {idx_bf == idx_kmp}")

# ============================================================
# 段5：复杂度分析 + 性能实测（大量重复前缀时 BF 退化、KMP 稳定）
# ============================================================
print()
print("=" * 64)
print("段5：性能实测 —— 长串几乎全是 A，模式串 A...AB")
print("=" * 64)
print("  理论：BF 最坏 O(n*m)（大量重复前缀时反复白比）；KMP 稳定 O(n+m)")
print("        空间：BF O(1)，KMP 需 lps 表 O(m)")

big_text = "A" * 4000 + "B"
big_pat = "A" * 40 + "B"


def bf_count_only(text, pat):
    n, m = len(text), len(pat)
    cmp = 0
    for i in range(n - m + 1):
        j = 0
        while j < m:
            cmp += 1
            if text[i + j] != pat[j]:
                break
            j += 1
        if j == m:
            return i, cmp
    return -1, cmp


t0 = time.perf_counter()
i_bf, c_bf = bf_count_only(big_text, big_pat)
t_bf = time.perf_counter() - t0
t0 = time.perf_counter()
i_kmp, c_kmp = kmp_search(big_text, big_pat)
t_kmp = time.perf_counter() - t0
print(f"  文本长 {len(big_text)}，模式长 {len(big_pat)}，正确答案下标 3960")
print(f"  BF : 下标 {i_bf}，字符比较 {c_bf} 次，耗时 {t_bf:.6f} 秒")
print(f"  KMP: 下标 {i_kmp}，字符比较 {c_kmp} 次，耗时 {t_kmp:.6f} 秒")
print(f"  比较次数 KMP 约为 BF 的 {c_bf / c_kmp:.0f} 分之一（结构性差距，时间一次实测有波动）")

# ============================================================
# 段6：边界 + 实战（日志检索所有 ERROR 位置 + 敏感词过滤）
# ============================================================
print()
print("=" * 64)
print("段6：边界测试 + 实战")
print("=" * 64)


def find_all(text, pat):
    """找出 pat 在 text 中【所有】出现下标（可重叠），没有返回 []。"""
    if pat == "":
        return []
    hits = []
    start = 0
    while True:
        idx, _ = kmp_search(text[start:], pat)
        if idx == -1:
            break
        pos = start + idx
        hits.append(pos)
        start = pos + 1          # 从命中处的下一个字符继续，允许重叠
    return hits


# 边界
print("  边界：")
print(f"    空模式串 -> {brute_force('abc', '')}（约定 0）")
print(f"    模式比文本长 -> {brute_force('ab', 'abcd')}")
print(f"    模式=文本 -> {brute_force('abc', 'abc')}")
print(f"    找不到 -> {brute_force('abcdef', 'xyz')}")
print(f"    重叠找全部 'AA' in 'AAAA' -> {find_all('AAAA', 'AA')}（下标 0,1,2）")

# 实战1：日志检索，找出所有 ERROR 的位置
log = "[INFO] 启动成功 | [ERROR] 数据库连接失败 | [INFO] 重试 | [ERROR] 超时"
err_pos = find_all(log, "ERROR")
print(f"\n  实战1 日志检索：共 {len(err_pos)} 处 ERROR，下标 {err_pos}")
for pos in err_pos:
    print(f"    下标 {pos:>2}: {log[pos:pos+13]}")

# 实战2：敏感词过滤（把命中词数出来）
article = "这款产品宣传绝对最好，还说绝对有效，请谨慎判断。"
banned = ["绝对", "最好"]
print(f"\n  实战2 敏感词过滤：")
for word in banned:
    positions = find_all(article, word)
    print(f"    「{word}」出现 {len(positions)} 次，下标 {positions}")
