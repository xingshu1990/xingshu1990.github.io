# -*- coding: utf-8 -*-
"""
day30_agent.py —— 第 30 课的「总调度」：把模型、办事单、跑腿部门串成一个会办事的助手

一轮对话的完整流程（run_turn）：

    用户问：土豆 多少钱
        │
        ├─ ① 拼前缀：history（前面几轮完整记录）+ <Q> 土豆 多少钱 <A>
        ├─ ② 模型决策：
        │       · 不用工具 → 直接吐回答，结束
        │       · 用工具   → 吐 <TOOL> {"tool":"查价格","args":{"商品":"土豆"}} <EOS>
        ├─ ③ 程序解析 + 校验 + 调本地函数（day30_tools.call_tool，永不抛异常）
        │       · 成功 → 拿到结果词 ["土豆","三斤","十元"]
        │       · 失败 → 走兜底回复，不再问模型（错误分支由程序兜底）
        ├─ ④ 把结果拼回上下文：... <TOOL> {JSON} <EOS> <RES> 土豆 三斤 十元 <EOS> <A>
        ├─ ⑤ 最终回答：工具结果直出（默认）/ 模型复述（对照实验）
        └─ ⑥ 把这一轮的完整记录（含 <TOOL> 和 <RES>）写回 history，给下一轮用

历史记法（history_mode）三种，用来做对照实验：
    full          <Q> 问 <A> <TOOL> {JSON} <EOS> <RES> 结果 <EOS> <A> 答 <EOS>
    last1         只带上一轮（一轮工具记录 41 个 token，带 3 轮前缀就 120+）← 本课默认
    answer_only   <Q> 问 <A> 答 <EOS>（把调工具的过程删掉，只留问答）
    no_history    []（不带历史）

运行：python day30_agent.py   （端到端跑 T01 三轮 + 留出集 E01 三轮，打印每轮明细）
"""
import json
import random

import numpy as np

import day27_lm as L27
import day30_constrained as C30
import day30_data as D
import day30_lm as L
import day30_tools as T

FALLBACK_TEXT = ["抱歉", "暂时", "查不到", "请", "核对", "商品", "或", "订单号"]


def prefix_for(history, q, history_mode="full"):
    """按历史记法拼前缀"""
    if history_mode == "no_history":
        return [D.Q_TOK] + list(q) + [D.A_TOK]
    if history_mode == "answer_only":
        fake = [{"q": t["q"], "tool": None, "a": t["a"]} for t in history]
        return D.encode_turn(fake, q)
    if history_mode == "full":
        return D.encode_turn(history, q)
    if history_mode == "last1":
        return D.encode_turn(history[-1:], q)
    raise ValueError("未知历史记法：%s" % history_mode)


def generate_grounded(prefix, allowed_words, space, P, strategy="greedy",
                      temp=1.0, seed=42, max_new=12):
    """
    接地生成（grounded decoding）：最终回答只准用 allowed_words 里的词（这里是工具结果里的词 + <EOS>）。
    每步把不在白名单里的词概率清零、重新归一化，再按贪心/温度挑。
    目的：小模型容易把「土豆」的结果念成「番茄」；把候选缩到 <RES> 里出现过的词，
          它就没法编造，只能照着结果念 —— 这是 RAG / 工具调用里防幻觉的常用护栏。
    """
    Pn = P if isinstance(P, dict) and isinstance(P.get("Wq"), np.ndarray) else L.to_np(P)
    allowed_idx = [L._idx[w] for w in allowed_words if w in L._idx]
    rng = random.Random(seed)
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, _ = L.fast_forward(seq, space, Pn)
        pv = probs.tolist()
        mask = [0.0] * L.V
        for ci in allowed_idx:
            mask[ci] = pv[ci]
        tot = sum(mask)
        if tot <= 0.0:
            break
        mask = [x / tot for x in mask]
        ci, _ = L27.pick_next(mask, strategy, temp, None, None, rng)
        w = L._inv[ci]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


def run_turn(history, q, space, P, constrained=True, strategy="greedy",
             temp=1.0, seed=42, history_mode="full", max_new=40,
             answer_mode="result"):
    """
    跑一轮，返回一条记录（字典）。记录里既有最终答案，也有中间每一步的痕迹。
    """
    prefix = prefix_for(history, q, history_mode)
    rec = {"q": list(q), "mode": None, "call_tokens": None, "raw": None,
           "json_ok": False, "obj": None, "tool_ok": False, "arg_ok": False,
           "exec_ok": False, "result": None, "answer": [], "fallback": False,
           "prefix_len": len(prefix), "second_prefix_len": 0}

    if constrained:
        dec = C30.gen_constrained(prefix, space, P, strategy=strategy,
                                  temp=temp, seed=seed, max_new=max_new,
                                  context=set(q))
    else:
        toks = C30.gen_free(prefix, space, P, strategy=strategy, temp=temp,
                            seed=seed, max_new=max_new)
        if toks and toks[0] == D.TOOL_TOK:
            dec = {"type": "tool", "call": toks[1:], "raw": "".join(toks[1:])}
        else:
            dec = {"type": "direct", "answer": toks}

    if dec["type"] == "direct":
        rec["mode"] = "direct"
        rec["answer"] = list(dec["answer"])
        return rec

    # ---------- 用工具 ----------
    rec["mode"] = "tool"
    rec["call_tokens"] = list(dec["call"])
    rec["raw"] = dec["raw"]

    # 第 1 道关：JSON 解析
    try:
        obj = json.loads(rec["raw"])
        rec["json_ok"] = True
        rec["obj"] = obj
    except json.JSONDecodeError as e:
        rec["json_error"] = "%s (line %d col %d)" % (e.msg, e.lineno, e.colno)

    if rec["json_ok"]:
        # 第 2 道关：校验工具名 / 参数名（和 call_tool 里同一套规则，这里先记下来）
        if isinstance(obj, dict) and isinstance(obj.get("tool"), str) and obj["tool"] in T.TOOLS:
            rec["tool_ok"] = True
            args = obj.get("args")
            key = D.SCHEMA[obj["tool"]][0]
            if isinstance(args, dict) and sorted(args.keys()) == [key]:
                rec["arg_ok"] = True

    # 第 3 道关：执行（call_tool 永不抛异常）
    res = T.call_tool(rec["raw"])
    rec["result"] = res
    rec["exec_ok"] = bool(res.get("ok"))

    if not res.get("ok"):
        # 兜底：程序直接给固定话术，不让模型在错误结果上自由发挥
        rec["fallback"] = True
        rec["answer"] = list(FALLBACK_TEXT)
        return rec

    # 第 4 步：把工具结果拼回上下文
    prefix2 = prefix + [D.TOOL_TOK] + rec["call_tokens"] + [D.EOS, D.RES_TOK] \
        + res["tokens"] + [D.EOS, D.A_TOK]
    rec["second_prefix_len"] = len(prefix2)

    # 最终回答有三种给法（answer_mode）：
    #   "result"   工具结果直出 —— 本课默认。工具已经把话说完整了，程序原样交给用户，最稳
    #   "grounded" 让模型复述，但只准用结果里出现过的词（接地约束）
    #   "free"     让模型自由复述（看它会不会漏字 / 念错）
    if answer_mode == "result":
        rec["answer"] = list(res["tokens"])
    elif answer_mode == "grounded":
        rec["model_answer"] = generate_grounded(prefix2, res["tokens"] + [D.EOS],
                                                space, P, strategy=strategy,
                                                temp=temp, seed=seed)
        rec["answer"] = list(rec["model_answer"])
    elif answer_mode == "free":
        rec["model_answer"] = L.generate(prefix2, space, P, max_new=12,
                                         strategy=strategy, temp=temp, seed=seed)
        rec["answer"] = list(rec["model_answer"])
    else:
        raise ValueError("未知 answer_mode：%s" % answer_mode)
    return rec


def run_session(session, space, P, constrained=True, strategy="greedy",
                temp=1.0, seed=42, history_mode="full", use_gold_history=True,
                answer_mode="result"):
    """
    跑完一段对话（多轮），返回每一轮的明细 + 汇总。
    use_gold_history=True：历史里放标准记录（隔离变量，只看模型能力）
    use_gold_history=False：历史里放模型自己刚产出的记录（真实上线，错误会滚雪球）
    """
    hist = []
    recs = []
    for i, turn in enumerate(session["turns"]):
        rec = run_turn(hist, turn["q"], space, P, constrained=constrained,
                       strategy=strategy, temp=temp, seed=seed + i,
                       history_mode=history_mode, answer_mode=answer_mode)
        rec["turn"] = i + 1
        rec["sid"] = session["id"]
        rec["gold_tool"] = turn["tool"]
        rec["gold_call"] = turn["call"]
        rec["gold_answer"] = list(turn["a"])
        rec["exact"] = D.exact_match(rec["answer"], turn["a"])
        recs.append(rec)

        # 写回历史
        if use_gold_history:
            hist.append(turn)
        else:
            if rec["mode"] == "tool" and rec["call_tokens"] is not None:
                obj = rec["obj"] if isinstance(rec["obj"], dict) else {}
                tool = obj.get("tool")
                args = obj.get("args") if isinstance(obj.get("args"), dict) else {}
                key = next(iter(args), "")
                val = args.get(key, "")
                res_tokens = rec["result"]["tokens"] if rec["exec_ok"] else []
                hist.append({"q": turn["q"], "tool": tool, "key": key, "val": val,
                             "call": rec["call_tokens"], "res": res_tokens,
                             "a": list(rec["answer"])})
            else:
                hist.append({"q": turn["q"], "tool": None, "call": None,
                             "res": None, "a": list(rec["answer"])})
    return recs


def summarize(recs):
    """把一段/多段对话的明细汇总成几个指标"""
    tool_turns = [r for r in recs if r["gold_tool"]]
    direct_turns = [r for r in recs if not r["gold_tool"]]
    n_tool = len(tool_turns)
    n_all = len(recs)
    out = {
        "n_all": n_all, "n_tool": n_tool, "n_direct": len(direct_turns),
        "e2e_ok": sum(r["exact"] for r in recs),
        "json_ok": sum(r["json_ok"] for r in tool_turns),
        "tool_ok": sum(r["tool_ok"] for r in tool_turns),
        "arg_ok": sum(r["arg_ok"] for r in tool_turns),
        "exec_ok": sum(r["exec_ok"] for r in tool_turns),
        "mode_ok": sum((r["mode"] == "tool") for r in tool_turns)
                   + sum((r["mode"] == "direct") for r in direct_turns),
        "direct_ok": sum(r["exact"] for r in direct_turns),
    }
    out["json_rate"] = 100.0 * out["json_ok"] / n_tool if n_tool else 0.0
    out["tool_rate"] = 100.0 * out["tool_ok"] / n_tool if n_tool else 0.0
    out["arg_rate"] = 100.0 * out["arg_ok"] / n_tool if n_tool else 0.0
    out["e2e_rate"] = 100.0 * out["e2e_ok"] / n_all if n_all else 0.0
    return out


def eval_split(split, space, P, **kw):
    sessions = D.split_sessions(split)
    recs = []
    for s in sessions:
        recs += run_session(s, space, P, **kw)
    return recs, summarize(recs)


def fmt_turn(r):
    """一行打印一轮的明细"""
    if r["mode"] == "direct":
        body = "直接答：「%s」" % " ".join(r["answer"])
    else:
        body = "调工具：%s → 结果 %s → 答「%s」" % (
            r["raw"], (r["result"] or {}).get("data") or (r["result"] or {}).get("error"),
            " ".join(r["answer"]))
    mark = "✓" if r["exact"] else "✗"
    return "%s 第%d轮 问「%s」 %s  %s" % (mark, r["turn"], " ".join(r["q"]), body,
                                        "" if r["exact"] else "（标准答案：%s）" % " ".join(r["gold_answer"]))


if __name__ == "__main__":
    import os
    space = D.build_space()
    P = L.load_params(L.CKPT30) if os.path.exists(L.CKPT30) else L.make_params(warm=True)
    print("=== 训练段 T02（库存三连问）===")
    s = D.split_sessions("train")[1]
    for r in run_session(s, space, P, history_mode="last1"):
        print("  " + fmt_turn(r))
    print()
    print("=== 留出段 E01（三轮库存追问）===")
    s = D.split_sessions("test")[0]
    for r in run_session(s, space, P, history_mode="last1"):
        print("  " + fmt_turn(r))
    print()
    for split in ("train", "test"):
        recs, sm = eval_split(split, space, P, history_mode="last1")
        print("%-5s 共 %d 轮：JSON 合法 %d/%d（%.1f%%）｜工具选对 %d/%d（%.1f%%）｜参数对 %d/%d（%.1f%%）｜端到端答对 %d/%d（%.1f%%）"
              % (split, sm["n_all"], sm["json_ok"], sm["n_tool"], sm["json_rate"],
                 sm["tool_ok"], sm["n_tool"], sm["tool_rate"],
                 sm["arg_ok"], sm["n_tool"], sm["arg_rate"],
                 sm["e2e_ok"], sm["n_all"], sm["e2e_rate"]))
