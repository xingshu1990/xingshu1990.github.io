# -*- coding: utf-8 -*-
"""
day31_data.py —— 第 31 课的「任务清单」：复合任务（一个提问要跑好几步）

第 30 课：一句话 = 一张办事单 = 调一次工具。
第 31 课：一句话 = 一张「目标」= 模型/程序自己拆成好几步，反复调用工具。

    用户：「我要买土豆送到乡下，一共要多少钱？还有货吗？」
        ↓ 这不是一张单子能答完的，要三张：
    第 1 步  查价格(土豆)   → 土豆 三斤 十元
    第 2 步  查库存(土豆)   → 土豆 还剩 五份
    第 3 步  算运费(乡下)   → 乡下 运费 十元
    第 4 步  收尾汇总       → 把三次结果拼成一句人话

本文件只放「原料」：
  ① 复合任务清单 TASKS（intent 决定怎么拆步，params 提供参数）
  ② 步骤模板 PLANS（每种 intent 依次要调哪些工具、参数从哪来）
  ③ 数据表继续复用 day30_data（价格/库存/运费/订单一张表都没改）
不碰模型、不碰 Agent 循环。

运行：python day31_data.py   （体检打印，不写文件）
"""
import day30_data as D30

# ============================================================
# ① 步骤模板：intent → 依次要做的事
#    每一项 = (工具名, 参数键, 参数值来源)
#    参数值来源若是字符串且在 task 里能查到 → 取 task[来源]
#    否则把它当字面量用。
# ============================================================
PLANS = {
    # 买东西问总价 + 库存：查价格 → 查库存 → 算运费 → 汇总
    "cost_and_stock": [
        ("查价格", "商品", "product"),
        ("查库存", "商品", "product"),
        ("算运费", "地址", "addr"),
    ],
    # 比价：查 A 价格 → 查 B 价格 → 比大小
    "cheapest": [
        ("查价格", "商品", "product"),
        ("查价格", "商品", "product2"),
    ],
    # 只查库存
    "stock_check": [
        ("查库存", "商品", "product"),
    ],
    # 故意写错商品，演示「失败 → 改道重试」
    "with_retry": [
        ("查价格", "商品", "bad_product"),
        ("查库存", "商品", "product"),
        ("算运费", "地址", "addr"),
    ],
    # 查订单 + 运费
    "order_and_freight": [
        ("查订单", "订单号", "order_id"),
        ("算运费", "地址", "addr"),
    ],
}

# ============================================================
# ② 复合任务清单：一句话目标 + 参数 + 期望调用的工具顺序（用来验收）
# ============================================================
TASKS = [
    {"id": "T1", "intent": "cost_and_stock", "product": "土豆", "addr": "乡下",
     "q": "我要买土豆送到乡下，一共要多少钱？还有货吗？",
     "gold_tools": ["查价格", "查库存", "算运费"]},
    {"id": "T2", "intent": "cheapest", "product": "苹果", "product2": "鸡蛋",
     "q": "苹果和鸡蛋哪个便宜？",
     "gold_tools": ["查价格", "查价格"]},
    {"id": "T3", "intent": "stock_check", "product": "番茄",
     "q": "番茄还有货吗？",
     "gold_tools": ["查库存"]},
    {"id": "T4", "intent": "with_retry", "bad_product": "西瓜", "product": "番茄",
     "addr": "小区", "fallback_product": "番茄",
     "q": "帮我查下西瓜的价格，还有番茄的库存，送到小区要运费吗？",
     "gold_tools": ["查价格", "查价格", "查库存", "算运费"]},
    {"id": "T5", "intent": "order_and_freight", "order_id": "A1024", "addr": "公司",
     "q": "订单 A1024 到哪了？送到公司运费多少？",
     "gold_tools": ["查订单", "算运费"]},
]

# 留出集（不在 TASKS 里给 gold，用来做泛化验收）
TEST_TASKS = [
    {"id": "E1", "intent": "cost_and_stock", "product": "鸡蛋", "addr": "乡下",
     "q": "鸡蛋送到乡下多少钱？有货吗？",
     "gold_tools": ["查价格", "查库存", "算运费"]},
    {"id": "E2", "intent": "cheapest", "product": "土豆", "product2": "番茄",
     "q": "土豆和番茄谁便宜？",
     "gold_tools": ["查价格", "查价格"]},
]


def get_task(tid, tasks=None):
    """按 id 取任务"""
    tasks = TASKS if tasks is None else tasks
    for t in tasks:
        if t["id"] == tid:
            return t
    raise KeyError("没有这个任务：%s" % tid)


def resolve_val(task, src):
    """参数值来源 → 真值：能在 task 里查到就取，否则当字面量"""
    return task.get(src, src) if isinstance(src, str) else src


def plan_len(intent):
    """这个 intent 需要几步工具调用"""
    return len(PLANS[intent])


if __name__ == "__main__":
    print("复合任务 %d 条 + 留出 %d 条；工具表仍复用 day30（%d 个工具）"
          % (len(TASKS), len(TEST_TASKS), len(D30.SCHEMA)))
    print()
    for t in TASKS:
        steps = " → ".join(p[0] for p in PLANS[t["intent"]])
        print("  %-2s %-16s %d 步：%s" % (t["id"], t["intent"], plan_len(t["intent"]), steps))
        print("     问：%s" % t["q"])
    print()
    print("价格表复查：土豆=%s / 苹果=%s" % (" ".join(D30.PRICE["土豆"]), " ".join(D30.PRICE["苹果"])))
