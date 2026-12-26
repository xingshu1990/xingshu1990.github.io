# -*- coding: utf-8 -*-
"""给全站仅有的 3 篇零内链课程文章补内链（按既有站内样式，只加链接不改正文）。"""
import io
import os

POSTS = r"D:\hugo\blog\content\posts"

EDITS = {
    "psychology__50.md": [
        ("紧接第 49 课支付疼痛", "紧接[第 49 课支付疼痛](/psychology/49/)"),
        ("第 39 课我们学过「贝叶斯直觉」", "[第 39 课](/psychology/39/)我们学过「贝叶斯直觉」"),
        ("峰终定律早在第 6 课讲完", "峰终定律早在[第 6 课](/psychology/06/)讲完"),
        ("| **第 15 课 社会认同（最易混）** |", "| **[第 15 课 社会认同](/psychology/15/)（最易混）** |"),
        ("| **第 39 课 贝叶斯直觉** |", "| **[第 39 课 贝叶斯直觉](/psychology/39/)** |"),
        ("| **第 11 课 确认偏误** |", "| **[第 11 课 确认偏误](/psychology/11/)** |"),
        ("| **第 7 课 可得性启发** |", "| **[第 7 课 可得性启发](/psychology/07/)** |"),
        ("| **第 46 课 伪相关** |", "| **[第 46 课 伪相关](/psychology/46/)** |"),
        ("| **第 1 课 锚定效应 / 第 32 课 议价** |", "| **[第 1 课 锚定效应](/psychology/01/) / [第 32 课 议价](/psychology/32/)** |"),
        ("| **第 33 课 风险感知** |", "| **[第 33 课 风险感知](/psychology/33/)** |"),
        ("| **第 26 课 默认选项效应** |", "| **[第 26 课 默认选项效应](/psychology/26/)** |"),
    ],
    "psychology__51.md": [
        ("紧接第 50 课信息级联", "紧接[第 50 课信息级联](/psychology/50/)"),
        ("第 35 课结果偏差", "[第 35 课结果偏差](/psychology/35/)"),
        ("第 26 课默认选项效应", "[第 26 课默认选项效应](/psychology/26/)"),
        ("| **第 35 课 结果偏差** |", "| **[第 35 课 结果偏差](/psychology/35/)** |"),
        ("| **第 26 课 默认选项效应** |", "| **[第 26 课 默认选项效应](/psychology/26/)** |"),
        ("| **第 2 课 损失厌恶** |", "| **[第 2 课 损失厌恶](/psychology/02/)** |"),
        ("| **第 3 课 沉没成本谬误** |", "| **[第 3 课 沉没成本谬误](/psychology/03/)** |"),
        ("| **第 42 课 控制错觉** |", "| **[第 42 课 控制错觉](/psychology/42/)** |"),
        ("| **第 36 课 模糊厌恶** |", "| **[第 36 课 模糊厌恶](/psychology/36/)** |"),
        ("| **第 25 课 后见之明偏差** |", "| **[第 25 课 后见之明偏差](/psychology/25/)** |"),
        ("| **第 40 课 反事实思维** |", "| **[第 40 课 反事实思维](/psychology/40/)** |"),
    ],
    "python-algorithm__48.md": [
        ("把第 45 课的生成器与 `tracemalloc`", "把[第 45 课](/python-algorithm/45/)的生成器与 `tracemalloc`"),
        ("第 21 课哈希集合去重", "[第 21 课](/python-algorithm/21/)哈希集合去重"),
        ("第 9 课文件操作", "[第 9 课](/python-algorithm/09/)文件操作"),
    ],
}


def main():
    total = 0
    for name, pairs in EDITS.items():
        fp = os.path.join(POSTS, name)
        s = io.open(fp, encoding="utf-8").read()
        n = 0
        for old, new in pairs:
            c = s.count(old)
            if c != 1:
                print("SKIP_DUP", name, old[:30], "count", c)
                continue
            s = s.replace(old, new, 1)
            n += 1
        io.open(fp, "w", encoding="utf-8", newline="\n").write(s)
        print("EDITED", name, n)
        total += n
    print("TOTAL", total)


if __name__ == "__main__":
    main()
