# -*- coding: utf-8 -*-
"""
day29_errors.py —— 八个坑：串台、拦腰截断、丢答案、错滚雪球、OOV、口径、长历史、缺分隔符

本课的坑分三类：
  A. 会直接抛异常的（好事，马上知道）：
     坑 5  直接查词表 idx["西瓜"] → KeyError
     坑 8  传了不认识的策略名 → ValueError
  B. 不报错、但悄悄答歪的（最坑）：
     坑 1  换会话忘了清空 history → 上一位顾客的话题串到下一位
     坑 2  按 token 硬切历史 → 把某一轮拦腰砍断，模板坏了
     坑 3  只留问题不留答案（questions_only）→ 追问全错
     坑 4  把模型自己答错的答案写回 history → 错会滚雪球
     坑 5  词表外的词在 forward 里被静默跳过 → 模型当没看见
     坑 7  历史不是越长越好 → 19 token 历史把会答的单轮题带歪
     坑 8  轮与轮之间忘了 <EOS> → 模板跟训练时不一样，模型懵
  C. 口径错（数字对、结论错）：
     坑 6  拿逐轮命中报喜（66.7%），整段命中只有 25%

运行：python day29_errors.py   （约 10 秒）
"""
import os

import day29_dialog as D
import day29_context as C
import day29_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT29 = os.path.join(HERE, "多轮模型29.json")


def line(ch="=", n=78):
    print(ch * n)


sessions, words, idx, inv = D.load_dialog()
space = D.build_space()
P = L.load_params(CKPT29)
te = D.split_sessions("test")
tr = D.split_sessions("train")


def gen_prefix(seq, max_new=12):
    """按给定 token 前缀贪心生成（用来喂「故意弄坏」的模板）"""
    seq = list(seq)
    out = []
    for _ in range(max_new):
        probs, _, _ = L.forward(seq, space, P)
        c = max(range(L.V), key=lambda i: probs[i])
        w = inv[c]
        if w == D.EOS:
            break
        out.append(w)
        seq.append(w)
    return out


# ============================================================
line()
print("坑 1：换会话忘了清空 history —— 上一位顾客的话题串台")
line()
print()
q_apple = D.toks("那/苹果/呢")
h_price = [C.Turn(D.toks("苹果/价格"), D.toks("苹果/六元/一斤"))]
h_damage = [C.Turn(D.toks("蔬菜/发霉/了"), D.toks("拍照/发给/团长/理赔"))]
h_store = [C.Turn(D.toks("能/放/几天"), D.toks("放/冰箱/两天/内/吃完"))]
for name, hist in (("不带历史（新会话该有的样子）", []),
                   ("带着上一位的价格话题", h_price),
                   ("带着上一位的坏果话题", h_damage),
                   ("带着上一位的保存话题", h_store)):
    ans = L.generate_answer(hist, q_apple, space, P)
    print("  %-26s + 「%s」 → %s" % (name, " ".join(q_apple), " ".join(ans) if ans else "（空）"))
print()
print("  同一句「那苹果呢」，带着不同历史会答出不同东西 —— 这就是串台。")
print("  上线做法：一个用户/一个会话一个 history，新会话必须 history = []。")
print()

# ============================================================
line()
print("坑 2：按 token 硬切历史 —— 把某一轮拦腰砍断")
line()
print()
long_h = C.make_long_history()
good_h = C.manage_history(long_h, policy="budget", budget=16)
bad_prefix = C.cut_mid_turn(long_h, 12) + [D.Q_TOK] + D.toks("那/退款/呢") + [D.A_TOK]
good_prefix = D.encode_turn(good_h, D.toks("那/退款/呢"))
print("  正确做法（budget=16，一次丢一整轮）：")
print("    前缀：%s" % " ".join(good_prefix))
print("    回答：%s" % " ".join(gen_prefix(good_prefix)))
print()
print("  错误做法（cut_mid_turn 硬切只剩 12 token）：")
print("    前缀：%s" % " ".join(bad_prefix))
print("    回答：%s" % " ".join(gen_prefix(bad_prefix)))
print()
print("  硬切后开头是「地址 <EOS>」，既不是 <Q> 也不是完整一轮，模型从没见过这种模板。")
print()

# ============================================================
line()
print("坑 3：只留问题不留答案（questions_only）—— 追问全错")
line()
print()
ev_q = L.eval_sessions(te, space, P, policy="questions_only")
print("  留出集逐轮 %d/%d，追问 %d/%d（正常 full 是 8/12、追问 4/8）"
      % (ev_q["turn_ok"], ev_q["turn_total"], ev_q["follow_ok"], ev_q["follow_total"]))
h1 = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
print("  拼出来的前缀长这样：%s" % " ".join(D.encode_turn(C.manage_history(h1, policy="questions_only"), D.toks("那/土豆/呢"))))
print("  多了 <A> <EOS> 这种「空答案」，训练时从没见过 → 模型直接懵。")
print()

# ============================================================
line()
print("坑 4：把模型自己答错的答案写回 history —— 错会滚雪球")
line()
print()
s = te[1]   # E02：第 1 轮对，第 2 轮 gold 拍照 理赔
h_ok = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
        C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
h_bad = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
         C.Turn(s["turns"][1]["q"], D.toks("六元/一斤"))]   # 人为把第 2 轮答错成价格
q3 = s["turns"][2]["q"]
a_ok = L.generate_answer(h_ok, q3, space, P)
a_bad = L.generate_answer(h_bad, q3, space, P)
print("  E02 第 3 轮问题：%s" % " ".join(q3))
print("  历史里放正确答案（拍照 理赔） → 模型答：%s（%s）"
      % (" ".join(a_ok), "对" if a_ok == s["turns"][2]["a"] else "错"))
print("  历史里放错误答案（六元 一斤） → 模型答：%s（%s）"
      % (" ".join(a_bad), "对" if a_bad == s["turns"][2]["a"] else "错"))
print("  上一轮答错会被写进历史，下一轮拿着错前提继续答 —— 所以真实系统要能「纠错/重答」。")
print()

# ============================================================
line()
print("坑 5：词表外的词 —— 直接查报 KeyError，forward 里却被静默跳过")
line()
print()
try:
    idx["西瓜"]
except Exception as e:
    print("  直接查 idx['西瓜']：%s: %s" % (type(e).__name__, e))
print()
h_price = [C.Turn(D.toks("番茄/多少钱/一斤"), D.toks("番茄/五元/一斤"))]
q_ok = D.toks("那/苹果/呢")
q_oov = D.toks("那/西瓜/呢")
a_ok = L.generate_answer(h_price, q_ok, space, P)
a_oov = L.generate_answer(h_price, q_oov, space, P)
print("  带历史问「%s」 → %s" % (" ".join(q_ok), " ".join(a_ok)))
print("  带历史问「%s」 → %s" % (" ".join(q_oov), " ".join(a_oov)))
print("  不报错、不警告：forward 里 `if w in space` 把「西瓜」当没看见。")
print("  上线前必须做 OOV 检查：用户的话里有没有词表外的词？有就兜底话术/转人工。")
print()

# ============================================================
line()
print("坑 6：拿逐轮命中报喜 —— 逐轮 66.7%，整段只有 25%")
line()
print()
ev = L.eval_sessions(te, space, P, policy="full")
print("  逐轮命中：%d/%d = %.1f%%" % (ev["turn_ok"], ev["turn_total"], ev["turn_acc"]))
print("  整段命中：%d/%d = %.1f%%（一段 3 轮全对才算 1 段）"
      % (ev["session_ok"], ev["session_total"], ev["session_acc"]))
print("  训练集逐轮 %.1f%% vs 留出集逐轮 %.1f%% —— 训练集数字不能对外报。"
      % (L.eval_sessions(tr, space, P)["turn_acc"], ev["turn_acc"]))
print()

# ============================================================
line()
print("坑 7：历史不是越长越好 —— 长历史把会答的单轮题带歪")
line()
print()
for s in te:
    if s["id"] == "E04":
        q3 = s["turns"][2]["q"]
        gold = s["turns"][2]["a"]
        h_full = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
                  C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
        a_full = L.generate_answer(h_full, q3, space, P)
        a_none = L.generate_answer([], q3, space, P)
        print("  E04 第 3 轮「%s」，标准答案：%s" % (" ".join(q3), " ".join(gold)))
        print("    不带历史（前缀 %d token）：%s（%s）"
              % (C.count_context_tokens([], q3), " ".join(a_none), "对" if a_none == gold else "错"))
        print("    带 2 轮历史（前缀 %d token）：%s（%s）"
              % (C.count_context_tokens(h_full, q3), " ".join(a_full), "对" if a_full == gold else "错"))
print("  这道题本来就是第 28 课的单轮题，模型会答；塞进 19 token 历史反而答成乱码。")
print("  原因：前缀太长，注意力被摊薄（第 24 课「加权被平均」的同类现象）。")
print()

# ============================================================
line()
print("坑 8：轮与轮之间忘了 <EOS> —— 模板和训练时不一样")
line()
print()
s = te[1]
h2 = [C.Turn(s["turns"][0]["q"], s["turns"][0]["a"]),
      C.Turn(s["turns"][1]["q"], s["turns"][1]["a"])]
q3 = s["turns"][2]["q"]
good_pref = D.encode_turn(h2, q3)
bad_pref = []
for t in h2:
    bad_pref += [D.Q_TOK] + list(t.q) + [D.A_TOK] + list(t.a)      # 故意不加 <EOS>
bad_pref += [D.Q_TOK] + list(q3) + [D.A_TOK]
print("  正确前缀：%s" % " ".join(good_pref))
print("  回答：%s" % " ".join(gen_prefix(good_pref)))
print()
print("  漏 <EOS> 的前缀：%s" % " ".join(bad_pref))
print("  回答：%s" % " ".join(gen_prefix(bad_pref)))
print()
print("  每一轮都必须用 <EOS> 收尾，模板必须和训练时逐字符一致（第 28 课「模板一致性」的延续）。")
print()
try:
    C.manage_history(h2, policy="last3")
except Exception as e:
    print("  附：策略名写错（policy='last3'）会直接报错：%s: %s" % (type(e).__name__, e))
print("  会报错的坑不可怕；真正危险的是 1/2/3/4/5/7/8 这些静默坑和 6 号口径坑。")
