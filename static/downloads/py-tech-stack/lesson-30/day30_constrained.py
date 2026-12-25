# -*- coding: utf-8 -*-
"""
day30_constrained.py —— 第 30 课的「护栏」：约束解码（constrained decoding）

问题：
    模型吐办事单，本质是「连续猜 24 个词」：
        <TOOL> { " tool " : " 查价格 " , " args " : { " 商品 " : " 土豆 " } } <EOS>
    词表 163 个词，24 步，理论上有 163^24 种写法。
    只要有一个标点猜错（少个引号、多个逗号），json.loads 当场报错 —— 办事单作废。

解法（真实推理框架里叫 guided decoding / grammar-constrained decoding）：
    把「写 JSON」拆成 24 个格子，每个格子提前规定「这里只准填哪几个词」：
        第 0 格只准 {        第 1 格只准 "
        第 2 格只准 tool     ...
        第 6 格只准 4 个工具名之一     ← 真正让模型选的格子
        第 19 格只准该工具允许的参数值  ← 真正让模型选的格子
        第 23 格只准 <EOS>
    其余 22 格只有一个选项，模型连「选错」的机会都没有。
    每走一步：把不合法词的概率清零 → 剩下的重新归一化 → 再按贪心/温度挑。

结果：
    24 格里真正需要模型动脑的只有 2 格（工具名、参数值），
    格式合法性从「看运气」变成 100% 由程序保证。

运行：python day30_constrained.py   （打印一张 24 格表 + 约束解码一个例子）
"""
import os
import random

import numpy as np

import day27_lm as L27
import day30_data as D
import day30_lm as L

TOOL_NAMES = list(D.SCHEMA.keys())      # 查价格 / 查库存 / 算运费 / 查订单
N_POS = 24                              # 23 个 JSON token + 1 个 <EOS>
CHOICE_POS = (6, 19)                    # 真正让模型二选一的两格


def allowed_at(pos, tool=None, context=None):
    """
    第 pos 格允许填哪些词（返回词名列表）。
    tool    ：第 6 格选完的工具名 —— 第 15、19 格要看它
    context ：当前问题里出现过的词（集合）。给了它，第 19 格的参数值只准从
              「问题里出现过的合法值」里选（比如问「苹果 还 有 吗」就只准填 苹果）。
    """
    fixed = {
        0: ["{"], 1: ['"'], 2: ["tool"], 3: ['"'], 4: [":"], 5: ['"'],
        7: ['"'], 8: [","], 9: ['"'], 10: ["args"], 11: ['"'], 12: [":"],
        13: ["{"], 14: ['"'], 16: ['"'], 17: [":"], 18: ['"'],
        20: ['"'], 21: ["}"], 22: ["}"], 23: [D.EOS],
    }
    if pos in fixed:
        return fixed[pos]
    if pos == 6:
        return list(TOOL_NAMES)                 # 自由选：4 个工具
    if pos == 15:
        return [D.SCHEMA[tool][0]]              # 参数键由工具决定
    if pos == 19:
        vals = list(D.SCHEMA[tool][1].keys())
        if context:
            hit = [v for v in vals if v in context]
            if hit:
                return hit                      # 只准填问题里出现过的候选值
        return vals
    raise ValueError("pos 越界：%s" % pos)


def grammar_table():
    """打印用的 24 格表：[(pos, 说明, 选项数, 示例)]"""
    rows = []
    for pos in range(N_POS):
        opts = allowed_at(pos, "查价格")
        rows.append((pos, "、".join(opts), len(opts)))
    return rows


def gen_constrained(prefix, space, P, strategy="greedy", temp=1.0, seed=42,
                    max_new=40, context=None):
    """
    约束解码：
      第 1 步自由：模型在全部 163 个词里挑第一个词
         · 挑到 <TOOL> → 进入「24 格填空」，每格只准填合法词
         · 挑到别的词 → 说明这轮不用工具，按老办法自由答到 <EOS>
    返回字典：
      {"type": "tool", "call": [23 个 JSON token], "raw": 字符串,
       "forced": 被强制的格数, "choices": [(格子, 选项数, 选中词, 原始概率), ...]}
      {"type": "direct", "answer": [回答词]}
    """
    Pn = P if isinstance(P, dict) and isinstance(P.get("Wq"), np.ndarray) else L.to_np(P)
    rng = random.Random(seed)
    seq = list(prefix)

    probs, _, _ = L.fast_forward(seq, space, Pn)
    first_idx, _ = L27.pick_next(probs.tolist(), strategy, temp, None, None, rng)
    first = L._inv[first_idx]
    if first != D.TOOL_TOK:
        # 直接回答：不加约束，一直吐到 <EOS>
        out = []
        if first != D.EOS:
            out.append(first)
            seq.append(first)
            for _ in range(max_new - 1):
                probs, _, _ = L.fast_forward(seq, space, Pn)
                c, _ = L27.pick_next(probs.tolist(), strategy, temp, None, None, rng)
                w = L._inv[c]
                if w == D.EOS:
                    break
                out.append(w)
                seq.append(w)
        return {"type": "direct", "answer": out, "forced": 0, "choices": []}

    # 走到这里：模型第一步选了 <TOOL>，开始填 24 格
    seq.append(D.TOOL_TOK)
    call, forced, choices = [], 0, []
    tool = None
    for pos in range(N_POS):
        allowed = allowed_at(pos, tool, context)
        probs, _, _ = L.fast_forward(seq, space, Pn)
        pv = probs.tolist()
        if len(allowed) == 1:
            w = allowed[0]
            forced += 1
        else:
            mask = [0.0] * L.V
            for name in allowed:
                ci = L._idx[name]
                mask[ci] = pv[ci]
            s = sum(mask)
            mask = [x / s for x in mask]        # 在合法词里重新归一化
            ci, _ = L27.pick_next(mask, strategy, temp, None, None, rng)
            w = L._inv[ci]
            choices.append((pos, len(allowed), w, pv[L._idx[w]]))
        call.append(w)
        seq.append(w)
        if pos == 6:
            tool = w
        if pos == N_POS - 1:
            break
    json_tokens = call[:-1]                     # 最后一个是 <EOS>，不算进 JSON
    return {"type": "tool", "call": json_tokens, "raw": "".join(json_tokens),
            "forced": forced, "choices": choices, "tool": tool}


def gen_free(prefix, space, P, strategy="greedy", temp=1.0, seed=42, max_new=40):
    """不加任何约束的自由生成（对照组）"""
    return L.generate(prefix, space, P, max_new=max_new, strategy=strategy,
                      temp=temp, seed=seed)


if __name__ == "__main__":
    space = D.build_space()
    P = L.load_params(L.CKPT30) if os.path.exists(L.CKPT30) else L.make_params(warm=True)
    print("24 格语法表（以「查价格」为例）：")
    print("  %-4s %-26s %s" % ("格", "只准填", "选项数"))
    print("  " + "-" * 46)
    for pos, opts, n in grammar_table():
        mark = " ← 让模型选" if pos in CHOICE_POS else ""
        print("  %-4d %-26s %d%s" % (pos, opts, n, mark))
    print()
    print("合计 24 格：22 格被程序锁死，只有第 6 格（工具名）和第 19 格（参数值）让模型选。")
    print("再给第 19 格加「上下文过滤」：只准填当前问题里出现过的候选值，")
    print("比如问「苹果 还 有 吗」→ 候选只剩 苹果 → 第 19 格也被锁死，只剩工具名让模型选。")
    print()
    t0 = D.split_sessions("train")[1]["turns"][0]
    pref = D.encode_turn([], t0["q"])
    res = gen_constrained(pref, space, P, context=set(t0["q"]))
    print("例子：问「%s」（问题里出现了 土豆 → 第 19 格只准填 土豆）" % " ".join(t0["q"]))
    print("  约束解码：type=%s  raw=%s" % (res["type"], res.get("raw")))
    print("  被强制 %d 格；真正选了 %d 格：" % (res["forced"], len(res["choices"])))
    for pos, n, w, p in res["choices"]:
        print("    第 %2d 格（%d 选 1）→ %s（原始概率 %.4f）" % (pos, n, w, p))
    print("  json.loads 结果：%s" % D.parse_call(res["raw"]))
