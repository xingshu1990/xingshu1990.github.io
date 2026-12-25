# -*- coding: utf-8 -*-
"""
day41_errors.py —— 第 41 课·第 7 站：演示现场最容易翻车的 13 个坑（全部真实复现）

为什么单独写一个报错脚本：
    复盘课最容易变成「念 PPT」。这 13 个坑都是跑作品线时真会撞上的，
    每个坑都现场跑一遍，把真实的异常类型和原文抓下来，再给一句改法。

坑单：
    01 不在 code 目录下运行 → ModuleNotFoundError: No module named 'day40_api'
    02 python -m unittest assistant34.tests → Ran 0 tests（一条没跑，最像「全绿」的假象）
    03 python -m unittest tests.test_config → No module named 'tests'
    04 同一个端口起第二个服务 → OSError [WinError 10048]
    05 服务没启动就发请求 → URLError [WinError 10061]
    06 用 gbk 打开 utf-8 文件 → UnicodeDecodeError
    07 父进程用 gbk 解码子进程的 utf-8 输出 → UnicodeDecodeError
    08 json.dumps 里塞 datetime → TypeError: Object of type datetime is not JSON serializable
    09 版本号用字符串比大小 → "2.10.0" < "2.2.0" 竟然是 True（静默错）
    10 演示库不重置就重跑 → 同 id 不增行，换新 id 每次 +1 行（静默漂移）
    11 用文本模式读文件算 sha256 → \r\n 被改成 \n，指纹变了（静默错）
    12 相对路径 + chdir → 文件写到别的目录，原目录「找不到」（静默错）
    13 不看子进程 returncode → 失败被当成成功（静默错）

运行：python day41_errors.py  →  写出 报错41.json
"""
import datetime
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

import day40_api as API
import day40_build
from day40_service import 助手服务

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "报错41.json")
TMP = tempfile.mkdtemp(prefix="day41_err_")        # 所有临时文件放这里，结束统一删
结果 = []


def 记(no, title, kind, got, fix):
    结果.append({"no": no, "title": title, "kind": kind, "got": got, "fix": fix})


def main():
    try:
        # 01 不在 code 目录下运行
        r = subprocess.run([sys.executable, "-c", "import day40_api"], cwd=TMP,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        末行 = [l for l in (r.stderr or "").splitlines() if l.strip()][-1]
        记(1, "不在 code 目录下运行脚本", "ModuleNotFoundError",
           "退出码 %d ｜ %s" % (r.returncode, 末行.strip()),
           "先 cd 到 code/ 再跑；脚本里用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径")

        # 02 把包名当测试套件
        r = subprocess.run([sys.executable, "-m", "unittest", "assistant34.tests"], cwd=HERE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        尾 = " ｜ ".join([l.strip() for l in (r.stderr or r.stdout or "").splitlines() if l.strip()][-3:])
        记(2, "python -m unittest assistant34.tests", "Ran 0 tests（假绿）",
           "退出码 %d ｜ %s" % (r.returncode, 尾),
           "用 discover 并指定起点与顶层：-s assistant34/tests -t .；并且断言 Ran 的条数 == 75")

        # 03 测试模块路径写错
        r = subprocess.run([sys.executable, "-m", "unittest", "tests.test_config"], cwd=HERE,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        行们 = [l.strip() for l in (r.stderr or "").splitlines() if l.strip()]
        关键 = next((l for l in 行们 if "ModuleNotFoundError" in l), 行们[-1])
        记(3, "python -m unittest tests.test_config", "ModuleNotFoundError",
           "退出码 %d ｜ %s" % (r.returncode, 关键),
           "测试在包里面：模块名是 assistant34.tests.test_config；最稳还是 discover")

        # 04 同一个端口起第二个服务
        h1 = API.make_server("127.0.0.1", 0)
        port = h1.server_address[1]
        try:
            h2 = API.make_server("127.0.0.1", port)
            h2.server_close()
            msg, kind = "居然绑上了？", "无异常"
        except OSError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        finally:
            h1.server_close()
        记(4, "同一个端口起第二个服务", kind, msg,
           "port=0 让系统挑空闲端口（测试用）；手工起服务换 --port 8766；或先关掉旧服务")

        # 05 服务没启动就发请求
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        空端口 = s.getsockname()[1]
        s.close()                                        # 拿到一个刚空出来的端口，此时没人监听
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/stats" % 空端口, timeout=3)
            msg, kind = "居然通了？", "无异常"
        except urllib.error.URLError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(5, "服务没启动就发请求", kind, msg,
           "先看到服务端打印「已启动」再发请求；测试里用 make_server(port=0) 起在后台线程再取 server_address[1]")

        # 06 用 gbk 打开 utf-8 文件
        p = os.path.join(TMP, "utf8样本.txt")
        open(p, "w", encoding="utf-8").write("下一站 → 作品线")
        try:
            open(p, encoding="gbk").read()
            msg, kind = "居然读出来了？", "无异常"
        except UnicodeDecodeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(6, "用 gbk 打开 utf-8 文件", kind, msg,
           "读写文本一律显式 encoding='utf-8'；读 JSON 用 json.load(open(path, encoding='utf-8'))")

        # 07 父进程用 gbk 解码子进程的 utf-8 输出
        r = subprocess.run([sys.executable, "-c", "print('下一站 → 作品线')"], capture_output=True)
        try:
            r.stdout.decode("gbk")
            msg, kind = "居然解出来了？", "无异常"
        except UnicodeDecodeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(7, "父进程用 gbk 解码子进程输出", kind, msg,
           "subprocess.run(..., text=True, encoding='utf-8', errors='replace')，别依赖系统默认编码")

        # 08 json.dumps 里塞 datetime
        try:
            json.dumps({"generated_at": datetime.datetime.now()}, ensure_ascii=False)
            msg, kind = "居然序列化了？", "无异常"
        except TypeError as e:
            msg, kind = "%s: %s" % (type(e).__name__, e), type(e).__name__
        记(8, "json.dumps 里放 datetime 对象", kind, msg,
           "先转成字符串：datetime.now().strftime('%Y-%m-%d %H:%M:%S') 再放进字典")

        # 09 版本号用字符串比大小（静默错）
        字符串比 = "2.10.0" < "2.2.0"                    # 逐字符比：'1' < '2' → True
        元组比 = tuple(map(int, "2.10.0".split("."))) < tuple(map(int, "2.2.0".split(".")))
        记(9, "版本号用字符串比大小", "静默错（不报错但结论反了）",
           "字符串 '2.10.0' < '2.2.0' → %s（错）；转成整数元组 (2,10,0) < (2,2,0) → %s（对）" % (字符串比, 元组比),
           "版本号比较先 split('.') 再转 int 元组；或者用 packaging.version（第三方）")

        # 10 演示库不重置就重跑（静默漂移）
        db10 = day40_build.准备库(os.path.join(TMP, "漂移41.db"))
        svc = 助手服务(db10)
        svc.ask("番茄还有货吗？", "S001")
        n1 = svc.history(limit=1)[1]["total"]           # 19 + 1 = 20
        svc.ask("番茄还有货吗？", "S001")                # 同 id 重发：UPSERT 只更新
        n2 = svc.history(limit=1)[1]["total"]           # 仍 20
        svc.ask("送到小区要运费吗？", "S006")            # 换新 id：+1
        n3 = svc.history(limit=1)[1]["total"]           # 21
        记(10, "演示库不重置就重跑", "静默错（行数悄悄变）",
           "首次 19→%d；同 id S001 重发 → %d（不增）；换新 id S006 → %d（+1）" % (n1, n2, n3),
           "每次演示前调用 day40_build.准备库(db) 从 留言库39.db 重新复制；或每次用新文件名/新端口")

        # 11 文本模式读文件算 sha256（静默错）
        p = os.path.join(TMP, "换行样本.txt")
        open(p, "wb").write("a\r\nb\r\n".encode("utf-8"))     # 故意写 Windows 换行 \r\n
        二进制 = hashlib.sha256(open(p, "rb").read()).hexdigest()[:12]
        文本模式 = hashlib.sha256(open(p, "r", encoding="utf-8").read().encode("utf-8")).hexdigest()[:12]
        记(11, "用文本模式读文件算 sha256", "静默错（指纹变了）",
           "rb 读 → %s；文本模式读再编码 → %s（%s）" % (二进制, 文本模式, "不同" if 二进制 != 文本模式 else "相同"),
           "算指纹/校验和一律 open(path, 'rb') 分块读，不做换行转换")

        # 12 相对路径 + chdir（静默错）
        旧cwd = os.getcwd()
        os.chdir(TMP)
        try:
            open("清单41.json", "w", encoding="utf-8").write("{}")
            写到哪 = os.path.abspath("清单41.json")
        finally:
            os.chdir(旧cwd)
        记(12, "相对路径写文件 + chdir", "静默错（文件写到别处）",
           "写到了 %s ｜ code/ 下那份 清单41.json 没被改动" % 写到哪.replace(TMP, "<临时目录>"),
           "路径统一用 HERE = os.path.dirname(os.path.abspath(__file__)) 拼绝对路径，不依赖当前目录")

        # 13 不看子进程 returncode（静默错）
        r1 = subprocess.run([sys.executable, "-c", "import sys; sys.exit(1)"], capture_output=True)
        try:
            subprocess.run([sys.executable, "-c", "import sys; sys.exit(1)"],
                           capture_output=True, check=True)
            msg2, kind2 = "没抛？", "无异常"
        except subprocess.CalledProcessError as e:
            msg2, kind2 = "%s: 退出码 %d" % (type(e).__name__, e.returncode), type(e).__name__
        记(13, "不看子进程 returncode", "静默错（失败被当成功）",
           "check=False 时 returncode=%d 不抛异常；check=True 时 → %s" % (r1.returncode, msg2),
           "总导演脚本用 returncode == 0 判成败；要更严就 check=True 接住 CalledProcessError")
    finally:
        shutil.rmtree(TMP, ignore_errors=True)

    json.dump({"count": len(结果), "errors": 结果}, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("=" * 78)
    print("第 41 课 · 站 7：演示现场 13 个坑（day41_errors.py）")
    print("=" * 78)
    for e in 结果:
        print("坑 %02d ｜ %s" % (e["no"], e["title"]))
        print("      类型：%s" % e["kind"])
        print("      现场：%s" % e["got"])
        print("      改法：%s" % e["fix"])
    print()
    print("共 %d 个坑 ｜ 已写出：%s" % (len(结果), os.path.basename(OUT)))


if __name__ == "__main__":
    main()
