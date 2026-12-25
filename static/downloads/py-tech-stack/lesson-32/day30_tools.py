# -*- coding: utf-8 -*-
"""
day30_tools.py —— 第 30 课的「跑腿部门」：4 个本地函数 + 1 个分发器

模型只负责写「办事单」（JSON），真正干活的永远是本地函数：
    查价格(商品)   → 番茄/土豆/苹果/鸡蛋 多少钱
    查库存(商品)   → 还剩几份
    算运费(地址)   → 小区/公司/乡下 的运费
    查订单(订单号) → A1024/A1025/A1026 的状态

分发器 call_tool(办事单) 的铁律：**永远不抛异常**。
不管是 JSON 不合法、工具名不认识、参数名写错、商品不存在，还是工具函数自己炸了，
它都统一返回一个字典：
    {"ok": True,  "data": "土豆 三斤 十元", "tokens": ["土豆", "三斤", "十元"]}
    {"ok": False, "error": "……", "stage": "解析/校验/执行"}

运行：python day30_tools.py   （逐个试 4 个正常调用 + 7 种出错情况）
"""
import json

import day30_data as D

PRICE = D.PRICE
STOCK = D.STOCK
FREIGHT = D.FREIGHT
ORDERS = D.ORDERS

# 工具名 → 本地函数（先写函数，后面再登记）
def tool_price(product):
    if product not in PRICE:
        return {"ok": False, "error": "没有这个商品：%s" % product, "stage": "执行"}
    return {"ok": True, "data": " ".join(PRICE[product]), "tokens": list(PRICE[product])}


def tool_stock(product):
    if product not in STOCK:
        return {"ok": False, "error": "没有这个商品：%s" % product, "stage": "执行"}
    return {"ok": True, "data": " ".join(STOCK[product]), "tokens": list(STOCK[product])}


def tool_freight(addr):
    if addr not in FREIGHT:
        return {"ok": False, "error": "没有这个地址：%s" % addr, "stage": "执行"}
    return {"ok": True, "data": " ".join(FREIGHT[addr]), "tokens": list(FREIGHT[addr])}


def tool_order(order_id):
    if order_id not in ORDERS:
        return {"ok": False, "error": "查无此单：%s" % order_id, "stage": "执行"}
    return {"ok": True, "data": " ".join(ORDERS[order_id]), "tokens": list(ORDERS[order_id])}


# 工具注册表：名字 → 函数。模型只会吐出这 4 个名字里的一个
TOOLS = {
    "查价格": tool_price,
    "查库存": tool_stock,
    "算运费": tool_freight,
    "查订单": tool_order,
}


def validate(obj):
    """
    校验一张解析好的办事单。
    返回 (tool_name, key, val)；不合格就返回 (None, None, 错误信息)。
    """
    if not isinstance(obj, dict):
        return None, None, "顶层必须是字典，实际是 %s" % type(obj).__name__
    tool = obj.get("tool")
    if not isinstance(tool, str):
        return None, None, "缺少 tool 字段或它不是字符串"
    if tool not in TOOLS:
        return None, None, "未知工具：%s" % tool
    args = obj.get("args")
    if not isinstance(args, dict):
        return None, None, "缺少 args 字段或它不是字典"
    expect_key = D.SCHEMA[tool][0]
    got_keys = sorted(args.keys())
    if got_keys != [expect_key]:
        return None, None, "%s 需要参数「%s」，收到 %s" % (tool, expect_key, got_keys)
    val = args[expect_key]
    if not isinstance(val, str) or not val:
        return None, None, "参数「%s」必须是非空字符串" % expect_key
    return tool, expect_key, val


def call_tool(payload):
    """
    分发器：输入可以是「字符串」（模型吐出来的原文）或「字典」（已经解析好的）。
    四步：解析 → 校验 → 执行 → 兜底，全程不抛异常。
    """
    # 第 1 步：解析（字符串 → 字典）
    if isinstance(payload, str):
        try:
            obj = json.loads(payload)
        except json.JSONDecodeError as e:
            return {"ok": False, "error": "JSON 解析失败：%s（第 %d 行第 %d 列）"
                                          % (e.msg, e.lineno, e.colno), "stage": "解析"}
    elif isinstance(payload, dict):
        obj = payload
    else:
        return {"ok": False, "error": "办事单必须是字符串或字典", "stage": "解析"}

    # 第 2 步：校验（工具名、参数名、参数类型）
    tool, key, val = validate(obj)
    if tool is None:
        return {"ok": False, "error": val, "stage": "校验"}

    # 第 3 步：执行（就算函数自己抛异常，也在这里接住）
    try:
        res = TOOLS[tool](val)
    except Exception as e:                      # noqa: BLE001
        return {"ok": False, "error": "工具执行异常：%s: %s"
                                      % (type(e).__name__, e), "stage": "执行"}
    # 第 4 步：结果补上「是谁被调了」，方便写日志 / 塞回上下文
    if res.get("ok"):
        res["tool"] = tool
        res["arg"] = {key: val}
    return res


if __name__ == "__main__":
    print("工具注册表：%d 个 —— %s" % (len(TOOLS), " / ".join(TOOLS)))
    print()
    print("【正常调用 4 个】")
    for name, arg in (("查价格", "土豆"), ("查库存", "苹果"),
                      ("算运费", "公司"), ("查订单", "A1024")):
        key = D.SCHEMA[name][0]
        res = call_tool({"tool": name, "args": {key: arg}})
        print("  %-4s(%-5s) → ok=%s  %s" % (name, arg, res["ok"], res["data"]))
    print()
    print("【出错情况 7 种】")
    cases = [
        ("① 字符串少一个引号", '{"tool":"查价格","args":{"商品":"土豆}}'),
        ("② 尾逗号", '{"tool":"查价格","args":{"商品":"土豆",}}'),
        ("③ 单引号（不是 JSON）", "{'tool':'查价格','args':{'商品':'土豆'}}"),
        ("④ 工具名编造", '{"tool":"查天气","args":{"城市":"小区"}}'),
        ("⑤ 参数名写错", '{"tool":"查价格","args":{"东西":"土豆"}}'),
        ("⑥ 参数值不存在", '{"tool":"查价格","args":{"商品":"西瓜"}}'),
        ("⑦ 顶层是列表", '["查价格","土豆"]'),
    ]
    for label, payload in cases:
        res = call_tool(payload)
        print("  %-14s → stage=%-2s ok=%s  %s" % (label, res["stage"], res["ok"], res["error"]))
    print()
    print("【字典直接传（程序内部调用）】")
    res = call_tool({"tool": "算运费", "args": {"地址": "乡下"}})
    print("  ok=%s  data=%s  tool=%s  arg=%s" % (res["ok"], res["data"], res["tool"], res["arg"]))
    print()
    print("【工具函数自己抛异常也会被接住】")
    # 临时往注册表里塞一个会炸的函数，演示兜底
    TOOLS["会炸的工具"] = lambda x: 1 / 0
    D.SCHEMA["会炸的工具"] = ("商品", {}, "boom")
    res = call_tool({"tool": "会炸的工具", "args": {"商品": "土豆"}})
    print("  ok=%s  stage=%s  error=%s" % (res["ok"], res["stage"], res["error"]))
    del TOOLS["会炸的工具"]
    del D.SCHEMA["会炸的工具"]
