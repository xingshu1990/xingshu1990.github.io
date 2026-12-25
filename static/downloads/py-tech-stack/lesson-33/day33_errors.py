# -*- coding: utf-8 -*-
"""
day33_errors.py —— 第 33 课·八个坑：把工程化路上最容易踩的错，一个个真踩一遍

跑法：python day33_errors.py
每个坑固定三段：现象（真异常/真输出）→ 原因 → 修法
"""
import json
import socket
import urllib.error
import urllib.request

import day32_assistant as A
import day33_server as SRV
from day33_service import ChatService


def pit1():
    print("坑 1｜把数字当消息传给 handle()：AttributeError")
    try:
        A.handle("E1", 123)
    except Exception as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：handle 里第一句是 text.strip()，int 没有 strip 方法")
    svc = ChatService()
    r = svc.ask(123)
    print("  修法：服务层入口先判类型 → ok=%s code=%s error=%s" % (r["ok"], r["code"], r["error"]))


def pit2():
    print("坑 2｜请求体不是 JSON：JSONDecodeError")
    try:
        json.loads("你好")
    except json.JSONDecodeError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：客户端把「普通文字」直接塞进了请求体，没包成 {\"text\": ...}")
    try:
        json.loads("你好")
        code = "OK"
    except json.JSONDecodeError as e:
        code = "BAD_JSON"
        msg = e.msg
    print("  修法：try json.loads → 失败回 400 code=%s error=请求体不是合法 JSON：%s" % (code, msg))


def pit3():
    print("坑 3｜请求体是 GBK 字节：UnicodeDecodeError")
    raw = '{"text":"你好"}'.encode("gbk")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：UTF-8 里一个汉字 3 字节，GBK 里 2 字节；拿 UTF-8 的尺子去量 GBK 的字节当然对不上")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as e:
        print("  修法：捕获 UnicodeDecodeError → 回 400 BAD_ENCODING（原因：%s）" % e.reason)


def pit4():
    print("坑 4｜端口被占用：OSError [WinError 10048]")
    s1 = SRV.make_server("127.0.0.1", 0)
    port = s1.server_address[1]
    try:
        SRV.make_server("127.0.0.1", port)
        print("  现象：居然绑上了？")
    except OSError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：这个端口已经被第一个服务占着；本课服务器关了 SO_REUSEADDR，不许悄悄抢")
    print("  修法：换一个端口（--port 8766）或先关掉旧服务；测试时用 --port 0 让系统挑空闲端口")
    s1.server_close()


def pit5():
    print("坑 5｜服务没启动：ConnectionRefusedError（包在 URLError 里）")
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()                                   # 立刻释放：这个端口没人听
    try:
        urllib.request.urlopen("http://127.0.0.1:%d/api/health" % port, timeout=3)
    except urllib.error.URLError as e:
        print("  现象：URLError: %s" % e)
        print("  内层：%s" % type(e.reason).__name__)
    print("  原因：客户端敲门，没人应；这个端口上根本没有服务在听")
    print("  修法：先起服务 python day33_server.py --port 8765；客户端连不上时给出这句提示")


def pit6():
    print("坑 6｜直接取 obj[\"text\"]：KeyError")
    obj = {"content": "你好"}
    try:
        obj["text"]
    except KeyError as e:
        print("  现象：%s: %s" % (type(e).__name__, e))
    print("  原因：对方发来的 JSON 里没有 text 这个键；直接下标取会抛 KeyError（在 HTTP 层就是 500）")
    ok = isinstance(obj, dict) and "text" in obj
    print("  修法：先判 isinstance(obj, dict) 且 \"text\" in obj → 不满足回 400 BAD_REQUEST（当前 ok=%s）" % ok)


def pit7():
    print("坑 7｜裸 except 吞掉拼写错误：不报错但结果是错的")
    items = [1, 2, 3]

    def sum_bare():
        try:
            total = 0
            for x in items:
                totle += x          # 故意拼错：totle
            return total
        except:                     # 裸 except：NameError 也被吞
            return 0

    def sum_fixed():
        total = 0
        for x in items:
            total += x
        return total

    print("  现象：sum_bare() = %d（不报错，但 1+2+3 应该是 6）" % sum_bare())
    try:
        total = 0
        for x in items:
            totle += x
    except NameError as e:
        print("  原因：%s: %s（totle 没赋值就被 +=，拼写错误变成了 UnboundLocalError）" % (type(e).__name__, e))
    print("  修法：不写裸 except；只抓认识的异常 → sum_fixed() = %d" % sum_fixed())


def pit8():
    print("坑 8｜json.dumps 忘了 ensure_ascii=False：中文变 \\uXXXX")
    a = json.dumps({"text": "番茄"})
    b = json.dumps({"text": "番茄"}, ensure_ascii=False)
    print("  现象：默认 → %s（%d 字符 / %d 字节）" % (a, len(a), len(a.encode("utf-8"))))
    print("  修法：加 ensure_ascii=False → %s（%d 字符 / %d 字节）" % (b, len(b), len(b.encode("utf-8"))))
    print("  原因：默认把非 ASCII 转成转义码，机器能读、人看不懂；中文接口一律关掉它")


if __name__ == "__main__":
    pit1()
    pit2()
    pit3()
    pit4()
    pit5()
    pit6()
    pit7()
    pit8()
