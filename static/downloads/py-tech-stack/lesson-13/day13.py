# -*- coding: utf-8 -*-
"""day13.py —— 第 13 课：正式版批量重命名，八个小零件一个个拆开看

正式版工具 day13_rename_pro.py 是把下面八段拼起来的。
先看懂零件，再看整机，最后你自己就能改。

    第 1 部分  os.walk 到底交给你什么
    第 2 部分  递归有多深：数一数每一层
    第 3 部分  时间戳 → 日期（数学小灶）
    第 4 部分  os.makedirs 与 exist_ok
    第 5 部分  shutil.move 与 os.rename 的分工
    第 6 部分  用字典给照片分组
    第 7 部分  编号补零：不补零会出人命
    第 8 部分  sys.argv 与 try/except OSError

跑法（在 code/ 目录下，先跑过 day13_make_album.py）：
    python day13.py
"""

import os
import sys
import time
import shutil

SOURCE = "相册"
TMP = "_tmp13"          # 本课临时实验区，跑完自动删


def title(text):
    """统一的分节标题，省得每段手写一遍。"""
    print("\n" + "=" * 62)
    print(text)
    print("=" * 62)


# ============================================================
# 第 1 部分：os.walk 到底交给你什么
# ============================================================
title("第 1 部分  os.walk 到底交给你什么")

# os.walk 每转一圈，吐给你三样东西。我们只看前 2 圈，不然刷屏。
count = 0
for root, dirs, files in os.walk(SOURCE):
    count += 1
    if count > 2:
        break
    print("第 %d 圈：" % count)
    print("  root  = %r" % root)          # 现在站在哪个文件夹
    print("  dirs  = %r" % dirs)          # 这里还有哪些子文件夹
    print("  files = %d 个，前 3 个是 %r" % (len(files), files[:3]))
    print()

print("一句话记住：root 是「我现在站在哪」，dirs 是「里面还有几间屋」，")
print("           files 是「这间屋里有哪些东西」。")
print("你不需要写循环套循环，os.walk 自己会一层层走完。")

# 顺手记一个坑：目录不存在时 os.walk 不报错，直接什么都不给
empty = list(os.walk("这个文件夹根本不存在"))
print("\n坑：os.walk 对不存在的文件夹不报错，返回 %r" % empty)
print("    所以「程序说没有照片」很可能不是没照片，是路径写错了。")


# ============================================================
# 第 2 部分：递归有多深：数一数每一层
# ============================================================
title("第 2 部分  递归有多深：数一数每一层")

depth_count = {}          # 键 = 第几层，值 = 这一层有几个文件
total = 0
for root, dirs, files in os.walk(SOURCE):
    # 相对路径有几段，就说明在第几层：'相册' 是 0 层，'相册/手机导出' 是 1 层
    rel = os.path.relpath(root, SOURCE)
    level = 0 if rel == "." else len(rel.split(os.sep))
    depth_count[level] = depth_count.get(level, 0) + len(files)
    total += len(files)

for level in sorted(depth_count):
    print("  第 %d 层：%d 个文件" % (level, depth_count[level]))
print("  合计：%d 个文件（包含图片和杂物）" % total)
print("\n注意：%d 个文件里有一部分是 说明.txt / 视频.mp4，" % total)
print("      所以后面还要按扩展名筛一遍，不能见到文件就当照片。")


# ============================================================
# 第 3 部分：时间戳 → 日期（数学小灶）
# ============================================================
title("第 3 部分  时间戳 → 日期（数学小灶）")

stamp = 1701388800                  # 一个真实的时间戳
print("时间戳 %d 的意思是：从 1970-01-01 08:00:00 到现在，过去了 %d 秒。" % (stamp, stamp))

# 数学第一步：一天有多少秒？
#   1 小时 = 60 分 × 60 秒 = 3600 秒
#   1 天   = 24 小时 × 3600 秒 = 86400 秒
seconds_per_day = 24 * 60 * 60
print("\n一天 = 24 × 60 × 60 = %d 秒" % seconds_per_day)

days = stamp / seconds_per_day      # 除法：一共过了多少天
print("%d ÷ %d = %.2f 天" % (stamp, seconds_per_day, days))

years = days / 365                  # 一年按 365 天粗算
print("%.2f ÷ 365 = %.2f 年" % (days, years))
print("→ 1970 年往后推 %.0f 年，落在 2023 年年底，和下面的结果对得上。" % years)

# 电脑帮你算（不用自己除法）
struct = time.localtime(stamp)
print("\n交给电脑算：")
print("  time.localtime(%d) → %s" % (stamp, time.strftime("%Y-%m-%d %H:%M:%S", struct)))
print("  time.strftime('%%Y-%%m-%%d') → %s" % time.strftime("%Y-%m-%d", struct))
print("\n%%Y 四位年 / %%m 两位月 / %%d 两位日 / %%H 时 / %%M 分 / %%S 秒")
print("反方向：time.mktime(time.strptime('2023-12-01','%%Y-%%m-%%d')) = %d"
      % time.mktime(time.strptime("2023-12-01", "%Y-%m-%d")))


# ============================================================
# 第 4 部分：os.makedirs 与 exist_ok
# ============================================================
title("第 4 部分  os.makedirs 与 exist_ok")

if os.path.exists(TMP):
    shutil.rmtree(TMP)

target = os.path.join(TMP, "2023-12-01")
os.makedirs(target)                       # 一次建两层：_tmp13 和 2023-12-01
print("第一次 makedirs(%r) 成功，存在吗？%s" % (target, os.path.exists(target)))

try:
    os.makedirs(target)                   # 第二次就会炸
except FileExistsError as error:
    print("第二次直接 makedirs 报错：%s" % error)

os.makedirs(target, exist_ok=True)        # 加上 exist_ok=True 就不炸了
print("加上 exist_ok=True 之后，再建一次也不报错 —— 这就是它的全部作用。")

# 更阴的一种：目标位置上已经有一个"文件"，你还要建"同名文件夹"
fake = os.path.join(target, "占位.jpg")
open(fake, "w").close()
try:
    os.makedirs(fake, exist_ok=True)
except FileExistsError as error:
    print("\n注意：exist_ok=True 只管「文件夹已存在」，不管「这里是文件」：")
    print("  %s" % error)


# ============================================================
# 第 5 部分：shutil.move 与 os.rename 的分工
# ============================================================
title("第 5 部分  shutil.move 与 os.rename 的分工")

a = os.path.join(TMP, "原名.txt")
with open(a, "w", encoding="utf-8") as f:
    f.write("我是一个文件")

b = os.path.join(TMP, "新名.txt")
os.rename(a, b)                            # 同一个文件夹里改名
print("os.rename 同文件夹改名：%s → %s" % (os.path.basename(a), os.path.basename(b)))

c = os.path.join(TMP, "2023-12-01", "搬进来的.txt")
shutil.move(b, c)                          # 搬到子文件夹里
print("shutil.move 搬到子文件夹：%s → %s" % (os.path.basename(b), c))
print("\n分工记法：")
print("  os.rename  只能「改名 / 同盘挪位置」，目标文件夹必须已经存在")
print("  shutil.move 能跨文件夹、跨磁盘搬，但目标文件夹必须自己先建好")
print("  本课选 move，因为要把照片从 相册/手机导出/ 搬到 整理后/2023-12-01/ —— 跨了两层")

# 演示"目标文件夹不存在时 move 会怎样"（本机实测会报错，别信网上那句"会自动建"）
d = os.path.join(TMP, "不存在的一层", "文件.txt")
try:
    shutil.move(c, d)
except OSError as error:
    print("\nmove 到一个不存在的文件夹 %r：" % os.path.dirname(d))
    print("  实测报错：%s: %s" % (type(error).__name__, error))
print("  所以正式版里必须先 os.makedirs(目标文件夹, exist_ok=True)，再 move。")


# ============================================================
# 第 6 部分：用字典给照片分组
# ============================================================
title("第 6 部分  用字典给照片分组")

groups = {}
for root, dirs, files in os.walk(SOURCE):
    for name in files:
        if os.path.splitext(name)[1].lower() not in (".jpg", ".jpeg", ".png"):
            continue
        path = os.path.join(root, name)
        day = time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(path)))
        # 第 5 课"新增和修改写法一样"在这里第二次发光：不用先判断有没有
        groups.setdefault(day, []).append(path)

print("按日期分了 %d 堆：" % len(groups))
for day in sorted(groups):
    print("  %s  %3d 张" % (day, len(groups[day])))

print("\nsetdefault(键, 默认值)：键不在就先塞一个默认值进去，再返回它。")
print("等价写法是 if day not in groups: groups[day] = [] 再 append，少两行。")


# ============================================================
# 第 7 部分：编号补零：不补零会出人命
# ============================================================
title("第 7 部分  编号补零：不补零会出人命")

no_pad = ["旅行_%d.jpg" % i for i in range(1, 13)]      # 不补零
padded = ["旅行_%03d.jpg" % i for i in range(1, 13)]    # 补零三位

print("不补零，排序后：")
print("  " + "  ".join(sorted(no_pad)[:6]))
print("补零三位，排序后：")
print("  " + "  ".join(sorted(padded)[:6]))

print("\n为什么？因为电脑排「文字」是一位一位比大小的：")
print("  '旅行_10' 和 '旅行_2' 比，前 6 个字一模一样，第 7 位 '1' 比 '2' 小，")
print("  所以 '旅行_10' 排在 '旅行_2' 前面 —— 相册里就变成 1, 10, 11, 12, 2, 3 ……")
print("\n两种补零写法，效果完全一样：")
print("  %%03d 写法：%r" % ("旅行_%03d.jpg" % 7))
print("  f-string：%r" % f"旅行_{7:03d}.jpg")
print("  %%d 是整数 / 0 是补零 / 3 是占三位。7 → 007，70 → 070，700 → 700")


# ============================================================
# 第 8 部分：sys.argv 与 try/except OSError
# ============================================================
title("第 8 部分  sys.argv 与 try/except OSError")

print("sys.argv 就是你敲命令时那些词的清单：")
print("  你敲的：python day13.py --go")
print("  sys.argv = %r" % (sys.argv,))
print("  第 0 个永远是脚本名，后面的才是你额外加的。")
print("  所以判断 '--go' in sys.argv 就知道用户要不要真干。")
print("  注意：不带参数跑时 sys.argv 只有 1 个元素，写 sys.argv[1] 会 IndexError。")

# 批量操作里最常见的两类错误
print("\n批量操作要包 try/except，因为 500 个文件里总有 1 个在跟你作对：")
try:
    os.remove(os.path.join(TMP, "根本没有这个文件.txt"))
except OSError as error:
    print("  删一个不存在的文件 → %s: %s" % (type(error).__name__, error))
print("  为什么抓 OSError 而不是 Exception？因为文件类错误（找不到/没权限/被占用）")
print("  全都是 OSError 的子孙，抓它一个就够，别的真 bug 还能正常报出来。")

# 收尾：把实验区删掉
shutil.rmtree(TMP)
print("\n临时实验区 %s/ 已清理。" % TMP)
