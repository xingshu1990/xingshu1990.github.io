# -*- coding: utf-8 -*-
"""
assistant34/resources.py —— 包内数据文件的统一入口（第 36 课新增）

为什么需要它：
    老模块读数据用的是 os.path.join(HERE, "停用词.txt")——数据跟 .py 放在同一层。
    搬进包后数据放在 assistant34/assets/，跟 legacy/*.py 不在同一层了；
    而且装进 site-packages 之后 __file__ 指向的位置也变了。
    这里用标准库 importlib.resources 定位「自己这个包里的文件」：
    不管包被装到哪个盘、哪个虚拟环境，files("assistant34") 永远指向包根目录。

为什么不把目录叫 data/：
    assistant34/data.py 已经存在（19 条消息 + 6 堆主题名）。
    包内同时有 data.py 和 data/ 子包时，`import assistant34.data` 会优先拿到子包（目录），
    把原来的 data.py 顶掉 → router / assistant 里 `from . import data as D` 全拿错对象。
    所以数据目录叫 assets/（资产），避开同名冲突。day36_errors.py 坑 3 有复现。

用法：
    from assistant34.resources import asset_path
    asset_path("停用词.txt")   → .../assistant34/assets/停用词.txt
    asset_path("留言")         → .../assistant34/assets/留言
"""
from importlib.resources import files

_PKG = files("assistant34")          # 指向 assistant34 包根目录（装到哪都跟着走）


def asset_path(*parts):
    """返回包内 assets/ 下某个文件或目录的真实路径字符串（跨平台）。"""
    p = _PKG.joinpath("assets")
    for part in parts:
        p = p.joinpath(part)
    return str(p)
