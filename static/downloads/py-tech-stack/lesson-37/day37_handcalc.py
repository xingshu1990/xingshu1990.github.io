# -*- coding: utf-8 -*-
"""
day37_handcalc.py —— 第 37 课手算：把「等待账、GIL 账、Amdahl 账、线程内存账」摊开算

数学不好没关系：每段都写出「算式 → 中间值 → 结果」，用计算器按一遍就能复现。
用 fractions.Fraction 存精确分数，避免 0.30000000000000004 这类小数脏值。

用法：
    python day37_handcalc.py
"""
from fractions import Fraction


def frac_str(x):
    """把 Fraction 显示成「小数（分数）」的形式，例如 3.0769（40/13）。"""
    return "%.4f（%s）" % (float(x), x)


def main():
    print("=" * 66)
    print("一、等待账：8 个 I/O 任务，每个等 0.2 秒")
    print("=" * 66)
    n = 8
    wait = Fraction(1, 5)          # 0.2 秒 = 1/5 秒
    serial = n * wait
    print("  串行：%d × %s = %s 秒（实测 1.602 秒，多出的 0.002 秒是函数调用开销）" % (
        n, wait, serial))
    print("  工人数 w 个时：总耗时 = ceil(任务数 ÷ 工人数) × 单个等待时间")
    print("  %-6s %-10s %-14s %-14s" % ("工人数", "每批任务", "理论总耗时", "理论加速比"))
    for w in (1, 2, 4, 8):
        batches = (n + w - 1) // w          # 向上取整：8 个任务给 3 个工人要跑 3 批
        t = batches * wait
        print("  %-6d %-10d %-14s %-14s" % (
            w, batches, "%s 秒" % t, "%s 倍" % (serial / t)))
    print("  注意：工人数 8 时加速比正好 8 倍，再往上加人也没用——任务只有 8 个，多出来的人没活干。")
    print("  吞吐：串行 8 ÷ 1.602 = %.2f 个/秒 ｜ 8 线程 8 ÷ 0.203 = %.2f 个/秒" % (8 / 1.602, 8 / 0.203))
    print()

    print("=" * 66)
    print("二、GIL 账：切换间隔 5 毫秒，为什么 4 个线程跑 CPU 反而略慢")
    print("=" * 66)
    switch = Fraction(5, 1000)          # 0.005 秒
    cpu_serial = Fraction(2022, 1000)   # 实测 2.022 秒（8 个 CPU 任务串行）
    checks = cpu_serial / switch
    print("  串行 CPU 总耗时 2.022 秒 ÷ 切换间隔 0.005 秒 = %s 次「到点检查」" % frac_str(checks))
    print("  每 5 毫秒解释器只问一句「要不要换线程」：CPU 任务没人主动让路，换了也是换个人继续算。")
    for cost_us in (20, 50, 100):
        cost = Fraction(cost_us, 1_000_000)     # 微秒 → 秒
        total = checks * cost
        pct = 100 * total / cpu_serial
        print("  假设每次切换开销 %3d 微秒 → 合计 %.1f × %s = %.4f 秒，占 %.1f%%" % (
            cost_us, float(checks), cost, float(total), float(pct)))
    print("  实测线程池 4 线程加速比 0.89 倍：不是变快了，是切换开销白扣了。")
    print()

    print("=" * 66)
    print("三、Amdahl 定律：能并行的比例 p，决定你最多能快多少")
    print("=" * 66)
    print("  公式：加速比 S = 1 ÷ ( (1 − p) + p ÷ n )")
    print("    p = 能并行的比例（0~1）；n = 核数；1 − p = 只能单干的部分")
    print("  %-8s %-8s %-28s %-10s" % ("可并行p", "核数n", "算式", "S"))
    cases = [
        (Fraction(1, 2), 4),
        (Fraction(9, 10), 4),
        (Fraction(19, 20), 4),
        (Fraction(1, 1), 4),
        (Fraction(9, 10), 8),
        (Fraction(9, 10), 12),
    ]
    for p, cores in cases:
        denom = (1 - p) + p / cores
        s = 1 / denom
        print("  %-8s %-8d 1 ÷ ((1−%s) + %s÷%d) = %-10s %s" % (
            p, cores, p, p, cores, frac_str(denom), "%.2f 倍" % float(s)))
    print("  读法：哪怕 90% 的活都能并行，4 核上限也只有 3.08 倍，不是 4 倍；")
    print("        剩下 10% 的串行部分会把天花板死死压住（8 核 4.71 倍、12 核 5.71 倍）。")
    print()

    print("=" * 66)
    print("四、进程池的启动账：为什么 4 进程拿不到 4 倍")
    print("=" * 66)
    startup = Fraction(235, 1000)       # 实测启动 4 个进程空跑 0.235 秒
    t_serial = Fraction(2061, 1000)     # 实测 CPU 串行 2.061 秒
    ideal = t_serial / 4
    real = ideal + startup
    print("  理想（零开销）：2.061 ÷ 4 = %s 秒 → 加速比 4.00 倍" % frac_str(ideal))
    print("  加上启动开销：%s + 0.235 = %s 秒 → 加速比 %s 倍" % (
        frac_str(ideal), frac_str(real), frac_str(t_serial / real)))
    print("  启动开销占实际耗时：0.235 ÷ %s = %.1f%%" % (
        frac_str(real), float(100 * startup / real)))
    print("  实测 4 进程 0.870 秒（2.37 倍）：比理论 0.750 秒又慢 0.120 秒 →")
    print("  那是「参数 pickle 打包 + 结果寄回 + 进程调度」的通信开销（%.1f%%）。" % (
        float(100 * Fraction(120, 1000) / real)))
    print("  结论：任务越大（2 秒 → 200 秒），启动开销占比越小，加速比越接近 4。")
    print()

    print("=" * 66)
    print("五、线程内存账：为什么「等 1000 个网页」不该开 1000 个线程")
    print("=" * 66)
    stack_mb = 1                 # Windows 线程默认栈预留约 1MB（Linux 常见 8MB）
    for threads in (100, 1000, 10000):
        mem_gb = threads * stack_mb / 1024
        print("  %5d 个线程 × %d MB = %6.1f GB（光栈空间预留，还没算别的）" % (threads, stack_mb, mem_gb))
    print("  asyncio：1 个线程挂 1000 个协程，内存只多几千个很小的对象 → 几十 KB 级")
    print("  所以：少量并发用线程池，上万连接用 asyncio；CPU 活多进程。")
    print()

    print("=" * 66)
    print("六、竞态账：2 个线程各加 5,000 次，为什么会少")
    print("=" * 66)
    times = 5000
    expected = times * 2
    lost_first = 4695            # day37_gil.py 本次实测第 1 次无锁丢的数
    print("  期望：%d × 2 = %d 次" % (times, expected))
    print("  本次实测无锁第 1 次：实际 5,305 次，丢了 %d 次，丢失率 %d ÷ %d = %.2f%%" % (
        lost_first, lost_first, expected, 100 * lost_first / expected))
    print("  加锁：恒等于 %d 次，丢失 0 次。" % expected)
    print("  原理：两次「读 → 写」交错时，后写的人覆盖了先写的人 → 每交错一次少 1。")
    print()

    print("=" * 66)
    print("七、真实业务账：5700 次 ChatService.ask")
    print("=" * 66)
    req = 300 * 19
    t_serial = Fraction(1819, 1000)
    t_proc = Fraction(944, 1000)
    t_thread = Fraction(2330, 1000)
    print("  请求数：300 轮 × 19 条 = %d 次 ｜ 切成 4 份：%d 轮 × 19 = %d 次/份" % (
        req, 300 // 4, (300 // 4) * 19))
    print("  串行吞吐：%d ÷ 1.819 = %.1f 次/秒" % (req, req / float(t_serial)))
    print("  进程池吞吐：%d ÷ 0.944 = %.1f 次/秒（%.2f 倍）" % (req, req / float(t_proc), float(t_serial / t_proc)))
    print("  线程池吞吐：%d ÷ 2.330 = %.1f 次/秒（%.2f 倍，反而变慢）" % (req, req / float(t_thread), float(t_serial / t_thread)))
    print("  每次请求平均耗时：串行 1819 ÷ 5700 = %.3f 毫秒 ｜ 进程池 944 ÷ 5700 = %.3f 毫秒" % (
        float(t_serial * 1000 / req), float(t_proc * 1000 / req)))
    print("  结论：5700 次请求，4 种跑法「成功 5700/5700」与「指纹完全相同」——并发只改速度，不改结果。")


if __name__ == "__main__":
    main()
