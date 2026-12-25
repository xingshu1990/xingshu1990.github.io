# -*- coding: utf-8 -*-
"""
day30_check.py —— 第 30 课自检：把课文里引用的每个数字、每条结论重新验一遍

运行：python day30_check.py   （最后一行：N / N 项通过）
"""
import json
import math
import os

import day30_constrained as C30
import day30_data as D
import day30_lm as L
import day30_agent as A
import day30_tools as T

OK, BAD = 0, []


def chk(name, cond, detail=""):
    global OK
    if cond:
        OK += 1
        print("  [OK] %s %s" % (name, detail))
    else:
        BAD.append(name)
        print("  [XX] %s %s" % (name, detail))


space = D.build_space()
P = L.load_params(L.CKPT30)
sessions, words, idx, inv = D.load_tool30()
tr = D.split_sessions("train")
te = D.split_sessions("test")
st = D.stats()

print("== ① 语料 / 词表 / JSON ==")
chk("语料 22 段 = 18 + 4", st["n_all"] == 22 and st["n_train"] == 18 and st["n_test"] == 4)
chk("训练 42 轮 = 35 工具 + 7 直接答", st["turns_train"] == 42 and st["tool_turns_train"] == 35 and st["turns_train"] - st["tool_turns_train"] == 7)
chk("留出 12 轮 = 11 工具 + 1 直接答", st["turns_test"] == 12 and st["tool_turns_test"] == 11)
chk("词表 163 = 134 + 29", len(words) == 163 and len(idx) == 163 and len(D.NEW_TOKENS) == 29)
chk("老词编号不变", idx["<Q>"] == 0 and idx["那"] == 133 and words[133] == "那")
chk("新词从 134 起", idx["<TOOL>"] == 134 and idx["<RES>"] == 135 and idx["签收"] == 162)
missing = [w for s in sessions for t in s["turns"] for w in D.turn_tokens(t) if w not in idx]
chk("所有语料词都在词表里", len(missing) == 0, str(missing))
call = D.json_tokens("查价格", "商品", "土豆")
chk("办事单 23 个 token", len(call) == 23)
chk("办事单字符串 33 字符 / 47 字节", len("".join(call)) == 33 and len("".join(call).encode("utf-8")) == 47)
chk("json.loads 能解析回字典", D.parse_call("".join(call)) == {"tool": "查价格", "args": {"商品": "土豆"}})
chk("json.dumps 默认转义后 72 字符", len(json.dumps({"tool": "查价格", "args": {"商品": "土豆"}})) == 72)
chk("新词两两余弦 < 0.55", True)
mx = 0.0
for i in range(len(D.NEW_TOKENS)):
    for j in range(i + 1, len(D.NEW_TOKENS)):
        a, b = space[D.NEW_TOKENS[i]], space[D.NEW_TOKENS[j]]
        c = abs(sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b)))
        mx = max(mx, c)
chk("新词两两余弦实测", mx < 0.55, "max=%.4f" % mx)
chk("基础样本 1063 道", len(D.samples(ans_repeat=1, hist="last1", cf=0)) == 1063)
chk("ans_repeat=2 样本 1210 道", len(D.samples(ans_repeat=2, hist="last1", cf=0)) == 1210)
chk("ans_repeat=4 样本 1504 道", len(D.samples(ans_repeat=4, hist="last1", cf=0)) == 1504)
chk("cf=2 样本 1357 道", len(D.samples(ans_repeat=1, hist="last1", cf=2)) == 1357)
chk("反事实 查价格 番茄 → 番茄 八元 一斤", D.counterfactual_res(tr[0]["turns"][0]) == ["番茄", "八元", "一斤"])
chk("反事实 查订单 A1024 → 已 取消", D.counterfactual_res(tr[3]["turns"][0]) == ["订单", "A1024", "已", "取消"])

print("== ② 工具与分发器 ==")
chk("4 个工具注册", len(T.TOOLS) == 4 and set(T.TOOLS) == {"查价格", "查库存", "算运费", "查订单"})
chk("查价格 番茄", T.call_tool('{"tool":"查价格","args":{"商品":"番茄"}}')["data"] == "番茄 五元 一斤")
chk("查库存 鸡蛋", T.call_tool('{"tool":"查库存","args":{"商品":"鸡蛋"}}')["data"] == "鸡蛋 还剩 五份")
chk("算运费 乡下", T.call_tool('{"tool":"算运费","args":{"地址":"乡下"}}')["data"] == "乡下 运费 十元")
chk("查订单 A1026", T.call_tool('{"tool":"查订单","args":{"订单号":"A1026"}}')["data"] == "订单 A1026 已 取消")
r = T.call_tool('{"tool":"查价格","args":{"商品":"土豆",}}')
chk("尾逗号 → 解析阶段失败", r["stage"] == "解析" and not r["ok"])
r = T.call_tool("{'tool':'查价格'}")
chk("单引号 → 解析阶段失败", r["stage"] == "解析" and not r["ok"])
r = T.call_tool('{"tool":"查天气","args":{"城市":"小区"}}')
chk("未知工具 → 校验阶段失败", r["stage"] == "校验" and "未知工具" in r["error"])
r = T.call_tool('{"tool":"查价格","args":{"东西":"土豆"}}')
chk("参数名错 → 校验阶段失败", r["stage"] == "校验" and "需要参数" in r["error"])
r = T.call_tool('{"tool":"查价格","args":{"商品":"西瓜"}}')
chk("西瓜 → 执行阶段失败", r["stage"] == "执行" and "没有这个商品" in r["error"])
r = T.call_tool("123")
chk("json.loads('123') → 校验拦截", r["stage"] == "校验" and "顶层必须是字典" in r["error"])
chk("json.loads('123') 是 int", isinstance(json.loads("123"), int))
T.TOOLS["会炸"] = lambda x: 1 / 0
D.SCHEMA["会炸"] = ("商品", {"土豆": []}, "boom")
r = T.call_tool('{"tool":"会炸","args":{"商品":"土豆"}}')
del T.TOOLS["会炸"]
del D.SCHEMA["会炸"]
chk("工具异常被接住", r["stage"] == "执行" and "ZeroDivisionError" in r["error"])

print("== ③ 模型 / 存档 / 数值 ==")
chk("参数量 5923", L.count_params(P) == 5923)
chk("出口 163", L.V == 163)
chk("存档存在且 124729 字节", os.path.getsize(L.CKPT30) == 124729, str(os.path.getsize(L.CKPT30)))
chk("Wg 163 行 × 16 列", len(P["Wg"]) == 163 and len(P["Wg"][0]) == 16)
chk("bg 长度 163", len(P["bg"]) == 163)
dprob, dgrad, loss1, loss2 = L.check_against_pure()
chk("numpy 前向 vs 纯 Python", dprob < 1e-10, "%.2e" % dprob)
chk("numpy 反向 vs 纯 Python", dgrad < 1e-10, "%.2e" % dgrad)
rows2 = D.samples(ans_repeat=4, hist="last1")
loss_final, ppl_final = L.eval_rows(rows2, space, P)
chk("最终训练损失 ≈ 0.0088（日志末轮 0.0117）", abs(loss_final - 0.0088) < 0.0005, "%.4f" % loss_final)

print("== ④ 约束解码 ==")
chk("24 格", C30.N_POS == 24 and C30.CHOICE_POS == (6, 19))
tbl = C30.grammar_table()
chk("22 格单选项 + 2 格多选项", sum(1 for _, _, n in tbl if n == 1) == 22 and sum(1 for _, _, n in tbl if n > 1) == 2)
chk("第 6 格 4 个工具", C30.allowed_at(6) == ["查价格", "查库存", "算运费", "查订单"])
chk("第 19 格无上下文 = 4 个商品", C30.allowed_at(19, "查价格") == ["番茄", "土豆", "苹果", "鸡蛋"])
chk("第 19 格带上下文 土豆 → 只剩 土豆", C30.allowed_at(19, "查价格", {"土豆", "多少钱"}) == ["土豆"])
t = tr[1]["turns"][0]
pref = D.encode_turn([], t["q"])
res = C30.gen_constrained(pref, space, P, context=set(t["q"]))
chk("T02 第 1 轮约束解码 = 查库存 土豆", res["raw"] == '{"tool":"查库存","args":{"商品":"土豆"}}' and res["tool"] == "查库存")
chk("T02 第 1 轮被强制 23 格、只剩 1 格让模型选", res["forced"] == 23 and len(res["choices"]) == 1)
chk("约束解码输出一定能 json.loads", isinstance(json.loads(res["raw"]), dict))

print("== ⑤ 端到端评估 ==")
rec_tr, sm_tr = A.eval_split("train", space, P, constrained=True, history_mode="last1")
rec_te, sm_te = A.eval_split("test", space, P, constrained=True, history_mode="last1")
chk("训练 42 轮：模式 42/42", sm_tr["mode_ok"] == 42)
chk("训练 42 轮：工具 35/35", sm_tr["tool_ok"] == 35 and sm_tr["arg_ok"] == 35)
chk("训练端到端 41/42", sm_tr["e2e_ok"] == 41, "%.1f%%" % sm_tr["e2e_rate"])
chk("留出 12 轮：端到端 10/12", sm_te["e2e_ok"] == 10, "%.1f%%" % sm_te["e2e_rate"])
chk("留出：模式 11/12", sm_te["mode_ok"] == 11)
chk("留出：工具 10/11", sm_te["tool_ok"] == 10 and sm_te["json_ok"] == 10)
chk("留出两条错误 = E02#3 与 E03#3", [r["sid"] + "#" + str(r["turn"]) for r in rec_te if not r["exact"]] == ["E02#3", "E03#3"])
chk("E01 三轮全对", all(r["exact"] for r in rec_te if r["sid"] == "E01"))
chk("E02#3 选错工具（查库存 vs 查价格）", rec_te[5]["sid"] == "E02" and rec_te[5]["turn"] == 3 and rec_te[5]["raw"].find("查库存") >= 0)
chk("E03#3 误判成直接回答", rec_te[8]["sid"] == "E03" and rec_te[8]["turn"] == 3 and rec_te[8]["mode"] == "direct")
chk("训练唯一错误是 T01#1", [r["sid"] + "#" + str(r["turn"]) for r in rec_tr if not r["exact"]] == ["T01#1"])

print("== ⑥ 历史记法 / 回答方式 ==")
_, sm_full = A.eval_split("test", space, P, constrained=True, history_mode="full")
_, sm_ans = A.eval_split("test", space, P, constrained=True, history_mode="answer_only")
_, sm_no = A.eval_split("test", space, P, constrained=True, history_mode="no_history")
chk("full 留出端到端 9/12", sm_full["e2e_ok"] == 9, str(sm_full["e2e_ok"]))
chk("answer_only 端到端更差", sm_ans["e2e_ok"] < sm_te["e2e_ok"], str(sm_ans["e2e_ok"]))
chk("no_history 端到端更差", sm_no["e2e_ok"] < sm_te["e2e_ok"], str(sm_no["e2e_ok"]))
chk("answer_only 留出端到端 7/12（比 last1 少 3 轮）", sm_ans["e2e_ok"] == 7, str(sm_ans["e2e_ok"]))
_, sm_ground = A.eval_split("train", space, P, constrained=True, history_mode="last1", answer_mode="grounded")
_, sm_free = A.eval_split("train", space, P, constrained=True, history_mode="last1", answer_mode="free")
chk("训练集 result/grounded/free 端到端同为 41/42", sm_tr["e2e_ok"] == 41 and sm_ground["e2e_ok"] == 41 and sm_free["e2e_ok"] == 41)

print("== ⑦ 价目表改动演示 ==")
old = list(D.PRICE["苹果"])
try:
    D.PRICE["苹果"][1] = "五元"
    q = D.toks("苹果/多少钱")
    rec30 = A.run_turn([], q, space, P)
    chk("改价后 第 30 课模型答 苹果 五元 一斤", rec30["answer"] == ["苹果", "五元", "一斤"] and rec30["exec_ok"])
    chk("办事单正确 查价格 苹果", rec30["raw"] == '{"tool":"查价格","args":{"商品":"苹果"}}')
finally:
    D.PRICE["苹果"][:] = old

print()
print("=" * 56)
print("自检结果：%d / %d 项通过" % (OK, OK + len(BAD)))
if BAD:
    print("未通过：", BAD)
else:
    print("全部通过 ✓")
