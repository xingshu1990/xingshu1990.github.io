# -*- coding: utf-8 -*-
"""
day35_errors.py —— 第 35 课：交付与框架对照里最容易踩的 11 个坑（全部本机复现）

坑 1  在错误目录执行 pip install -e .            → does not appear to be a Python project
坑 2  把发行名当导入名 import shop_assistant      → ModuleNotFoundError
坑 3  包里没有 __main__.py 就 python -m 包        → No module named pkg.__main__
坑 4  版本号两处不一致                             → import 不报错（静默），要靠测试守
坑 5  Flask request.get_json() 不带 silent         → 415 Unsupported Media Type
坑 6  Flask jsonify 默认 ensure_ascii=True         → 中文变 \\u756a\\u8304
坑 7  Flask 路由多一个结尾斜杠 /api/chat/          → 404（不是 308，也不是 200）
坑 8  裸 FastAPI 用 Pydantic 校验                  → 422 + {"detail": [...]}，契约对不上
坑 9  主环境没装 Flask / FastAPI                   → ModuleNotFoundError: No module named 'flask'
坑 10 entry point 函数名写错（mian）               → AttributeError: ... has no attribute 'mian'
坑 11 非 editable 安装后脱离 code/ 目录 import     → ModuleNotFoundError: No module named 'day30_data'

运行（在 code/ 目录下，用主 python 即可）：python day35_errors.py
框架相关（坑 5-8）会自动调用隔离 venv（code/.venv35）里的 python 来复现。
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.join(HERE, ".venv35", "Scripts", "python.exe")


def run(cmd, cwd=HERE, timeout=90):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    out = (r.stdout or "") + (r.stderr or "")
    return r.returncode, out.strip()


def last_error(text, n=3):
    lines = [ln for ln in text.splitlines() if ln.strip()]
    return "\n".join("    " + ln for ln in lines[-n:])


def venv_py(code):
    """用隔离 venv 的 python 跑一小段代码（没有 venv 就返回 None）"""
    if not os.path.exists(VENV_PY):
        return None
    rc, out = run([VENV_PY, "-W", "ignore", "-c", code], cwd=HERE)
    return rc, out


print("=" * 74)
print("第 35 课 · 交付与轻量 Web 框架对照：11 个真实坑")
print("=" * 74)

# ---------- 坑 1 ----------
print("\n【坑 1】在错误目录（没有 pyproject.toml 的空目录）执行 pip install -e .")
td = tempfile.mkdtemp(prefix="err35_")
rc, out = run([sys.executable, "-m", "pip", "install", "-e", "."], cwd=td, timeout=120)
print("  退出码：%d" % rc)
print(last_error(out, 2))

# ---------- 坑 2 ----------
print("\n【坑 2】把发行名 shop-assistant 当成导入名")
rc, out = run([sys.executable, "-c", "import shop_assistant"])
print("  退出码：%d" % rc)
print(last_error(out, 1))
print("  正确写法：import assistant34（发行名用连字符，导入名用下划线且可以完全不同）")

# ---------- 坑 3 ----------
print("\n【坑 3】包里没有 __main__.py，却用 python -m 包名")
td3 = tempfile.mkdtemp(prefix="err35pkg_")
os.makedirs(os.path.join(td3, "tmp_pkg35_no_main"))
open(os.path.join(td3, "tmp_pkg35_no_main", "__init__.py"), "w", encoding="utf-8").write("# 只有 __init__.py，没有 __main__.py\n")
rc, out = run([sys.executable, "-m", "tmp_pkg35_no_main"], cwd=td3)
print("  退出码：%d" % rc)
print(last_error(out, 1))

# ---------- 坑 4 ----------
print("\n【坑 4】版本号两处不一致：pyproject 写 9.9.9，包里 __version__ 是 2.1.0")
import assistant34
import tomllib
td4 = tempfile.mkdtemp(prefix="err35ver_")
fake = open(os.path.join(HERE, "pyproject.toml"), encoding="utf-8").read().replace('version = "2.1.0"', 'version = "9.9.9"', 1)
fp = os.path.join(td4, "pyproject.toml")
open(fp, "w", encoding="utf-8").write(fake)
pv = tomllib.load(open(fp, "rb"))["project"]["version"]
print("  pyproject.version = %s ｜ assistant34.__version__ = %s ｜ 一致 = %s" % (pv, assistant34.__version__, pv == assistant34.__version__))
print("  但 import assistant34 退出码 = 0（不报错、不警告）→ 这种不一致只能靠 test_delivery.py 的 test_01 抓")

# ---------- 坑 5-8：隔离 venv ----------
if os.path.exists(VENV_PY):
    print("\n【坑 5】Flask：request.get_json() 不带 silent，客户端没发 JSON 头")
    rc, out = venv_py(
        "from flask import Flask, request\n"
        "app = Flask(__name__)\n"
        "@app.post('/strict')\n"
        "def s():\n"
        "    obj = request.get_json()\n"
        "    return {'got': obj}\n"
        "r = app.test_client().post('/strict', data='hello', content_type='text/plain')\n"
        "import re\n"
        "title = re.search(r'<title>(.*?)</title>', r.get_data(as_text=True))\n"
        "print(r.status_code, r.headers.get('Content-Type'), '|', title.group(1) if title else '')\n")
    print(last_error(out, 2))

    print("\n【坑 6】Flask：jsonify 默认 ensure_ascii=True，中文被转义成 \\uXXXX")
    rc, out = venv_py(
        "from flask import Flask, jsonify\n"
        "app = Flask(__name__)\n"
        "@app.get('/a')\n"
        "def a():\n"
        "    return jsonify({'reply': '番茄 六元 一斤'})\n"
        "c = app.test_client()\n"
        "before = c.get('/a').get_data(as_text=True).strip()\n"
        "app.json.ensure_ascii = False\n"
        "after = c.get('/a').get_data(as_text=True).strip()\n"
        "print('默认 ensure_ascii=%s :' % True, before)\n"
        "print('改成 ensure_ascii=False:', after)\n")
    print(last_error(out, 2))

    print("\n【坑 7】Flask：路由是 /api/chat，客户端多打了一个结尾斜杠 /api/chat/")
    rc, out = venv_py(
        "import day35_flask_app as FL\n"
        "from assistant34.config import Config\n"
        "from assistant34.service import ChatService\n"
        "import tempfile, os\n"
        "td = tempfile.mkdtemp()\n"
        "cfg = Config(port=0, log_path=os.path.join(td,'a.log'), access_log=os.path.join(td,'b.log'))\n"
        "app = FL.create_app(cfg, ChatService(config=cfg))\n"
        "c = app.test_client()\n"
        "r1 = c.post('/api/chat', json={'text': '番茄还有货吗？'})\n"
        "r2 = c.post('/api/chat/', json={'text': '番茄还有货吗？'})\n"
        "print('POST /api/chat  ->', r1.status_code, r1.get_json()['code'])\n"
        "print('POST /api/chat/ ->', r2.status_code, (r2.get_json() or {}).get('code'), '|', (r2.get_json() or {}).get('error'))\n")
    print(last_error(out, 2))

    print("\n【坑 8】裸 FastAPI（不注册 exception_handler）：text=123 / 缺 text → 422 + detail")
    rc, out = venv_py(
        "import day35_fastapi_app as FA\n"
        "from assistant34.config import Config\n"
        "from assistant34.service import ChatService\n"
        "from fastapi.testclient import TestClient\n"
        "import tempfile, os, json\n"
        "td = tempfile.mkdtemp()\n"
        "cfg = Config(port=0, log_path=os.path.join(td,'a.log'), access_log=os.path.join(td,'b.log'))\n"
        "c = TestClient(FA.create_raw_app(cfg, ChatService(config=cfg)))\n"
        "r1 = c.post('/api/chat', json={'text': 123})\n"
        "r2 = c.post('/api/chat', json={'txt': 'x'})\n"
        "print('text=123 ->', r1.status_code, json.dumps(r1.json(), ensure_ascii=False)[:150])\n"
        "print('缺 text  ->', r2.status_code, json.dumps(r2.json(), ensure_ascii=False)[:120])\n")
    print(last_error(out, 2))
else:
    print("\n（未找到 .venv35，跳过坑 5-8 的框架复现）")

# ---------- 坑 9 ----------
print("\n【坑 9】主环境（没装 Flask）直接 import flask")
rc, out = run([sys.executable, "-c", "import flask"])
print("  退出码：%d" % rc)
print(last_error(out, 1))
print("  Flask/FastAPI 只装在对照实验的隔离 venv（code/.venv35）里，主程序与 69 个测试不需要它们")

# ---------- 坑 10 ----------
print("\n【坑 10】pyproject 的 entry point 函数名写错：assistant34.__main__:mian")
from importlib.metadata import EntryPoint
ep = EntryPoint(name="shop-assistant", value="assistant34.__main__:mian", group="console_scripts")
try:
    ep.load()
except AttributeError as e:
    print("  AttributeError: %s" % e)

# ---------- 坑 11 ----------
print("\n【坑 11】非 editable 安装（pip install .）后脱离 code/ 目录 import")
rec = os.path.join(os.path.dirname(HERE), "lessons", "_out35_non_editable.txt")
if os.path.exists(rec):
    txt = open(rec, encoding="utf-8").read()
    tail = [ln for ln in txt.splitlines() if ln.strip()][-1]
    print("  本机实测记录（lessons/_out35_non_editable.txt 末行）：")
    print("    " + tail)
    print("  原因：site-packages 里那份副本没有包外的 day30_data 等 10 个老模块；")
    print("        可编辑安装靠 code/assistant34/__init__.py 的桥接把 code/ 补进 sys.path 才能找到它们。")
else:
    print("  （未找到实测记录文件）")

print("\n" + "=" * 74)
print("11 个坑全部复现完毕")
print("=" * 74)
