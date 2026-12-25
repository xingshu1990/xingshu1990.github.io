# -*- coding: utf-8 -*-
"""
assistant34/data.py —— 第 34 课重构：原 day32_data.py 原样搬进包（只改文件头）

收官项目：一个入口、三条专线的「社区团购小助手」
    用户说一句话
        │
        ├── 办事（查价格/库存/运费/订单）→ 第 31 课的多步 Agent（复用 4 个工具）
        ├── 反馈（夸/骂/建议）           → 第 16/17/18/20 课的分析流水线
        └── 闲聊 / 缺参数（反问澄清）     → 兜底话术
本文件只放「原料」，不写逻辑：
    ① MESSAGES  19 条混合消息（8 办事 + 8 反馈 + 1 缺参数 + 2 闲聊），每条带「标准答案」
    ② CLUSTER_NAMES  第 20 课 6 堆的人工主题名（机器只给堆号，名字是人起的）
    ③ get_message()  按编号取消息
运行：python day32_data.py   （体检打印，不写文件）
"""
from collections import Counter

# ============================================================
# ① 19 条混合消息（评测集）
#    gold_route : task / feedback / clarify / chat
#    gold_intent: 办事线的意图（对应 day31_data.PLANS 的 5 种）
#    gold_label : 反馈线的好评/差评（办事/闲聊为 None）
#    gold_tools : 办事线「应该依次调用哪几个工具」
#    gold_num   : 反馈留言在 40 条语料里的编号（用来对照真实标签）
# ============================================================
MESSAGES = [
    # ---------- 办事线 8 条（5 种意图各来一遍 + 留出说法） ----------
    {"id": "M01", "text": "我要买土豆送到乡下，一共要多少钱？还有货吗？",
     "gold_route": "task", "gold_intent": "cost_and_stock",
     "gold_tools": ["查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "价格 + 库存 + 运费 三件事"},
    {"id": "M02", "text": "苹果和鸡蛋哪个便宜？",
     "gold_route": "task", "gold_intent": "cheapest",
     "gold_tools": ["查价格", "查价格"], "gold_label": None, "gold_num": None,
     "note": "比价：查两次价格"},
    {"id": "M03", "text": "番茄还有货吗？",
     "gold_route": "task", "gold_intent": "stock_check",
     "gold_tools": ["查库存"], "gold_label": None, "gold_num": None,
     "note": "只查库存，一步办完"},
    {"id": "M04", "text": "帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？",
     "gold_route": "task", "gold_intent": "with_retry",
     "gold_tools": ["查价格", "查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "西瓜不在表里 → 失败后换番茄重试"},
    {"id": "M05", "text": "订单 A1024 到哪了？送到公司运费多少？",
     "gold_route": "task", "gold_intent": "order_and_freight",
     "gold_tools": ["查订单", "算运费"], "gold_label": None, "gold_num": None,
     "note": "查订单 + 算运费"},
    {"id": "M06", "text": "鸡蛋送到乡下多少钱？有货吗？",
     "gold_route": "task", "gold_intent": "cost_and_stock",
     "gold_tools": ["查价格", "查库存", "算运费"], "gold_label": None, "gold_num": None,
     "note": "换了商品的同款问法（留出）"},
    {"id": "M07", "text": "土豆和番茄谁便宜？",
     "gold_route": "task", "gold_intent": "cheapest",
     "gold_tools": ["查价格", "查价格"], "gold_label": None, "gold_num": None,
     "note": "换了商品顺序的比价（留出）"},
    {"id": "M08", "text": "订单 A1025 到哪了？小区要运费吗？",
     "gold_route": "task", "gold_intent": "order_and_freight",
     "gold_tools": ["查订单", "算运费"], "gold_label": None, "gold_num": None,
     "note": "换了订单号与地址（留出）"},

    # ---------- 缺参数：有话想办，但没说是哪个商品/订单 → 应该反问 ----------
    {"id": "M09", "text": "送到小区要运费吗？",
     "gold_route": "clarify", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "有运费意图但没说商品或订单号"},

    # ---------- 反馈线 8 条（直接取自 40 条标注留言，真假标签都有） ----------
    {"id": "M10", "text": "包装结实，苹果一个没压坏，放心。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "025",
     "note": "第 18 课那条判错的（「没压坏」塌成「压坏」）"},
    {"id": "M11", "text": "退款到账了吗？昨天申请的退款到现在没动静。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "011",
     "note": "售后催促"},
    {"id": "M12", "text": "蔬菜新鲜，分量足，实惠。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "016",
     "note": "夸新鲜"},
    {"id": "M13", "text": "自提点太远了，能不能换一个近一点的自提点？",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "005",
     "note": "抱怨自提点"},
    {"id": "M14", "text": "团长回复很快，服务很好，点赞！",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "007",
     "note": "夸团长服务"},
    {"id": "M15", "text": "水果发霉了，质量太差，投诉。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "差评", "gold_num": "033",
     "note": "质量投诉"},
    {"id": "M16", "text": "强烈建议增加无接触配送，小区门口就行。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "012",
     "note": "建议类，带「小区」二字但不是办事"},
    {"id": "M17", "text": "今天的蔬菜很新鲜，谢谢团长，下次还买。",
     "gold_route": "feedback", "gold_intent": None,
     "gold_tools": [], "gold_label": "好评", "gold_num": "003",
     "note": "带「谢谢」但不是纯寒暄"},

    # ---------- 闲聊兜底 2 条 ----------
    {"id": "M18", "text": "你好，在吗？",
     "gold_route": "chat", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "分词结果为空 → 走兜底"},
    {"id": "M19", "text": "谢谢啦",
     "gold_route": "chat", "gold_intent": None,
     "gold_tools": [], "gold_label": None, "gold_num": None,
     "note": "只有一个礼貌词、句子很短 → 走兜底"},
]

# ============================================================
# ② 6 堆的人工主题名（堆号由 day20 的层次聚类在第 34 轮喊停决定）
#    机器只负责「谁和谁一堆」，名字是人看完成员之后起的
# ============================================================
CLUSTER_NAMES = {
    1: "包装破损·退款补发",
    2: "价格品质·水果蔬菜",
    3: "团长服务·缺货",
    4: "配送时效",
    5: "自提点",
    6: "新鲜蔬菜",
}

ROUTE_NAMES = {
    "task": "办事线",
    "feedback": "反馈线",
    "clarify": "反问澄清",
    "chat": "闲聊兜底",
}


def get_message(mid):
    """按编号取一条消息；没有就报 KeyError（和字典取值一个规矩）"""
    for m in MESSAGES:
        if m["id"] == mid:
            return m
    raise KeyError("没有这条消息：%s" % mid)


def route_counts():
    """数一数每条路各有几条消息（体检用）"""
    return Counter(m["gold_route"] for m in MESSAGES)


if __name__ == "__main__":
    print("混合消息 %d 条：%s" % (
        len(MESSAGES),
        " / ".join("%s %d" % (ROUTE_NAMES[k], v) for k, v in route_counts().items())))
    print("办事意图分布：%s" % dict(Counter(
        m["gold_intent"] for m in MESSAGES if m["gold_route"] == "task")))
    print("反馈真假分布：%s" % dict(Counter(
        m["gold_label"] for m in MESSAGES if m["gold_route"] == "feedback")))
    print()
    for m in MESSAGES:
        extra = ""
        if m["gold_route"] == "task":
            extra = " → %s（%s）" % (m["gold_intent"], "→".join(m["gold_tools"]))
        elif m["gold_route"] == "feedback":
            extra = " → %s（语料 %s）" % (m["gold_label"], m["gold_num"])
        print("  %s [%-8s] %s%s" % (m["id"], m["gold_route"], m["text"], extra))
