# -*- coding: utf-8 -*-
"""
day30_errors.py —— 第 30 课的「报错排查课」：工具调用会从哪里翻车

真实系统里，模型吐出来的东西**不可信**：
  · 标点写错（少引号、多逗号、用单引号）
  · 话痨（JSON 前面加一句「好的，我来查一下：」）
  · 编工具（查天气）、编参数名（东西）、编参数值（西瓜）
  · 返回的 JSON 根本不是字典（123、列表）
  · 忘了写 <EOS> 一直往下编

所以工程上有一条铁律：
    **模型只负责「提议」，程序负责「把关」；任何一道关过不去，都要有兜底，不许崩。**

本脚本把 12 个坑逐个跑给你看，每个坑都打印「真实输出」和「正确做法」。

运行：python day30_errors.py
"""
import json
import os

import day30_constrained as C30
import day30_data as D
import day30_lm as L
import day30_agent as A
import day30_tools as T

space = D.build_space()
P = L.load_params(L.CKPT30) if os.path.exists(L.CKPT30) else L.make_params(warm=True)
tr = D.split_sessions("train")
te = D.split_sessions("test")


def head(n, title):
    print()
    print("=" * 66)
    print("坑 %d：%s" % (n, title))
    print("=" * 66)


# ------------------------------------------------------------
head(1, "JSON 用单引号 / 尾逗号 —— 差一个字符就整张单作废")
for label, text in (("单引号", "{'tool':'查价格','args':{'商品':'土豆'}}"),
                    ("尾逗号", '{"tool":"查价格","args":{"商品":"土豆",}}')):
    res = T.call_tool(text)
    print("  %s：%s" % (label, text))
    print("    → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
print("  正确做法：json.dumps 生成，不要手拼字符串。")

# ------------------------------------------------------------
head(2, "话痨：JSON 前面多了一句客套话")
text = '好的，我来查一下：{"tool":"查价格","args":{"商品":"土豆"}}'
res = T.call_tool(text)
print("  模型输出：%s" % text)
print("  → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
print("  正确做法：① 约束解码（只准输出 JSON）；② 兜底时用「找第一个 { 到最后一个 }」再试一次。")
start, end = text.find("{"), text.rfind("}")
print("  截取 {%s} 之后：json.loads 成功 → %s" % (text[start + 1:end], T.call_tool(text[start:end + 1])["data"]))

# ------------------------------------------------------------
head(3, "json.dumps 忘了 ensure_ascii=False —— 中文全变 \\uXXXX")
d = {"tool": "查价格", "args": {"商品": "土豆"}}
a = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
b = json.dumps(d)
print("  ensure_ascii=False：%s（%d 字符）" % (a, len(a)))
print("  默认（True）      ：%s（%d 字符）" % (b, len(b)))
print("  膨胀 %.1f 倍。按 token 计费时，这就是白花的钱。" % (len(b) / len(a)))

# ------------------------------------------------------------
head(4, "模型编了一个不存在的工具：查天气")
res = T.call_tool('{"tool":"查天气","args":{"城市":"小区"}}')
print("  → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
print("  正确做法：工具注册表 TOOLS 里没有的名字，校验阶段直接拒绝（而不是去 getattr 硬调）。")

# ------------------------------------------------------------
head(5, "参数名写错：把「商品」写成「东西」")
res = T.call_tool('{"tool":"查价格","args":{"东西":"土豆"}}')
print("  → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
print("  正确做法：每个工具都有一张 schema（参数名 + 允许的值），参数名对不上就拒绝。")

# ------------------------------------------------------------
head(6, "参数值不存在：西瓜（工具函数自己返回错误）")
res = T.call_tool('{"tool":"查价格","args":{"商品":"西瓜"}}')
print("  → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
print("  正确做法：函数查不到就返回 {ok: False, error: ...}，不要返回空字符串假装成功。")

# ------------------------------------------------------------
head(7, "工具函数自己抛异常（1/0）—— 分发器必须接住")
T.TOOLS["会炸"] = lambda x: 1 / 0
D.SCHEMA["会炸"] = ("商品", {"土豆": []}, "boom")
res = T.call_tool('{"tool":"会炸","args":{"商品":"土豆"}}')
print("  → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))
del T.TOOLS["会炸"]
del D.SCHEMA["会炸"]
print("  如果这里不 try/except：整个客服程序当场崩溃，用户只看到 500。")

# ------------------------------------------------------------
head(8, "json.loads 返回的不一定是字典：'123' → 整数")
v = json.loads("123")
print("  json.loads('123') = %r  type=%s" % (v, type(v).__name__))
try:
    v.get("tool")
except AttributeError as e:
    print("  直接 .get('tool') → AttributeError: %s" % e)
res = T.call_tool("123")
print("  走 validate 兜底 → stage=%s  ok=%s  %s" % (res["stage"], res["ok"], res["error"]))

# ------------------------------------------------------------
head(9, "把「模型直接回答」硬当 JSON 解析")
q = D.toks("退款/怎么/申请")
rec = A.run_turn([], q, space, P)
print("  问「%s」→ 模型模式：%s，直接答：「%s」" % (" ".join(q), rec["mode"], " ".join(rec["answer"])))
try:
    json.loads(" ".join(rec["answer"]))
except json.JSONDecodeError as e:
    print("  如果不管模式硬 json.loads：%s" % e.msg)
print("  正确做法：先看模型有没有吐 <TOOL>，没有就是普通回答，不要进解析分支。")

# ------------------------------------------------------------
head(10, "自由生成（不加约束）写办事单：实测输出")
q = te[1]["turns"][0]["q"]                 # E02 第 1 轮：土豆 多少钱
pref = D.encode_turn([], q)
free = C30.gen_free(pref, space, P, max_new=40)
print("  问「%s」" % " ".join(q))
print("  自由生成：%s" % " ".join(free))
if free and free[0] == D.TOOL_TOK:
    raw_free = "".join(free[1:])
    res = T.call_tool(raw_free)
    print("  解析结果：stage=%s  ok=%s  %s" % (res.get("stage", "-"), res["ok"], res.get("error", res.get("data"))))
else:
    print("  （第一步就没吐 <TOOL>，走成了直接回答）")
cons = C30.gen_constrained(pref, space, P, context=set(q))
print("  约束解码：%s  → json.loads 成功，工具=%s" % (cons["raw"], cons["tool"]))
print("  注意：自由生成的 JSON 语法其实是对的，错在参数值 —— 问的是土豆，它填了苹果。")
print("  约束解码加了「上下文过滤」（只准填问题里出现过的候选值）后，第 19 格锁成 土豆。")

# ------------------------------------------------------------
head(11, "历史里不记 <TOOL> / <RES>：追问就丢了「刚才在查什么」")
s = te[0]
q2 = s["turns"][1]["q"]                    # E01 第 2 轮：那 鸡蛋 呢
for mode, label in (("last1", "带上一轮完整记录（含 <TOOL>/<RES>）"),
                    ("answer_only", "只留上一轮的问答（删掉工具记录）"),
                    ("no_history", "完全不带历史")):
    rec = A.run_turn(s["turns"][:1], q2, space, P, history_mode=mode)
    print("  %-34s → %s  %s  「%s」"
          % (label, rec["mode"], rec["raw"] or "", " ".join(rec["answer"])))
print("  正确做法：历史里必须保留「调了什么工具、参数是什么、返回了什么」，下一轮才知道接着查什么。")

# ------------------------------------------------------------
head(12, "把工具结果拼回上下文时漏了 <RES> 标记 —— 模型认不出这是结果")
q = D.toks("土豆/多少钱")
rec = A.run_turn([], q, space, P)
call_toks = rec["call_tokens"]
res_toks = rec["result"]["tokens"]
good_pref = D.encode_turn([], q) + [D.TOOL_TOK] + call_toks + [D.EOS, D.RES_TOK] + res_toks + [D.EOS, D.A_TOK]
bad_pref = D.encode_turn([], q) + [D.TOOL_TOK] + call_toks + [D.EOS] + res_toks + [D.EOS, D.A_TOK]
print("  正确拼法：... <EOS> <RES> 土豆 三斤 十元 <EOS> <A>")
print("    模型复述：%s" % " ".join(L.generate(good_pref, space, P, max_new=12)))
print("  漏掉 <RES>：... <EOS> 土豆 三斤 十元 <EOS> <A>")
print("    模型复述：%s" % " ".join(L.generate(bad_pref, space, P, max_new=12)))
print("  <RES> 是「接下来是工具结果」的标记；少了它，这段词在模型眼里就是普通正文，")
print("  它会当成上一轮的答案继续往下编。模板里的每个分隔符都不是装饰。")
