# -*- coding: utf-8 -*-
"""
assistant34/router.py —— 第 34 课重构：原 day32_router.py 搬进包（相对导入 data）

一句话要往哪条路走？路由只看「字面线索」，按固定顺序一条条问：
    规则 1  有订单号 + 订单/到哪   → 办事：order_and_freight（还必须有地址）
    规则 2  「查下 X 的…」         → 办事：with_retry（X 查不到就换另一个商品）
    规则 3  两个商品 + 便宜/比价    → 办事：cheapest
    规则 4  商品 + 库存词 + 价格词  → 办事：cost_and_stock（必须有地址）
    规则 5  商品 + 库存词          → 办事：stock_check
    规则 6  有办事词但缺参数        → 反问澄清 clarify（绝不硬编）
    规则 7  分词后还有词            → 反馈 feedback
    规则 8  其余                    → 闲聊 chat

为什么顺序不能乱？
    「订单 A1025 到哪了？小区要运费吗？」里既有「订单」又有「运费」，
    先问订单就是 order_and_freight；先问运费就会变成「缺商品」的反问。
    规则路由的本质 = 先问最具体的，再问最含糊的。

运行：python day32_router.py   （把 19 条消息的路由结果打出来）
"""
from .legacy import day30_data as D30          # 第 36 课：老模块已搬进 assistant34/legacy/
from .legacy.day18_data import tokenize18

PRODUCTS = list(D30.PRICE)       # ["番茄", "土豆", "苹果", "鸡蛋"]
ADDRS = list(D30.FREIGHT)        # ["小区", "公司", "乡下"]
ORDER_IDS = list(D30.ORDERS)     # ["A1024", "A1025", "A1026"]

STOCK_WORDS = ("还有货", "有货吗", "有货", "还有吗", "库存", "还剩", "还有多少")
PRICE_WORDS = ("多少钱", "价格", "几元", "多贵", "一共要多少", "要多少")
FREIGHT_WORDS = ("运费", "送到", "邮费")
CHEAP_WORDS = ("便宜", "比价", "谁贵", "哪个贵")
POLITE = {"谢谢", "点赞", "辛苦", "你好", "您好"}
# 评价词：一出现就说明这是「留言反馈」而不是「办事请求」
# （「苹果很新鲜，价格便宜，满意。」里有「价格」二字，但人家是在夸，不是在问价）
EVAL_WORDS = ("新鲜", "满意", "实惠", "好吃", "点赞", "太差", "发霉", "投诉",
              "压坏", "放心", "很快", "很好", "不错", "便宜")


def first_in(text, words):
    """在 text 里找 words 中最先出现的那个词；一个都没有返回 None"""
    best = None
    for w in words:
        i = text.find(w)
        if i >= 0 and (best is None or i < best[0]):
            best = (i, w)
    return best[1] if best else None


def find_products(text):
    """找出句子里提到的商品，按在句中出现的先后排序"""
    hits = [(text.find(p), p) for p in PRODUCTS if p in text]
    hits.sort()
    return [p for _, p in hits]


def find_addr(text):
    """找出地址（小区 / 公司 / 乡下），多个取最先出现的"""
    return first_in(text, ADDRS)


def find_order(text):
    """找订单号：订单号是大写字母+数字，用户可能打成小写，统一转大写再找"""
    up = text.upper()
    hits = [(up.find(o), o) for o in ORDER_IDS if o in up]
    hits.sort()
    return hits[0][1] if hits else None


def has_any(text, words):
    """句子里有没有 words 中的任意一个"""
    return any(w in text for w in words)


def route(text):
    """
    一句话 → 路由结果字典：
        route   task / feedback / clarify / chat
        intent  办事线的 5 种意图之一（其余为 None）
        params  抽出来的参数（商品 / 地址 / 订单号…）
        why     为什么这么判（给人看的一句话）
        tokens  分词结果（反馈线直接用）
    """
    t = (text or "").strip()
    if not t:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "空消息，没法判断要干什么", "tokens": []}

    order = find_order(t)
    addr = find_addr(t)
    prods = find_products(t)
    stock_hit = has_any(t, STOCK_WORDS)
    price_hit = has_any(t, PRICE_WORDS)
    freight_hit = has_any(t, FREIGHT_WORDS)

    # ---- 规则 1：订单（最具体，先问它）----
    if order and ("订单" in t or "单号" in t or "到哪" in t):
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"order_id": order},
                    "why": "查到订单号 %s，但没说送到哪个地址（小区/公司/乡下）" % order,
                    "tokens": []}
        return {"route": "task", "intent": "order_and_freight",
                "params": {"order_id": order, "addr": addr},
                "why": "规则 1：有订单号 %s + 地址 %s" % (order, addr), "tokens": []}

    # ---- 规则 2：「查下 X 的…」：X 可能是表里没有的商品，走 with_retry ----
    if "查下" in t and "的" in t:
        i = t.find("查下") + 2
        j = t.find("的", i)
        bad = t[i:j].strip() if j > i else ""
        others = [p for p in prods if p != bad]
        if bad and others:
            if not addr:
                return {"route": "clarify", "intent": None,
                        "params": {"bad_product": bad, "product": others[0]},
                        "why": "想查 %s，但没说送到哪个地址" % bad, "tokens": []}
            return {"route": "task", "intent": "with_retry",
                    "params": {"bad_product": bad, "product": others[0], "addr": addr,
                               "fallback_product": others[0]},
                    "why": "规则 2：查下 %s（备选 %s）+ 地址 %s" % (bad, others[0], addr),
                    "tokens": []}

    # ---- 规则 3：两个商品 + 便宜/比价 → 比价 ----
    if len(prods) >= 2 and has_any(t, CHEAP_WORDS):
        return {"route": "task", "intent": "cheapest",
                "params": {"product": prods[0], "product2": prods[1]},
                "why": "规则 3：提到 %s 和 %s + 比价词" % (prods[0], prods[1]), "tokens": []}

    # ---- 规则 4：商品 + 库存词 + 价格词 → 总价与库存 ----
    if prods and stock_hit and price_hit:
        if not addr:
            return {"route": "clarify", "intent": None, "params": {"product": prods[0]},
                    "why": "想算 %s 的总价，但没说送到哪个地址" % prods[0], "tokens": []}
        return {"route": "task", "intent": "cost_and_stock",
                "params": {"product": prods[0], "addr": addr},
                "why": "规则 4：商品 %s + 库存词 + 价格词 + 地址 %s" % (prods[0], addr),
                "tokens": []}

    # ---- 规则 5：商品 + 库存词（没问价）→ 只查库存 ----
    if prods and stock_hit:
        return {"route": "task", "intent": "stock_check",
                "params": {"product": prods[0]},
                "why": "规则 5：商品 %s + 库存词，没问价" % prods[0], "tokens": []}

    # ---- 规则 6：有办事的词，但缺关键参数 → 反问，不硬编 ----
    # 守卫：如果句子里有「评价词」且能切出关键词，那它其实是留言（在夸/在骂），不是办事
    tokens = tokenize18(t)
    is_opinion = has_any(t, EVAL_WORDS) and bool(tokens)
    if (freight_hit or price_hit or stock_hit or "查" in t) and not is_opinion:
        return {"route": "clarify", "intent": None, "params": {},
                "why": "有办事意图，但信息不全或没有对应流程（缺商品名 / 订单号 / 地址）",
                "tokens": []}

    # ---- 规则 7：能切出有信息量的词 → 反馈 ----
    if tokens:
        if len(tokens) <= 1 and tokens[0] in POLITE and len(t) <= 8:
            return {"route": "chat", "intent": None, "params": {},
                    "why": "只切出一个礼貌词「%s」且句子很短 → 当寒暄" % tokens[0],
                    "tokens": tokens}
        return {"route": "feedback", "intent": None, "params": {},
                "why": "规则 7：切出 %d 个关键词（%s）" % (len(tokens), " ".join(tokens)),
                "tokens": tokens}

    # ---- 规则 8：兜底 ----
    return {"route": "chat", "intent": None, "params": {},
            "why": "没有办事线索，也切不出关键词 → 兜底话术", "tokens": tokens}


if __name__ == "__main__":
    from . import data as D
    print("=" * 70)
    print("19 条消息的路由结果（对照 gold_route）")
    print("=" * 70)
    ok = 0
    for m in D.MESSAGES:
        r = route(m["text"])
        good = r["route"] == m["gold_route"] and (
            m["gold_intent"] is None or r["intent"] == m["gold_intent"])
        ok += good
        print("%s %s [%s] → %-8s %-16s %s" % (
            "✓" if good else "×", m["id"], m["gold_route"],
            r["route"], r["intent"] or "-", m["text"]))
        print("       为什么：%s" % r["why"])
    print()
    print("路由正确：%d / %d" % (ok, len(D.MESSAGES)))
