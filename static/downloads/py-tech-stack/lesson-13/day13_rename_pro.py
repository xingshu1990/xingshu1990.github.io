# -*- coding: utf-8 -*-
"""day13_rename_pro.py —— 第 13 课：批量重命名·正式版 v2.0

和第 12 课的 v1.0 比，多了五件"敢用在真数据上"的本事：
    1. 递归子文件夹      os.walk —— 三个夹子里的照片一次全扫到
    2. 按拍摄日期分组建目录  os.path.getmtime + time.strftime + os.makedirs
    3. 重名自动避让       目标已存在就加 _1 / _2 后缀，绝不覆盖
    4. 命令行开关         python xxx.py --go 才真动手，不带参数永远只是预览
    5. 完整日志 + 一键回滚  整理日志.json 记下每一条 src→dst，反着走一遍就复原

跑法（在 code/ 目录下）：
    python day13_rename_pro.py          预览，只算不改
    python day13_rename_pro.py --go     真执行
    python day13_undo_pro.py            回滚
"""

import os
import sys
import json
import time
import shutil

# ============ 配置区：所有要调的东西都在这里，函数里不许写死 ============

SOURCE = "相册"                 # 源文件夹（可以含多层子文件夹）
OUTPUT = "整理后"               # 输出根目录，下面会自动建 2023-12-01 这样的日期文件夹
IMG_EXTS = (".jpg", ".jpeg", ".png", ".heic", ".gif")   # 只认这几种扩展名
LOG_FILE = "整理日志.json"      # 日志文件名（回滚要靠它）
NAME_HEAD = "旅行"              # 新名字的开头
PROGRESS_EVERY = 100            # 每处理多少张报一次进度


# ============ 第 1 步：递归扫出所有图片 ============

def find_images(source):
    """递归遍历 source，返回所有图片的完整路径列表。

    os.walk 是本课第一个新东西。它像一个"挨家挨户敲门的快递员"：
        每敲开一扇门，就交给你三样东西——
        root  ：现在这扇门的路径，比如 '相册/手机导出'
        dirs  ：这扇门里还有哪些子文件夹（列表）
        files ：这扇门里有哪些文件（列表，只有名字，不带路径）
    它自己会一层层往下走，你不用写循环套循环。
    """
    found = []                              # 准备一个空列表装结果
    for root, dirs, files in os.walk(source):   # 每转一圈 = 敲开一扇门
        dirs.sort()                         # 把子文件夹排序，保证每次走的顺序一样
        for name in files:                  # 只关心文件，不关心子文件夹
            ext = os.path.splitext(name)[1].lower()   # 取扩展名并统一小写
            if ext in IMG_EXTS:             # 在白名单里才算图片
                found.append(os.path.join(root, name))   # 拼成完整路径再存
    found.sort()                            # 整体排序：同样的数据，每次结果都一样
    return found


# ============ 第 2 步：问出"这张照片是哪天拍的" ============

def shot_day(path):
    """返回 '2023-12-01' 这样的日期字符串。

    三个函数接力，一步都不能少：
        os.path.getmtime(path)   问操作系统：这个文件最后修改是第几秒（时间戳）
        time.localtime(秒)       把"第几秒"翻译成本地时区的年月日时分秒
        time.strftime(格式, 结构) 把年月日时分秒按你给的格式拼成文字
    """
    seconds = os.path.getmtime(path)            # 拿到时间戳，一个整数
    struct = time.localtime(seconds)            # 翻译成"年月日时分秒"的结构
    return time.strftime("%Y-%m-%d", struct)    # %Y 四位年 %m 两位月 %d 两位日


# ============ 第 3 步：算出完整的"搬家计划"，一个文件都不动 ============

def build_plan(paths):
    """把 500 条路径算成 500 条 {src, dst, day, size}。只算，不动手。

    这就是"干跑（dry run）"的核心：先把整张施工图算完，
    人看过了，再交给 execute() 照着做。算错了最多白算，做错了没法撤回。
    """
    # --- 3.1 先按日期把照片分堆：{"2023-12-01": [路径, 路径...], ...}
    groups = {}
    for path in paths:
        day = shot_day(path)                # 问出这张是哪天
        if day not in groups:               # 第一次见到这一天，先建个空抽屉
            groups[day] = []
        groups[day].append(path)            # 把路径丢进对应抽屉

    # --- 3.2 一天一天地编号
    plan = []
    used = set()                            # 已经"预定"出去的目标路径，防止自己撞自己
    for day in sorted(groups):              # sorted 让日期从早到晚
        items = sorted(groups[day])         # 同一天内也排序，保证编号稳定可复现
        day_tag = day.replace("-", "")      # '2023-12-01' → '20231201'，文件名里不要横杠
        for number, src in enumerate(items, start=1):
            ext = os.path.splitext(src)[1].lower()   # 扩展名统一小写（.JPG → .jpg）
            # %03d：整数占 3 位，不够前面补 0。1→001，12→012，123→123
            base = "%s_%s_%03d" % (NAME_HEAD, day_tag, number)
            new_name = base + ext
            dst = os.path.join(OUTPUT, day, new_name)

            # --- 3.3 撞名了就往后挪，绝不覆盖
            suffix = 1
            while os.path.exists(dst) or dst in used:
                new_name = "%s_%d%s" % (base, suffix, ext)   # 旅行_20231201_001_1.jpg
                dst = os.path.join(OUTPUT, day, new_name)
                suffix += 1
            used.add(dst)                   # 占住这个名字，后面的别想抢

            plan.append({
                "src": src,                 # 从哪来
                "dst": dst,                 # 到哪去
                "day": day,                 # 属于哪一天
                "size": os.path.getsize(src),   # 多少字节，用来算总大小
            })
    return plan


# ============ 第 4 步：把计划打印成人能看懂的样子 ============

def show_plan(plan, paths_count):
    """按日期分组打印预览表。500 行没人看，所以每天只显示前 3 条。"""
    print("-" * 66)
    print("扫描结果：源文件夹里共 %d 个图片文件" % paths_count)
    print("-" * 66)

    # 先证明"递归"真的生效了：按最外层子文件夹统计来源
    from_where = {}
    for item in plan:
        rel = os.path.relpath(item["src"], SOURCE)   # '手机导出\\IMG_0001.jpg'
        first = rel.split(os.sep)[0]                 # 取第一段 = 子文件夹名
        from_where[first] = from_where.get(first, 0) + 1
    if len(from_where) > 1:                          # 有多个来源才值得说
        print("来源分布：" + " ｜ ".join(
            "%s %d 张" % (k, v) for k, v in sorted(from_where.items())))

    # 再按日期分一次组（这里是为了显示，不改数据）
    by_day = {}
    for item in plan:
        by_day.setdefault(item["day"], []).append(item)

    total_size = 0
    for day in sorted(by_day):
        items = by_day[day]
        day_size = sum(x["size"] for x in items)     # 当天总字节
        total_size += day_size
        print("\n【%s】%d 张，合计 %.1f MB" % (day, len(items), day_size / 1024 / 1024))
        for item in items[:3]:                       # 只显示前 3 条
            print("    %s" % item["src"])
            print("      → %s" % item["dst"])
        if len(items) > 3:
            print("    …… 还有 %d 张，格式同上" % (len(items) - 3))

    # ---- 汇总统计（数学小灶在这一段）----
    days = len(by_day)
    print("\n" + "=" * 66)
    print("汇总")
    print("=" * 66)
    print("  图片总数      %d 张" % len(plan))
    print("  涉及天数      %d 天" % days)
    print("  平均每天      %.1f 张" % (len(plan) / days))        # 总数 ÷ 天数
    print("  总大小        %.2f MB" % (total_size / 1024 / 1024))  # 字节→MB 要除两次 1024
    print("  最大的一天    %s（%d 张，占 %.1f%%）"
          % (max(by_day, key=lambda d: len(by_day[d])),          # 张数最多的那天
             max(len(v) for v in by_day.values()),
             max(len(v) for v in by_day.values()) / len(plan) * 100))   # 占比 = 部分÷总数×100
    print("  最小的一天    %s（%d 张）"
          % (min(by_day, key=lambda d: len(by_day[d])),          # 张数最少的那天
             min(len(v) for v in by_day.values())))


# ============ 第 5 步：照着计划真搬家 ============

def execute(plan):
    """按计划移动文件，边做边记日志。返回 (成功数, 失败列表)。"""
    done = []                       # 成功搬走的记录
    failed = []                     # 失败的记录
    total = len(plan)
    start = time.time()             # 记下开始时刻，最后算耗时

    for index, item in enumerate(plan, start=1):
        src, dst = item["src"], item["dst"]
        try:
            # 目标文件夹可能还不存在，先建。exist_ok=True = 已经有了也别报错
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            # 最后一道保险：动手前再确认一次目标不存在
            if os.path.exists(dst):
                failed.append({"src": src, "reason": "目标已存在"})
                continue
            shutil.move(src, dst)   # move = 跨文件夹搬运（rename 只能同盘改名）
            done.append(item)
        except OSError as error:    # 磁盘满、权限不足、文件被占用都会走这里
            failed.append({"src": src, "reason": str(error)})

        # 每 100 张报一次进度，让人知道程序还活着
        if index % PROGRESS_EVERY == 0 or index == total:
            print("  进度 %d/%d ……" % (index, total))

    cost = time.time() - start      # 结束时刻减开始时刻 = 耗时（秒）
    print("  耗时 %.2f 秒，平均每张 %.1f 毫秒"
          % (cost, cost * 1000 / total if total else 0))
    return done, failed


# ============ 第 6 步：日志落盘 ============

def write_log(done, failed):
    """把成功和失败都写进 JSON。日志 = 后悔药，没有它就不敢批量动手。"""
    record = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),   # 什么时候干的
        "source": SOURCE,
        "output": OUTPUT,
        "done": done,                                # 成功的，回滚要用
        "failed": failed,                            # 失败的，供人工排查
    }
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    print("  日志已写入 %s（成功 %d 条，失败 %d 条）"
          % (LOG_FILE, len(done), len(failed)))


# ============ 主流程 ============

def main():
    # sys.argv 是"命令行参数列表"。第一个永远是脚本名本身，
    # 所以 sys.argv[0] 是 'day13_rename_pro.py'，
    # 你额外敲的 --go 就落在 sys.argv[1]。
    go = "--go" in sys.argv

    print("=" * 66)
    print("批量整理照片 v2.0   ｜  模式：%s" % ("执行（会真的移动文件）" if go else "预览（一个字节都不动）"))
    print("=" * 66)

    if not os.path.exists(SOURCE):      # 先问再动手：源文件夹都没有就别往下走
        print("找不到文件夹：%s" % SOURCE)
        print("请先运行 python day13_make_album.py 造测试数据")
        return

    paths = find_images(SOURCE)
    if not paths:
        print("源文件夹里没有可处理的图片（可能已经整理过了）。")
        print("想重来一遍：python day13_make_album.py")
        return

    plan = build_plan(paths)
    show_plan(plan, len(paths))

    print()
    if not go:
        print("【预览模式】以上全是算出来的，磁盘上什么都没变。")
        print("确认无误后，加 --go 再跑一次：python day13_rename_pro.py --go")
        return

    print("【执行模式】开始搬运 ……")
    done, failed = execute(plan)
    print()
    print("完成：成功 %d 张，失败 %d 张" % (len(done), len(failed)))
    for bad in failed[:5]:              # 失败的最多列 5 条，别刷屏
        print("  失败：%s ｜ 原因：%s" % (bad["src"], bad["reason"]))
    write_log(done, failed)

    print()
    print("现在 %s/ 下面是这样：" % OUTPUT)
    for day in sorted(os.listdir(OUTPUT)):
        folder = os.path.join(OUTPUT, day)
        if os.path.isdir(folder):
            print("  %s/  %d 个文件" % (day, len(os.listdir(folder))))
    print("\n想撤销：python day13_undo_pro.py")


if __name__ == "__main__":
    main()
