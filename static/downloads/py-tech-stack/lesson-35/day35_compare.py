# -*- coding: utf-8 -*-
"""
day35_compare.py —— 第 35 课核心实验：同一份 ChatService，三种门面同台对照

三个门面：
    标准库  assistant34.server.make_server(cfg)        （http.server，零依赖）
    Flask   day35_flask_app.create_app(cfg, svc)       （WSGI，第三方）
    FastAPI day35_fastapi_app.create_app(cfg, svc)     （ASGI + Pydantic，第三方）

做四件事：
    ① 9 条相同请求分别打三个门面：比状态码 + 比契约字段（忽略 rid / elapsed_ms 这类每次都变的）
    ② 裸 FastAPI（不注册异常处理器）对同一批请求的默认长相：422 + {"detail": [...]}
    ③ 每个门面 15 次 POST /api/chat 的耗时：min / 中位 / P95（只看数量级）
    ④ 依赖与导入成本：声明依赖闭包、venv 实际安装包数、import 耗时

运行（必须在装了 Flask / FastAPI 的隔离 venv 里）：
    .venv35\\Scripts\\python.exe day35_compare.py
结果同时写出 code/交付数据35.json，供 day35_handcalc.py 与 day35_check.py 复用。
"""
import json
import logging
import os
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from importlib import metadata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from assistant34 import __version__
from assistant34.config import Config
from assistant34.server import make_server
from assistant34.service import ChatService

import day35_fastapi_app as FA
import day35_flask_app as FL

N_LATENCY = 25
CASES = [
    ("01 办事·查库存", "POST", "/api/chat", {"text": "番茄还有货吗？"}),
    ("02 办事·三步", "POST", "/api/chat", {"text": "我要买土豆送到乡下，一共要多少钱？还有货吗？"}),
    ("03 反馈·已知判错", "POST", "/api/chat", {"text": "包装结实，苹果一个没压坏，放心。"}),
    ("04 空消息", "POST", "/api/chat", {"text": "   "}),
    ("05 类型错 text=123", "POST", "/api/chat", {"text": 123}),
    ("06 超长 201 字", "POST", "/api/chat", {"text": "番" * 201}),
    ("07 方法错 GET", "GET", "/api/chat", None),
    ("08 路径不存在", "GET", "/nope", None),
    ("09 缺 text 键", "POST", "/api/chat", {"txt": "x"}),
]
COMPARE_KEYS = ("ok", "code", "route", "intent", "reply", "error")


def http(method, port, path, payload=None, timeout=15):
    url = "http://127.0.0.1:%d%s" % (port, path)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json; charset=utf-8")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8")
            status = r.status
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        status = e.code
    try:
        body = json.loads(raw)
    except Exception:
        body = {"_raw": raw[:200]}
    return status, body


def cfg_for(tag, td):
    return Config(port=0, log_path=os.path.join(td, "%s_biz.log" % tag),
                  access_log=os.path.join(td, "%s_acc.log" % tag))


def start_stdlib(cfg, svc):
    httpd = make_server(cfg, service=svc)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port, lambda: httpd.shutdown()


def start_flask(app):
    from werkzeug.serving import make_server as wz_make_server
    logging.getLogger("werkzeug").setLevel(logging.ERROR)   # 关掉 Werkzeug 自己的逐条访问日志
    srv = wz_make_server("127.0.0.1", 0, app, threaded=True)
    port = srv.server_port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port, srv.shutdown


def start_fastapi(app):
    import uvicorn
    cfg = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error", access_log=False)
    server = uvicorn.Server(cfg)
    threading.Thread(target=server.run, daemon=True).start()
    t0 = time.perf_counter()
    while not server.started:
        if time.perf_counter() - t0 > 15:
            raise RuntimeError("uvicorn 启动超时")
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]

    def stop():
        server.should_exit = True
        time.sleep(0.15)
    return server, port, stop


def sig(body):
    """契约签名：只取契约字段（忽略 rid / elapsed_ms 等每次都变的值）"""
    return {k: body.get(k) for k in COMPARE_KEYS if k in body}


def closure(names):
    """声明依赖的传递闭包（不评估环境标记，只按 Requires-Dist 往下追）"""
    seen, stack = set(), list(names)
    while stack:
        n = stack.pop()
        key = n.lower().replace("_", "-")
        if key in seen:
            continue
        seen.add(key)
        try:
            reqs = metadata.requires(n) or []
        except metadata.PackageNotFoundError:
            continue
        for r in reqs:
            if "extra ==" in r or "extra==" in r:
                continue
            name = r.strip().split(";")[0]
            for ch in "<>=!~[ ":
                name = name.split(ch)[0]
            stack.append(name.strip())
    return sorted(seen)


def measure_import_ms(code):
    """新开子进程测 import 耗时（进程冷启动，排除缓存影响）"""
    t0 = time.perf_counter()
    r = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True, timeout=60)
    return round((time.perf_counter() - t0) * 1000, 1), r.returncode, (r.stdout + r.stderr).strip()[:120]


def main():
    td = tempfile.mkdtemp(prefix="day35_")
    out = {"version": __version__, "n_latency": N_LATENCY, "cases": []}

    # ---------- 起四个服务器 ----------
    cfg_std = cfg_for("std", td)
    srv_std, port_std, stop_std = start_stdlib(cfg_std, ChatService(config=cfg_std))
    cfg_fl = cfg_for("flask", td)
    app_fl = FL.create_app(cfg_fl, ChatService(config=cfg_fl))
    srv_fl, port_fl, stop_fl = start_flask(app_fl)
    cfg_fa = cfg_for("fastapi", td)
    app_fa = FA.create_app(cfg_fa, ChatService(config=cfg_fa))
    srv_fa, port_fa, stop_fa = start_fastapi(app_fa)
    cfg_raw = cfg_for("raw", td)
    app_raw = FA.create_raw_app(cfg_raw, ChatService(config=cfg_raw))
    srv_raw, port_raw, stop_raw = start_fastapi(app_raw)

    ports = {"标准库": port_std, "Flask": port_fl, "FastAPI": port_fa}
    try:
        # ---------- ① 9 条用例 × 3 门面 ----------
        exact = 0
        core_ok = 0
        status_ok = 0
        for name, method, path, payload in CASES:
            row = {"name": name, "method": method, "path": path,
                   "payload": payload if not (isinstance(payload, dict) and len(str(payload)) > 60) else "（长文本）",
                   "results": {}}
            sigs, cores, statuses = {}, {}, {}
            for fw, port in ports.items():
                status, body = http(method, port, path, payload)
                s = sig(body)
                row["results"][fw] = {"status": status, "sig": s}
                sigs[fw] = (status, s)
                statuses[fw] = status
                # 核心契约：状态码 + code + 业务字段（route/intent/reply）；不比 error 文案
                cores[fw] = (status, s.get("ok"), s.get("code"), s.get("route"), s.get("intent"), s.get("reply"))
            same_status = len(set(statuses.values())) == 1
            same_core = len(set(json.dumps(v, ensure_ascii=False, sort_keys=True) for v in cores.values())) == 1
            same = len(set(json.dumps(v, ensure_ascii=False, sort_keys=True) for v in sigs.values())) == 1
            row.update({"same_status": same_status, "same_core": same_core, "same": same})
            exact += int(same)
            core_ok += int(same_core)
            status_ok += int(same_status)
            out["cases"].append(row)

        # ---------- ② 裸 FastAPI 默认长相 ----------
        raw_rows = []
        for name, method, path, payload in [CASES[3], CASES[4], CASES[8]]:
            status, body = http(method, port_raw, path, payload)
            raw_rows.append({"case": name, "status": status,
                             "body": json.dumps(body, ensure_ascii=False)[:220]})
        out["raw_fastapi"] = raw_rows

        # ---------- ③ 延迟 ----------
        lat = {}
        for fw, port in ports.items():
            times = []
            for _ in range(N_LATENCY):
                t0 = time.perf_counter()
                status, body = http("POST", port, "/api/chat", {"text": "番茄还有货吗？"})
                ms = (time.perf_counter() - t0) * 1000
                assert status == 200 and body.get("ok"), (fw, status, body)
                times.append(ms)
            times.sort()
            p95_idx = max(0, int(0.95 * len(times) + 0.999999) - 1)   # 最近秩法
            lat[fw] = {"n": len(times), "min": round(times[0], 3),
                       "median": round(statistics.median(times), 3),
                       "p95": round(times[min(p95_idx, len(times) - 1)], 3),
                       "mean": round(sum(times) / len(times), 3)}
        out["latency_ms"] = lat
    finally:
        stop_std(); stop_fl(); stop_fa(); stop_raw()

    # ---------- ④ 依赖与导入 ----------
    out["agreement"] = {"exact": exact, "core": core_ok, "status": status_ok, "total": len(CASES)}
    all_names = sorted(set(d.metadata["Name"].lower() for d in metadata.distributions()))
    out["deps"] = {
        "flask_closure": closure(["flask"]),
        "fastapi_closure": closure(["fastapi"]),
        "uvicorn_closure": closure(["uvicorn"]),
        "venv_total": len(all_names),
        "venv_non_pip": len([n for n in all_names if n != "pip"]),
        "venv_names": all_names,
    }
    out["versions"] = {p: metadata.version(p) for p in ("flask", "fastapi", "uvicorn", "httpx", "werkzeug", "pydantic")}
    out["import_ms"] = {}
    for label, code in [
        ("标准库 http.server", "import http.server, json"),
        ("assistant34.server", "import assistant34.server"),
        ("flask", "import flask"),
        ("fastapi", "import fastapi"),
        ("uvicorn", "import uvicorn"),
    ]:
        ms, rc, msg = measure_import_ms(code)
        out["import_ms"][label] = {"ms": ms, "rc": rc, "note": msg}

    with open(os.path.join(HERE, "交付数据35.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # ---------- 打印 ----------
    print("=" * 78)
    print("第 35 课对照实验：同一份 ChatService × 三种 HTTP 门面（Python %s）"
          % sys.version.split()[0])
    print("=" * 78)
    print("\n【① 9 条相同请求，三个门面结果对比】（只比契约字段，不比 rid / elapsed_ms）")
    for row in out["cases"]:
        print("\n%-18s %s %s" % (row["name"], row["method"], row["path"]))
        for fw in ("标准库", "Flask", "FastAPI"):
            r = row["results"][fw]
            s = r["sig"]
            brief = s.get("code")
            if s.get("ok") is True:
                brief += " route=%s intent=%s reply=%s" % (s.get("route"), s.get("intent"), s.get("reply"))
            elif s.get("error"):
                brief += " error=%s" % s.get("error")
            print("   %-8s %d  %s" % (fw, r["status"], brief[:96]))
        print("   三个门面一致：状态码 %s ｜ 核心契约 %s ｜ 含错误文案逐字 %s" % (
            "✓" if row["same_status"] else "✗", "✓" if row["same_core"] else "✗", "✓" if row["same"] else "✗"))
    print("\n【② 裸 FastAPI（不注册异常处理器）的默认长相】")
    for r in out["raw_fastapi"]:
        print("   %-18s → %d  %s" % (r["case"], r["status"], r["body"]))
    print("\n【③ %d 次 POST /api/chat 耗时（毫秒，本机回环，只看数量级）】" % N_LATENCY)
    for fw, v in lat.items():
        print("   %-8s n=%d  min=%.3f  中位=%.3f  P95=%.3f  平均=%.3f"
              % (fw, v["n"], v["min"], v["median"], v["p95"], v["mean"]))
    print("\n【④ 依赖与导入】")
    print("   Flask 声明依赖闭包  %d 个：%s" % (len(out["deps"]["flask_closure"]), ", ".join(out["deps"]["flask_closure"])))
    print("   FastAPI 声明依赖闭包 %d 个：%s" % (len(out["deps"]["fastapi_closure"]), ", ".join(out["deps"]["fastapi_closure"])))
    print("   venv 实际安装分布   %d 个（其中非 pip %d 个）" % (out["deps"]["venv_total"], out["deps"]["venv_non_pip"]))
    print("   版本：" + "  ".join("%s=%s" % kv for kv in out["versions"].items()))
    print("   import 耗时（含解释器冷启动）：")
    for k, v in out["import_ms"].items():
        print("      %-20s %7.1f ms" % (k, v["ms"]))
    print("\n三层一致性：状态码 %d / %d ｜ 核心契约（状态码+code+业务结果）%d / %d ｜ 含 error 文案逐字 %d / %d"
          % (status_ok, len(CASES), core_ok, len(CASES), exact, len(CASES)))
    print("已写出：交付数据35.json")


if __name__ == "__main__":
    main()
