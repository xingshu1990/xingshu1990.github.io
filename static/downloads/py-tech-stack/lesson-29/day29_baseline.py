# -*- coding: utf-8 -*-
"""
day29_baseline.py —— 先看「第 28 课单轮模型」碰上多轮对话会怎样

它有三个硬伤：
  ① 词表里没有「那」「呢」→ 追问句一进来就被静默丢掉两个字
  ② 训练时只见过 <Q> 问 <A> 答 <EOS>，没见过「前面还有几轮」的长模板
  ③ 没有 history 这个东西，上一句说完就忘

本脚本拿第 28 课存档 问答模型28.json 直接去跑第 29 课的留出对话，
看它「带历史」和「不带历史」各对几轮，并把它看到的词打印出来。

运行：python day29_baseline.py
"""
import os

import day28_qa as Q28
import day28_lm as L28
import day29_dialog as D
import day29_context as C

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT28 = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space28 = Q28.build_space()
P28 = L28.load_params(CKPT28)
_p28, w28, idx28, inv28 = Q28.load_qa()
te = D.split_sessions("test")

# ============================================================
line()
print("一、词表对不上：第 28 课 132 个词，没有「那」「呢」")
line()
print()
new_missing = [w for w in D.NEW_WORDS if w not in idx28]
print("  第 28 课词表 %d 个；第 29 课新增的 %s 里，缺失：%s" % (len(w28), D.NEW_WORDS, new_missing))
follow = [r for r in D.session_turns(te) if r["turn"] >= 2]
oov_turns = [r for r in follow if any(w not in idx28 for w in r["q"])]
print("  留出对话的追问 %d 轮里，含词表外词的：%d 轮" % (len(follow), len(oov_turns)))
print("  例：%s → 第 28 课模型真正看到的只有 %s"
      % (" ".join(D.toks("那/苹果/呢")),
         [w for w in D.toks("那/苹果/呢") if w in space28]))
print()


# ============================================================
# 用第 28 课的模型跑任意前缀（它的 forward 只认 132 个出口）
# ============================================================
def generate28(prefix, max_new=10):
    """按第 28 课的 forward 贪心生成；词表外词会在 forward 里被静默跳过"""
    seq = list(prefix)
    out = []
    for _ in range(max_new):
        probs, _, _ = L28.forward(seq, space28, P28)
        c = max(range(len(probs)), key=lambda i: probs[i])
        w = inv28[c]
        if w == Q28.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


def eval28(policy="full"):
    ok, total, rows = 0, 0, []
    for s in te:
        hist = []
        for t, turn in enumerate(s["turns"], 1):
            kept = C.manage_history(hist, policy=policy)
            pref = D.encode_turn(kept, turn["q"])
            pred = generate28(pref)
            good = (pred == turn["a"])
            ok += good
            total += 1
            rows.append(dict(sid=s["id"], turn=t, q=turn["q"], gold=turn["a"],
                             pred=pred, exact=good, seen=[w for w in pref if w in space28]))
            hist.append(C.Turn(turn["q"], turn["a"]))
    return ok, total, rows


# ============================================================
line()
print("二、直接拿第 28 课模型跑留出对话（带历史 vs 不带历史）")
line()
print()
ok_full, tot_full, rows_full = eval28("full")
ok_none, tot_none, _ = eval28("no_history")
print("  第 28 课模型 + 带历史模板：%d / %d 轮答对 = %.1f%%"
      % (ok_full, tot_full, 100.0 * ok_full / tot_full))
print("  第 28 课模型 + 不带历史  ：%d / %d 轮答对 = %.1f%%"
      % (ok_none, tot_none, 100.0 * ok_none / tot_none))
print()
print("  逐轮看「带历史」的结果（标准答案 vs 它答的）：")
for r in rows_full:
    ans = " ".join(r["pred"]) if r["pred"] else "（空）"
    print("    %s 第%d轮 %-12s 标准：%-20s 第28课模型：%s"
          % (r["sid"], r["turn"], "".join(r["q"]), " ".join(r["gold"]), ans))
print()
print("  它「看到」的前缀（词表外的字被丢掉）：")
for r in rows_full:
    if r["sid"] == "E01" and r["turn"] == 2:
        print("    原始前缀：%s" % " ".join(D.encode_turn([C.Turn(D.toks("土豆/多少钱"), D.toks("土豆/三斤/十元"))], D.toks("那/苹果/呢"))))
        print("    实际看到：%s" % " ".join(r["seen"]))
print()
first_ok = sum(1 for r in rows_full if r["turn"] == 1 and r["exact"])
first_tot = sum(1 for r in rows_full if r["turn"] == 1)
print("  读法：第 28 课模型答单轮题还行（第 1 轮 %d/%d），一到追问就露馅 ——"
      % (first_ok, first_tot))
print("  它既看不见「那」「呢」，也没学过「前面还有几轮」的模板，更没有地方存上一句。")
print("  这就是第 29 课要补的三件事：扩词表、多轮模板、history 管理。")
