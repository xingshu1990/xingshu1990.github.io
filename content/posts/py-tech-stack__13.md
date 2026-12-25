---
title: "第13课｜批量重命名·正式版：500 张照片，从「敢跑」到「敢交差」"
url: "/py-tech-stack/13/"
slug: "13"
date: 2026-12-09T00:00:06+08:00
description: "本课定位：Python 实战第一个项目的正式升级版。第 12 课你已经能改一个文件夹里的 12 张照片；今天把它升级成能处理 500 张、能递归子文件夹、能按拍摄日期自动分文件夹、能干跑预览、能一键回滚的真工具。 上一课…"
categories:
  - Python技术栈
tags:
  - 批量重命名
  - Python技术栈
lesson: 13
---

> **本课定位**：Python 实战第一个项目的**正式升级版**。[第 12 课](/py-tech-stack/12-import/)你已经能改一个文件夹里的 12 张照片；今天把它升级成能处理 500 张、能递归子文件夹、能按拍摄日期自动分文件夹、能干跑预览、能一键回滚的真工具。
>
> **上一课回顾**：[第 12 课](/py-tech-stack/12-import/)你学会了 `import` 模块，做了 `day12_rename.py`——预览 → 改名 → 写[日志](/py-tech-stack/33/) → 回滚。那是一个能用的雏形，但它有五个「不敢用在真数据上」的短板。今天一个一个补掉。
>
> **本课路线**：拆零件（8 个）→ 造 500 个测试文件 → 拼成正式工具 → 撞名实验 → 回滚 → 作业 + 自测。

---

## 一、生活化引入：从「我自己看看」到「我要交给别人」

想象两件事，难度完全不是一回事：

| | 场景 A：自己的照片 | 场景 B：客户/同事的 500 张照片 |
|---|---|---|
| 出错代价 | 大不了再改回来 | 改错了要赔时间、赔信任 |
| 文件分布 | 一个文件夹 | 手机导出、微信图片、相机原片，三个文件夹 |
| 名字 | 乱，但你能认 | 全乱，还有 3 个文件夹里都叫 `IMG_0001.jpg` |
| 你要的结果 | 能看就行 | 按日期分好文件夹，文件名统一，随时能撤销 |

**第 12 课做的是场景 A；今天做场景 B。**

差别不在「会不会写 for [循环](/py-tech-stack/02-for/)」——你早就会了。差别在这三句话：

> 1. **先看清楚再动手**（干跑 / dry run）。
> 2. **永远不要覆盖已有文件**（撞名要绕开）。
> 3. **每一步都留日志，反着走就能撤销**（后悔药）。

这三句话不是编程技巧，是**做事的习惯**。它们比任何一个[函数](/py-tech-stack/08-def/)都值钱。

再给今天要学的几个词一个生活翻译，后面看到就不慌：

| 代码里的词 | 生活翻译 |
|---|---|
| `os.walk` | 一个挨家挨户敲门的快递员，自己会把每层楼走完 |
| `getmtime` | 问文件：「你最后一次被改动是什么时候？」 |
| `strftime` | 把「第几秒」写成 `2023-12-01` 这样的日历格式 |
| `makedirs` | 一次性把 `A/B/C` 三层文件夹都建好 |
| `exist_ok=True` | 「已经有了就算了，别报错」 |
| `shutil.move` | 把东西搬到另一个房间（`os.rename` 只是原地换标签） |
| `--go` | 你亲手给的「真的动手」口令；不给就只看不干 |

---

## 二、v1.0 的五个短板（今天全部补掉）

先看清楚要补哪儿，不然学了新东西也不知道用在哪。

| 短板 | v1.0 的表现 | v2.0 怎么补 | 用到的新知识 |
|---|---|---|---|
| 1. 只扫一层 | `os.listdir("照片")` 看不见子文件夹 | `os.walk` 递归走到底 | `os.walk` |
| 2. 名字不带日期 | 全是 `旅行照片_001.jpg`，不知道哪天拍的 | 读修改时间，按日期建文件夹 | `getmtime` + `strftime` + `makedirs` |
| 3. 撞名直接跳过或被覆盖 | 目标已存在就跳过，结果少文件 | 自动加 `_1` / `_2` 后缀 | `while os.path.exists(...)` |
| 4. 开关写在代码里 | 每次都要打开 `.py` 改 `PREVIEW = True/False` | 命令行敲 `--go` 才真干 | `sys.argv` |
| 5. 出错就中断 | 第 200 个文件被占用，整个程序崩 | 单个失败记下来，继续跑完 | `try/except OSError` |

**注意第 4 条**：把开关从「改代码」变成「改命令」，是一个很大的思维升级。代码写一次，以后每次用不同参数，不用再动它。

---

## 三、八个新零件，一个一个拆开看

下面每一段都来自 `code/day13.py`，已在本机 Python 3.10 实跑，输出就是真输出。

### 零件 1：`os.walk`——快递员自己走完每层楼

`os.listdir` 只给你**一层楼**的文件名。`os.walk` 会把所有楼层走完，每敲开一扇门，交给你三样东西：

```python
for root, dirs, files in os.walk("相册"):
    print(root, dirs, len(files))
```

- `root`：现在站在哪个文件夹。
- `dirs`：这个文件夹里还有哪些子文件夹。
- `files`：这间屋里有哪些文件（**只有名字，没有路径**）。

本机实测前两圈：

```
第 1 圈：
  root  = '相册'
  dirs  = ['微信图片', '手机导出', '相机原片']
  files = 0 个，前 3 个是 []

第 2 圈：
  root  = '相册\\微信图片'
  dirs  = []
  files = 171 个，前 3 个是 ['  DSC0002.JPG',  ' DSC0012.JPG',  ' DSC0013.JPG']
```

**看第一圈**：`相册` 本身一个文件都没有，三个子文件夹里才有东西。如果用 `os.listdir`，你会以为「相册是空的」——这就是 v1.0 的天花板。

> **坑（本机实测）**：`os.walk("这个文件夹根本不存在")` 不报错，返回 `[]`。
> 所以「程序说没有照片」很可能不是没照片，是**路径写错了**。正式版里要先 `os.path.exists(SOURCE)` 自己检查一遍。

### 零件 2：用文件修改时间当「拍摄日期」

我们手上没有真的 EXIF 拍摄日期（那是相机写进<mark class="term-hl">照片</mark>里的数据，要另装库才能读）。用**文件修改时间**当近似值，对练习完全够用。

三步接力，一步都不能少：

```python
seconds = os.path.getmtime(path)            # ① 拿到时间戳（整数秒）
struct  = time.localtime(seconds)           # ② 翻译成本地年月日时分秒
day     = time.strftime("%Y-%m-%d", struct) # ③ 拼成 '2023-12-01'
```

反方向（造测试数据时要给文件改时间）：

```python
stamp = time.mktime(time.strptime("2023-12-01", "%Y-%m-%d"))
os.utime(path, (stamp, stamp))
```

**`strftime` 的字母表**（读作「斯_df time」，英文 **str**ing + **f**ormat + time = 「按格式把时间变成文字」）：

| 写法 | 意思 | 例子 |
|---|---|---|
| `%Y` | 四位年份 | 2023 |
| `%m` | 两位月份 | 12 |
| `%d` | 两位日期 | 01 |
| `%H` `%M` `%S` | 时 / 分 / 秒 | 08 / 00 / 00 |

### 零件 3：`os.makedirs` 与 `exist_ok=True`

`os.mkdir("A/B/C")` 要求 A、B 都得先存在；`os.makedirs("A/B/C")` 一次全建。

问题：**第二次跑就报错**，因为文件夹已经在了。

```
第一次 makedirs('_tmp13\\2023-12-01') 成功，存在吗？True
第二次直接 makedirs 报错：[WinError 183] 当文件已存在时，无法创建该文件。: '_tmp13\\2023-12-01'
加上 exist_ok=True 之后，再建一次也不报错 —— 这就是它的全部作用。
```

> **注意边界**：`exist_ok=True` 只管「这里已经是个**文件夹**」。如果那个位置上是个**文件**，照样报错：
> `[WinError 183] ...: '_tmp13\\2023-12-01\\占位.jpg'`

### 零件 4：`shutil.move` 和 `os.rename` 不是一回事

本机实测：

```
os.rename 同文件夹改名：原名.txt → 新名.txt
shutil.move 搬到子文件夹：新名.txt → _tmp13\2023-12-01\搬进来的.txt

分工记法：
  os.rename  只能「改名 / 同盘挪位置」，目标文件夹必须已经存在
  shutil.move 能跨文件夹、跨磁盘搬，但目标文件夹必须自己先建好
  本课选 move，因为要把照片从 相册/手机导出/ 搬到 整理后/2023-12-01/ —— 跨了两层
```

**我原本以为 `shutil.move` 会自动建目标文件夹，实跑发现不会**，真实报错：

```
FileNotFoundError: [Errno 2] No such file or directory: '_tmp13\\不存在的一层\\文件.txt'
```

所以正式版 `execute()` 里的顺序**不能反**：

```python
os.makedirs(os.path.dirname(dst), exist_ok=True)   # 先建窝
shutil.move(src, dst)                              # 再搬进去
```

> 这就是把代码真跑一遍的价值：网上的说法和本机实际不一致时，**以本机为准**。

### 零件 5：用字典给照片分组（`setdefault`）

要把 503 张照片按 8 天分堆，最顺手的容器是[字典](/py-tech-stack/05-dict/)：键是日期，值是「这一天的照片路径列表」。

```python
groups = {}
for path in paths:
    day = ...
    groups.setdefault(day, []).append(path)
```

`setdefault(键, 默认值)` 做两件事：键不存在就先塞一个默认值进去；然后把那个值返回给你。

等价于下面三行，但少写两行：

```python
if day not in groups:
    groups[day] = []
groups[day].append(path)
```

这是第 5 课「字典新增和修改写法一样」第二次发光。

### 零件 6：编号补零——不补零真的会乱

本机实测：

```
不补零，排序后：
  旅行_1.jpg  旅行_10.jpg  旅行_11.jpg  旅行_12.jpg  旅行_2.jpg  旅行_3.jpg
补零三位，排序后：
  旅行_001.jpg  旅行_002.jpg  旅行_003.jpg  旅行_004.jpg  旅行_005.jpg  旅行_006.jpg
```

**为什么？** 电脑排「文字」是一位一位比的。`旅行_10` 和 `旅行_2` 前 6 个字一样，比到第 7 位时 `'1' < '2'`，结果 `旅行_10` 跑到 `旅行_2` 前面。电脑不知道「10 比 2 大」。

两种写法效果一样：

```python
"%03d" % 7      # '旅行_007.jpg'
f"{7:03d}"      # '旅行_007.jpg'
```

`%d` = 整数，`0` = 补零，`3` = 占三位。7 → `007`，70 → `070`，700 → `700`（超过三位就不补了）。

### 零件 7：`sys.argv`——把开关从代码里搬到命令行

`sys.argv` 就是你敲命令时那些词的清单：

- 你敲 `python day13.py --go`
- `sys.argv` = `['day13.py', '--go']`
- 第 0 个永远是脚本名，你加的参数从第 1 个开始

所以判断开关只要一句：

```python
go = "--go" in sys.argv
```

**为什么用 `in` 而不是 `sys.argv[1] == "--go"`？** 因为不带参数跑时 `sys.argv` 只有一个元素，写 `sys.argv[1]` 会直接 `IndexError`。用 `in` 永远安全。

### 零件 8：`try/except OSError`——500 个里总有一个跟你作对

```
删一个不存在的文件 → FileNotFoundError: [WinError 2] 系统找不到指定的文件。: '_tmp13\\根本没有这个文件.txt'
```

`FileNotFoundError`、`PermissionError`、`OSError: [Errno 24] Too many open files` **全是 `OSError` 的子孙**。批量循环里抓 `OSError` 一个就够；不要抓 `Exception`，那会把真正写错的 bug 也悄悄吞掉。

正式版里的写法：

```python
try:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.move(src, dst)
    done.append(item)
except OSError as error:
    failed.append({"src": src, "reason": str(error)})   # 记下来，继续跑下一个
```

---

## 四、数学小灶：时间戳那点除法，摊开算

学员数学偏弱，这里一个算式都不跳。

**问题**：时间戳 `1701388800` 是哪一年哪一月哪一天？

**第 1 步：一天有多少秒？**

```
1 分钟 = 60 秒
1 小时 = 60 分钟 × 60 秒 = 3600 秒
1 天   = 24 小时 × 3600 秒 = 86400 秒
```

**第 2 步：一共过了多少天？**

```
1701388800 ÷ 86400 = 19692.00 天
```

**第 3 步：折合多少年？**

```
19692 ÷ 365 = 53.95 年
```

1970 年往后推 54 年 → 2023 年年底。和电脑算的对得上：

```
time.localtime(1701388800) → 2023-12-01 08:00:00
```

**第 4 步：为什么反方向算出来差 8 小时？**

```
time.mktime(time.strptime('2023-12-01','%Y-%m-%d')) = 1701360000
```

`1701388800 − 1701360000 = 28800 秒 = 8 小时`。

原因：`1701388800` 对应的是**当天早上 8 点**；`strptime("2023-12-01")` 默认补的是**凌晨 0 点**。我们只取日期（`%Y-%m-%d`），**8 小时的差会被丢掉，不影响分组结果**。

**第 5 步：百分比怎么算？**

```
占比 = 部分 ÷ 总数 × 100
74 ÷ 503 × 100 = 14.7%
```

代码里写成 `max(...) / len(plan) * 100`。**先除后乘 100**，顺序反了（`× 100 ÷ 总数`）结果一样，但先乘容易溢出，养成先除的习惯。

**第 6 步：字节换 MB 为什么要除两次 1024？**

```
1 KB = 1024 字节
1 MB = 1024 KB = 1024 × 1024 = 1048576 字节

总字节 ÷ 1024 ÷ 1024 = MB
```

本机 503 张、每张 8~60 KB，合计：

```
总大小        16.13 MB
平均每天      62.9 张      ← 503 ÷ 8 = 62.875，保留一位小数
耗时 0.52 秒，平均每张 1.0 毫秒   ← 0.52 × 1000 ÷ 503 ≈ 1.0
```

> 耗时每次运行都会变，别当成固定值。张数、天数、大小是固定的（造数据脚本用了固定种子）。

---

## 五、英语小词表（16 个，读音只是中文近似）

| 单词 | 中文直译 | 读音提示 | 在哪出现 |
|---|---|---|---|
| walk | 走 | 「沃克」 | `os.walk` |
| recursive | 递归（自己套自己） | 「瑞-卡-西夫」 | 递归遍历 |
| root | 根、起点 | 「如特」 | `os.walk` 第 1 个返回值 |
| dirs | 目录（复数） | 「德尔兹」 | `os.walk` 第 2 个返回值 |
| exist | 存在 | 「衣格-zie-特」 | `os.path.exists` |
| exist_ok | 已存在也行 | 「衣格zie特 欧克」 | `makedirs(..., exist_ok=True)` |
| makedirs | 建一堆文件夹 | 「梅克-德尔兹」 | `os.makedirs` |
| timestamp | 时间戳 | 「泰姆-斯坦普」 | `getmtime` |
| strftime | 按格式把时间变文字 | 「斯坠夫-泰姆」 | `time.strftime` |
| strptime | 把文字变成时间 | 「斯坠普-泰姆」 | `time.strptime` |
| utime | 更新时间 | 「优-泰姆」 | `os.utime` |
| suffix | 后缀 | 「撒-菲克斯」 | 撞名加 `_1` |
| collision | 撞车、冲突 | 「卡-里-申」 | 文件名撞车 |
| argv | 参数列表 | 「阿尔格夫」 | `sys.argv` |
| dry run | 干跑（只算不做） | 「拽 软」 | `--go` 的反面 |
| rollback | 回滚（往回退） | 「柔尔-百克」 | `day13_undo_pro.py` |

**组合词拆开记**：

- `getmtime` = **get** + **m**odification + **time** → 拿到修改时间
- `shutil` = **sh**ell + **util**ity → 命令行工具箱
- `dirname` = **dir**ectory + **name** → 文件夹名字（即路径去掉最后一段）
- `relpath` = **rel**ative + **path** → 相对路径

---

## 六、实战准备：先造一个「真实的烂摊子」

**永远不要拿唯一一份数据做第一次实验。** 所以先造 500 个假文件。

它模拟四种混乱：

1. **名字乱**：`IMG_0001.jpg` / `微信图片_20231201123456.jpg` / `  DSC0001.JPG`（前面两个空格）
2. **分三个文件夹**：手机导出 / 微信图片 / 相机原片 → 不递归就扫不到
3. **有重名**：不同文件夹里都有 `IMG_0001.jpg`
4. **混着杂物**：`说明.txt`、`视频.mp4`、`空文件.dat`

完整代码（`code/day13_make_album.py`）：

```python
# -*- coding: utf-8 -*-
"""day13_make_album.py —— 第 13 课：造一个"真实的烂摊子"

为什么要造数据？
    真拿你自己的照片练手，第一次就翻车会很心疼。
    所以先造一个 500 个文件的假相册，随便折腾，练熟了再上真数据。

它模拟了真实世界里的四种混乱：
    1. 名字乱      IMG_20231201_093012 (1).jpg、微信图片_20231201123456.jpg、  DSC0001.JPG
    2. 分好几个夹子  手机导出 / 微信图片 / 相机原片 —— 要递归才扫得到
    3. 重名         三个夹子里都有 IMG_0001.jpg —— 合并到一起就会撞车
    4. 混着杂物      说明.txt、视频.mp4、隐藏文件 —— 不该被当成照片

跑法：
    python day13_make_album.py
"""

import os
import random
import shutil
import time

random.seed(2026)                 # 固定种子：每次造出来的 500 个文件完全一样

ROOT = "相册"                     # 假相册的根目录
SUBS = ["手机导出", "微信图片", "相机原片"]   # 三个子文件夹

# 8 个拍摄日期，故意跨月（11 月 → 12 月），用来检验"按日期分组"
DAYS = ["2023-11-24", "2023-11-25", "2023-11-30",
        "2023-12-01", "2023-12-02", "2023-12-03",
        "2023-12-04", "2023-12-05"]

# 四种烂名字模板，真实手机导出来基本就这几种
TEMPLATES = [
    "IMG_{n:04d}.jpg",
    "IMG_20231201_0930{n:02d} ({k}).jpg",
    "微信图片_2023120112{n:04d}.jpg",
    "  DSC{n:04d}.JPG",           # 前面故意留两个空格
]


def clean():
    """先把上一次的现场清空，保证每次实验都从同一个起点开始。"""
    for folder in (ROOT, "整理后"):
        if os.path.exists(folder):
            shutil.rmtree(folder)   # 只删我们自己造的这两个文件夹
    os.makedirs(ROOT)


def day_to_timestamp(day):
    """把 '2023-12-01' 这种文字，换成时间戳（秒）。

    time.strptime 把文字解析成"时间结构"，
    time.mktime 再把它换成从 1970-01-01 08:00:00 起算的秒数。
    这两步是 os.utime 唯一认得的格式。
    """
    struct = time.strptime(day, "%Y-%m-%d")
    return time.mktime(struct)


def make_files():
    """三个子文件夹里平摊 500 张图片，每个夹子再塞 4 个杂物。"""
    total = 0
    per_folder = 500 // len(SUBS) + 1      # 501 // 3 = 167，最后一轮只补到 500 就停
    for sub in SUBS:
        folder = os.path.join(ROOT, sub)
        os.makedirs(folder, exist_ok=True)

        for i in range(1, per_folder + 1):
            if total >= 500:
                break
            tpl = random.choice(TEMPLATES)
            name = tpl.format(n=i, k=random.randint(1, 9))
            path = os.path.join(folder, name)
            if os.path.exists(path):     # 同一个夹子里重名就跳过
                continue

            # 写一堆随机字节当占位：8KB~60KB，大小不一才像真照片
            with open(path, "wb") as f:
                f.write(os.urandom(random.randint(8 * 1024, 60 * 1024)))
            # 给文件改一个假的"拍摄时间"
            stamp = day_to_timestamp(random.choice(DAYS)) + random.randint(0, 80000)
            os.utime(path, (stamp, stamp))
            total += 1

        # 每个夹子塞 4 个杂物：文字、视频、空文件
        for junk in ["说明.txt", "视频.mp4", "封面.PNG", "空文件.dat"]:
            p = os.path.join(folder, junk)
            if not os.path.exists(p):
                with open(p, "wb") as f:
                    f.write(b"x")
                stamp = day_to_timestamp("2023-12-05")
                os.utime(p, (stamp, stamp))
    return total


def report():
    """数一数到底造了多少，别只信自己的感觉。"""
    images = 0
    others = 0
    for root, dirs, files in os.walk(ROOT):
        for name in files:
            ext = os.path.splitext(name)[1].lower()
            if ext in (".jpg", ".jpeg", ".png"):
                images += 1
            else:
                others += 1
    print("相册造好了：%s/" % ROOT)
    print("  子文件夹 %d 个：%s" % (len(SUBS), "、".join(SUBS)))
    print("  图片 %d 张，杂物 %d 个，合计 %d 个文件"
          % (images, others, images + others))


if __name__ == "__main__":
    clean()
    n = make_files()
    report()
    print("\n下一步：python day13_rename_pro.py        先看预览（不动文件）")
    print("        python day13_rename_pro.py --go   确认后真执行")
```

本机真实输出：

```
相册造好了：相册/
  子文件夹 3 个：手机导出、微信图片、相机原片
  图片 503 张，杂物 9 个，合计 512 个文件

下一步：python day13_rename_pro.py        先看预览（不动文件）
        python day13_rename_pro.py --go   确认后真执行
```

**为什么是 503 不是 500？** 因为每个文件夹里还有一个 `封面.PNG`，`.PNG` 也在扩展名白名单里，被当成照片了。这是真实世界的常态：**按扩展名判断只能判断格式，判断不了内容**。9 个杂物 = 3 个 `说明.txt` + 3 个 `视频.mp4` + 3 个 `空文件.dat`。

`random.seed(2026)` 的作用：**固定随机种子**，每次重跑造出来的 500 个文件一模一样，方便你对照输出。第 12 课学过，这里第二次用上。

---

## 七、实战案例：正式版工具 `day13_rename_pro.py`

### 7.1 完整代码

一行一行都有中文注释，放在 `code/day13_rename_pro.py`：

```python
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
```

### 7.2 先看预览（默认模式，一个字节都不动）

```
==================================================================
批量整理照片 v2.0   ｜  模式：预览（一个字节都不动）
==================================================================
------------------------------------------------------------------
扫描结果：源文件夹里共 503 个图片文件
------------------------------------------------------------------
来源分布：微信图片 168 张 ｜ 手机导出 168 张 ｜ 相机原片 167 张

【2023-11-24】56 张，合计 1.9 MB
    相册\微信图片\  DSC0012.JPG
      → 整理后\2023-11-24\旅行_20231124_001.jpg
    相册\微信图片\  DSC0046.JPG
      → 整理后\2023-11-24\旅行_20231124_002.jpg
    相册\微信图片\  DSC0087.JPG
      → 整理后\2023-11-24\旅行_20231124_003.jpg
    …… 还有 53 张，格式同上

【2023-12-01】56 张，合计 1.8 MB
    相册\微信图片\  DSC0006.JPG
      → 整理后\2023-12-01\旅行_20231201_001.jpg
    相册\微信图片\  DSC0086.JPG
      → 整理后\2023-12-01\旅行_20231201_002.jpg
    相册\微信图片\  DSC0111.JPG
      → 整理后\2023-12-01\旅行_20231201_003.jpg
    …… 还有 53 张，格式同上

==================================================================
汇总
==================================================================
  图片总数      503 张
  涉及天数      8 天
  平均每天      62.9 张
  总大小        16.13 MB
  最大的一天    2023-11-30（74 张，占 14.7%）
  最小的一天    2023-12-04（50 张）

【预览模式】以上全是算出来的，磁盘上什么都没变。
确认无误后，加 --go 再跑一次：python day13_rename_pro.py --go
```

> 上面省略了 6 个日期块（原文每次都会完整打印 8 个）。**「来源分布」这一行是递归成功的证据**：三个文件夹的照片都被扫到了。

### 7.3 确认无误，加 `--go` 真执行

```
==================================================================
批量整理照片 v2.0   ｜  模式：执行（会真的移动文件）
==================================================================
【执行模式】开始搬运 ……
  进度 100/503 ……
  进度 200/503 ……
  进度 300/503 ……
  进度 400/503 ……
  进度 500/503 ……
  进度 503/503 ……
  耗时 0.52 秒，平均每张 1.0 毫秒

完成：成功 503 张，失败 0 张
  日志已写入 整理日志.json（成功 503 条，失败 0 条）

现在 整理后/ 下面是这样：
  2023-11-24/  56 个文件
  2023-11-25/  69 个文件
  2023-11-30/  74 个文件
  2023-12-01/  56 个文件
  2023-12-02/  63 个文件
  2023-12-03/  64 个文件
  2023-12-04/  50 个文件
  2023-12-05/  71 个文件

想撤销：python day13_undo_pro.py
```

执行后再看源文件夹，只剩 9 个杂物：

```
相册/微信图片/ 空文件.dat 视频.mp4 说明.txt
相册/手机导出/ 空文件.dat 视频.mp4 说明.txt
相册/相机原片/ 空文件.dat 视频.mp4 说明.txt
```

再跑一次预览会得到：

```
源文件夹里没有可处理的图片（可能已经整理过了）。
想重来一遍：python day13_make_album.py
```

**这不是 bug，是「幂等」的好性质**：同一份数据整理两次不会把文件搞乱。

---

## 八、撞名现场：为什么不会因为重名覆盖文件

`code/day13_conflict.py`（借用了第 12 课的 `import`）：

```python
# -*- coding: utf-8 -*-
"""day13_conflict.py —— 第 13 课：撞名现场（只动 3 个文件，随便试）

这个脚本专门回答一个问题：
    如果 整理后/2023-12-01/ 里已经有一个 旅行_20231201_001.jpg 了，
    新来的那张会不会把它覆盖掉？

答案是：不会。build_plan 里那个 while 循环会给新来的加 _1 后缀。

它还顺手演示了两件事：
    1. import 自己写的 .py 文件，直接用它里面的函数（第 12 课知识复用）
    2. 模块里的"全局变量"在 import 之后还能改，改了函数就按新值算

跑法（在 code/ 目录下）：
    python day13_conflict.py
"""

import os
import shutil
import time

import day13_rename_pro as pro     # 把正式版工具整个借过来用

DEMO_SRC = "冲突演示"              # 三张假照片放这里
DEMO_OUT = "冲突演示_输出"         # 输出改到这儿，不污染真正的 整理后/


def make_three_photos():
    """造 3 张同一天的照片，名字故意起得乱七八糟。"""
    if os.path.exists(DEMO_SRC):
        shutil.rmtree(DEMO_SRC)
    os.makedirs(DEMO_SRC)
    names = ["IMG_0001.jpg", "  DSC0002.JPG", "微信图片_20231201.jpg"]
    stamp = time.mktime(time.strptime("2023-12-01", "%Y-%m-%d"))
    for name in names:
        path = os.path.join(DEMO_SRC, name)
        with open(path, "wb") as f:
            f.write(b"x" * 100)
        os.utime(path, (stamp, stamp))      # 三张都设成 2023-12-01
    return names


def show(title, plan):
    print("\n" + title)
    for item in plan:
        print("  %-28s → %s" % (os.path.basename(item["src"]), item["dst"]))


def main():
    if os.path.exists(DEMO_OUT):
        shutil.rmtree(DEMO_OUT)

    # 改模块里的全局变量，函数立刻按新值算 ——
    # 因为函数里的 OUTPUT 不是在 import 那一刻抄下来的，而是每次调用时才去找。
    pro.OUTPUT = DEMO_OUT

    make_three_photos()

    # ---- 第 1 次算：输出目录是空的，编号 001 002 003 ----
    paths = pro.find_images(DEMO_SRC)
    plan1 = pro.build_plan(paths)
    show("第 1 次：输出目录还是空的", plan1)

    # ---- 假装"上次跑了一半"：手工在目标位置放一个同名文件 ----
    occupied = os.path.join(DEMO_OUT, "2023-12-01", "旅行_20231201_001.jpg")
    os.makedirs(os.path.dirname(occupied), exist_ok=True)
    with open(occupied, "wb") as f:
        f.write(b"OLD")                     # 里面写 OLD，待会儿看它有没有被覆盖

    # ---- 第 2 次算：001 已经被人占了 ----
    plan2 = pro.build_plan(paths)
    show("第 2 次：001 已被占用（注意第一行）", plan2)

    # ---- 验证旧文件还在，内容没变 ----
    with open(occupied, "rb") as f:
        content = f.read()
    print("\n被占用的那个文件，内容还是：%r" % content)
    print("结论：旧文件没有被覆盖（如果被覆盖，这里会变成 b'x'）")

    # ---- 真正执行一次，看磁盘上的结果 ----
    done, failed = pro.execute(plan2)
    print("\n执行完成：成功 %d，失败 %d" % (len(done), len(failed)))
    print("%s/2023-12-01/ 里现在有：" % DEMO_OUT)
    for name in sorted(os.listdir(os.path.join(DEMO_OUT, "2023-12-01"))):
        print("  ", name)


if __name__ == "__main__":
    main()
```

本机真实输出：

```
第 1 次：输出目录还是空的
    DSC0002.JPG                → 冲突演示_输出\2023-12-01\旅行_20231201_001.jpg
  IMG_0001.jpg                 → 冲突演示_输出\2023-12-01\旅行_20231201_002.jpg
  微信图片_20231201.jpg            → 冲突演示_输出\2023-12-01\旅行_20231201_003.jpg

第 2 次：001 已被占用（注意第一行）
    DSC0002.JPG                → 冲突演示_输出\2023-12-01\旅行_20231201_001_1.jpg
  IMG_0001.jpg                 → 冲突演示_输出\2023-12-01\旅行_20231201_002.jpg
  微信图片_20231201.jpg            → 冲突演示_输出\2023-12-01\旅行_20231201_003.jpg

被占用的那个文件，内容还是：b'OLD'
结论：旧文件没有被覆盖（如果被覆盖，这里会变成 b'x'）
  进度 3/3 ……
  耗时 0.00 秒，平均每张 0.3 毫秒

执行完成：成功 3，失败 0
冲突演示_输出/2023-12-01/ 里现在有：
   旅行_20231201_001.jpg
   旅行_20231201_001_1.jpg
   旅行_20231201_002.jpg
   旅行_20231201_003.jpg
```

**关键就是这段 while**：

```python
suffix = 1
while os.path.exists(dst) or dst in used:
    new_name = "%s_%d%s" % (base, suffix, ext)
    dst = os.path.join(OUTPUT, day, new_name)
    suffix += 1
used.add(dst)
```

- `os.path.exists(dst)`：磁盘上**已经**有这个文件。
- `dst in used`：本次计划里**刚刚**给别的文件预留了这个名字（内存里的占位）。
- 两个条件都要挡。只挡磁盘、不挡内存，同一批里还是可能撞车。

这个脚本还演示了第 12 课的一个知识点：**模块里的全局变量 import 之后仍然可以改**。`pro.OUTPUT = DEMO_OUT` 之后，`build_plan()` 和 `execute()` 读到的就是新值——因为它们每次调用时才去找 `OUTPUT`，不是在 import 那一刻抄下来的。

---

## 九、一键回滚：日志反着走一遍

`code/day13_undo_pro.py`：

```python
# -*- coding: utf-8 -*-
"""day13_undo_pro.py —— 第 13 课：一键回滚

原理只有一句话：
    日志里记的是 src → dst，回滚就是照着它反着走一遍 dst → src。

三个容易写错的点，代码里都标了：
    1. 必须倒序回滚（最后搬的先搬回去），否则中途重名会互相挡路
    2. 回滚前要先把原来的文件夹建回来（相册/手机导出 这种）
    3. 搬空了的日期文件夹要顺手删掉，不然满地空壳

跑法（在 code/ 目录下）：
    python day13_undo_pro.py
"""

import os
import json
import shutil

LOG_FILE = "整理日志.json"


def main():
    if not os.path.exists(LOG_FILE):
        print("找不到 %s，没东西可回滚。" % LOG_FILE)
        return

    with open(LOG_FILE, "r", encoding="utf-8") as f:
        record = json.load(f)          # 读回来是一个字典

    done = record.get("done", [])      # 成功的那些记录
    print("日志时间：%s" % record.get("time", "未知"))
    print("待回滚：%d 张" % len(done))

    if not done:
        print("日志里没有成功记录，不用回滚。")
        return

    restored = 0
    skipped = 0
    # reversed() 从最后一条往前读 —— 倒序是关键，先搬的必须最后还原
    for item in reversed(done):
        src, dst = item["src"], item["dst"]
        if not os.path.exists(dst):        # 目标不在了（被人手动删了）就跳过
            skipped += 1
            continue
        if os.path.exists(src):            # 原位已经有一个同名文件，绝不覆盖
            print("  跳过（原位已存在）：%s" % src)
            skipped += 1
            continue
        os.makedirs(os.path.dirname(src), exist_ok=True)   # 先把原文件夹建回来
        shutil.move(dst, src)              # 反着搬
        restored += 1

    # 收拾战场：把空的日期文件夹删掉
    removed_dirs = 0
    output_root = record.get("output", "整理后")
    if os.path.isdir(output_root):
        for day in sorted(os.listdir(output_root)):
            folder = os.path.join(output_root, day)
            if os.path.isdir(folder) and not os.listdir(folder):   # 空文件夹
                os.rmdir(folder)           # rmdir 只能删空文件夹，删不动有东西的
                removed_dirs += 1

    print("已还原 %d 张，跳过 %d 张，清掉空文件夹 %d 个" % (restored, skipped, removed_dirs))
    print("现在可以重新跑：python day13_rename_pro.py")


if __name__ == "__main__":
    main()
```

本机真实输出：

```
日志时间：2026-12-09 05:04:57
待回滚：503 张
已还原 503 张，跳过 0 张，清掉空文件夹 8 个
现在可以重新跑：python day13_rename_pro.py
```

回滚后核对，三个子文件夹又回到 171 / 171 / 170 个文件，和整理前一模一样。

**三个必须注意的点**：

1. **倒序**：`for item in reversed(done)`。最后搬的先搬回去，否则中途撞名会互相挡路。
2. **先建文件夹再搬**：`os.makedirs(os.path.dirname(src), exist_ok=True)`。原文件夹可能在整理时被删空了。
3. **不清空壳**：`os.rmdir(folder)` 只删**空**文件夹，里面还有文件就删不动——这是自带的安全锁。

> 日志里的 `time` 是**本机当前时间**（2026-12-09 05:04:57），你重跑时会变；张数和文件夹数不变。

---

## 十、代码拆解：从 v1.0 到 v2.0 的 12 处改动

| # | v1.0（第 12 课） | v2.0（本课） | 为什么改 |
|---|---|---|---|
| 1 | `os.listdir(FOLDER)` | `os.walk(SOURCE)` | 递归子文件夹 |
| 2 | `os.path.isfile` 判断 | 扩展名白名单 | 杂物不该当照片 |
| 3 | 序号从 0 开始 | `enumerate(..., start=1)` | 人看的编号从 1 开始 |
| 4 | 名字只带序号 | `旅行_20231201_001.jpg` | 日期直接写在名字里 |
| 5 | 不处理扩展名大小写 | `.lower()` | `.JPG` 也要认 |
| 6 | `os.rename` | `shutil.move` | 跨文件夹搬运 |
| 7 | 无目标文件夹概念 | `makedirs(..., exist_ok=True)` | 按日期分文件夹 |
| 8 | 撞名就 `continue` | `while` 加 `_1` 后缀 | 少一张照片也不行 |
| 9 | `PREVIEW = True` 常量 | `sys.argv` 的 `--go` | 不用改代码 |
| 10 | 无进度 | 每 100 张打印一次 | 500 张时知道程序没死 |
| 11 | 无计时 | `time.time()` 前后相减 | 心里有数 |
| 12 | 只记 old/new 名字 | 记完整路径 + 时间 + 失败原因 | 回滚可靠、排查有据 |

**没有变的三件事**（这才是真正的工程底线）：

- 先算后做（`build_plan` 与 `execute` 分开）。
- 动手前再查一次 `os.path.exists(dst)`。
- 写日志，留后悔药。

---

## 十一、今日作业（15~25 分钟）

**必做 1：自己造一遍再整理一遍（10 分钟）**

在 `code/` 目录下按顺序敲三行：

```
python day13_make_album.py
python day13_rename_pro.py
python day13_rename_pro.py --go
```

把「汇总」那 7 行抄下来，再敲 `python day13_undo_pro.py`。**预期**：还原 503 张，清掉 8 个空文件夹。

**必做 2：改前缀（3 分钟）**

把 `NAME_HEAD = "旅行"` 改成你自己的名字，比如 `"小明的旅行"`。重跑预览，确认新名字变成 `小明的旅行_20231201_001.jpg`。**只改一处，整条流水线跟着变**——这就是把配置集中在顶部的收益。

**必做 3：制造一个撞名（5 分钟）**

```
python day13_conflict.py
```

找到输出里那行 `旅行_20231201_001_1.jpg`，再想一想：如果 `while` 循环里少写 `or dst in used`，会发生什么？

**加分挑战：加一个「只整理最近 3 天」的开关**

提示：在 `build_plan` 里加一句判断，把早于某个日期的 `day` 跳过：

```python
if day < "2023-12-03":
    continue            # 字符串格式 'YYYY-MM-DD' 可以直接比大小
```

**为什么字符串能比大小？** 因为年在前、月在中间、日在后面，而且是补零的——按字符一位位比，结果就跟按日期比一样。

**选做（真数据）**：拿一个**复制出来**的文件夹试。保持默认预览模式，看清楚再决定要不要 `--go`。**永远不要拿唯一一份数据做第一次实验。**

---

## 十二、自测（6 题，含 2 道报错排查）

### 第 1 题（递归）

`os.walk("相册")` 第一次循环给出的 `files` 是空列表，`dirs` 里有 3 个名字。这说明什么？

A. 相册是空的，程序出错
B. 文件都在子文件夹里，后面几圈会走到
C. `os.walk` 只能扫一层

**答案：B。**

`os.walk` 第一圈站在根目录，根目录里只有文件夹没有文件，所以 `files = []`。它会继续往下走，第二圈进 `微信图片`，那里有 171 个文件。**本机实测输出就在零件 1 里。**

> 顺手记：`os.walk` 对不存在的文件夹**不报错**，返回空列表。所以「扫到 0 个」先检查路径拼写。

---

### 第 2 题（数学）

`1701388800 ÷ 86400 = ?` 这个结果代表什么？再算 `74 ÷ 503 × 100`，保留一位小数。

**答案**：

- `1701388800 ÷ 86400 = 19692`（天）。意思是「从 1970-01-01 起过了 19692 天」，进一步 `÷ 365 ≈ 53.95` 年 → 2023 年底。
- `74 ÷ 503 × 100 = 14.712... ≈ 14.7%`。

**摊开算**：`86400 = 24 × 60 × 60`；`74 ÷ 503 ≈ 0.1471`，乘 100 得 `14.71`，保留一位小数 = `14.7`。**先除后乘**。

---

### 第 3 题（补零）

为什么 `sorted(["旅行_1.jpg", "旅行_10.jpg", "旅行_2.jpg"])` 的结果里 `旅行_10` 排在 `旅行_2` 前面？怎么修？

**答案**：字符串按字符一位位比。`旅行_10` 和 `旅行_2` 前 6 个字完全相同，比到第 7 位时 `'1' < '2'`，所以 `旅行_10` 排在 `旅行_2` 前面。电脑不知道「10 比 2 大」这回事（见零件 6 真实输出）。

**修法**：编号补零到固定宽度：

```python
"%03d" % 10      # '010'
```

这样 `010` 和 `002` 宽度相同，一位位比出来的顺序就和数字大小一致。

**一句话记**：**凡是会被排序的编号，一定要补零到同样宽度。**

---

### 第 4 题（报错排查 · 重点）

小王把正式版里的两行写反了：

```python
shutil.move(src, dst)                              # 先搬
os.makedirs(os.path.dirname(dst), exist_ok=True)   # 后建文件夹
```

在干净的 `整理后/` 上跑，第一个文件就会报错。**写出真实报错，并说明为什么后面的 502 个也没处理。**

**答案**：本机实测报错：

```
FileNotFoundError: [Errno 2] No such file or directory: '整理后\\2023-12-01\\旅行_20231201_001.jpg'
```

**为什么 502 个也没处理**：因为这段没包在 `try/except` 里，异常直接把整个 `for` 循环打断，程序终止。**正确顺序**：先 `makedirs` 再 `move`；并且每个文件的操作都要包 `try/except OSError`，单个失败只记进 `failed`，不影响后面的文件。

**加强版改法**：

```python
for item in plan:
    try:
        os.makedirs(os.path.dirname(item["dst"]), exist_ok=True)
        shutil.move(item["src"], item["dst"])
    except OSError as error:
        failed.append({"src": item["src"], "reason": str(error)})
```

---

### 第 5 题（报错排查 · 开关）

小李想跳过 `--go` 直接执行，于是写成：

```python
if sys.argv[1] == "--go":
    execute(plan)
```

他直接敲 `python day13_rename_pro.py`，报错了。**写出报错和改法。**

**答案**：

```
IndexError: list index out of range
```

不带参数时 `sys.argv` 只有 `['day13_rename_pro.py']` 一个元素，`sys.argv[1]` 不存在。

**改法 1（推荐）**：`if "--go" in sys.argv:`
**改法 2**：`if len(sys.argv) > 1 and sys.argv[1] == "--go":`

**为什么推荐 1**：不依赖参数位置。以后你敲 `python day13_rename_pro.py --verbose --go` 也能识别。

---

### 第 6 题（概念辨析）

下面说法哪个**错**？

A. `os.walk` 会递归走进子文件夹
B. `exist_ok=True` 能保证任何情况下 `makedirs` 都不报错
C. 回滚要倒序，因为最后搬的最后还原才不会互相挡路
D. 干跑（dry run）阶段不改动磁盘上的任何文件

**答案：B 错。**

`exist_ok=True` 只在「那个位置已经是个**文件夹**」时静默通过。如果那个位置是个**文件**，照样报 `[WinError 183]`（本机实测见零件 3）。

其余三个为什么对：

- A 对：`os.walk` 自己一层层走，不用手写嵌套循环。
- C 对：倒序还原能避开「原位已被占」的连锁冲突。
- D 对：`build_plan()` 和 `show_plan()` 只读不算写，预览阶段一个字节都不改。

---

## 十三、报错急救表（本课新增 6 条）

| 报错 | 真实含义 | 怎么修 |
|---|---|---|
| `FileNotFoundError: [Errno 2] No such file or directory: '整理后\\...jpg'` | `shutil.move` 之前没建目标文件夹 | 先 `os.makedirs(os.path.dirname(dst), exist_ok=True)` |
| `[WinError 183] 当文件已存在时，无法创建该文件` | `exist_ok=True` 只管文件夹；这里是同名文件 | 检查那个路径是不是文件 |
| `[WinError 2] ...: '照片' -> '照片2'` | `os.rename` 的源不存在 | 先 `os.path.exists(src)`，或包 `try/except` |
| `IndexError: list index out of range`（`sys.argv[1]`） | 没带参数运行 | 改成 `"--go" in sys.argv` |
| `os.walk` 返回空、不报错 | 路径写错或文件夹真的没有 | 先 `os.path.exists(SOURCE)` 自行检查 |
| 回滚后原位文件被覆盖 | 回滚没先检查 `os.path.exists(src)` | 回滚前也必须检查，冲突就跳过并报告 |

---

## 十四、本课小结

**今天真正拿到手的能力**：

1. 会用 `os.walk` 递归扫描任意深度的文件夹。
2. 会把时间戳翻译成日期，并理解中间那几步除法。
3. 会按日期自动分组建文件夹（`getmtime` + `strftime` + `makedirs`）。
4. 会加干跑开关、防撞名、报进度、抓错误、写日志、一键回滚。
5. 已经有一个**能交给别人用**的批量整理工具，500 张本机 0.52 秒跑完。

**三条比语法更值钱的规矩**（再抄一遍也不亏）：

- 先算后做：预览 → 确认 → 执行。
- 不覆盖：目标已存在就绕开。
- 留日志：任何批量操作都要能反着走。

**已经走过的路**：

```
输出与变量 ✅ → 列表与 for ✅ → 条件判断 ✅ → while ✅ → 字典 ✅
→ 通讯录 v1.0 ✅ → 函数 def ✅ → 文件读写 ✅ → JSON ✅ → 字符串清洗 ✅
→ 模块与 import ✅ → 批量重命名正式版 ✅
```

**下一站：Python 实战② 批量处理 Excel。** 第一次引入第三方库（`openpyxl`），第一次用 `pip install`，第一次讲镜像源。你会把今天这个「先算后做、留日志」的思路，原封不动搬到表格处理上。

---

> **验证声明**：本课所有代码均在本机 Python 3.10 实跑。`day13_make_album.py`、`day13.py`、`day13_rename_pro.py`（预览 + `--go`）、`day13_conflict.py`、`day13_undo_pro.py` 五个脚本全部通过；文中输出逐字取自真实运行结果。唯一会变的是「耗时」和日志里的「当前时间」。