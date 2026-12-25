# -*- coding: utf-8 -*-
"""
day29_context.py —— 第 29 课的工具箱：历史怎么存、怎么拼、太长怎么砍

「上下文管理」听着玄，其实就是三个动作：
  ① 存：把每一轮的（问题, 答案）按顺序放进一个列表 history
  ② 拼：喂模型前，把 history 里每一轮按 <Q> 问 <A> 答 <EOS> 拼成前缀
  ③ 砍：history 太长时，按某种规则丢掉一部分（只丢整轮，不能拦腰砍）

本文件提供：
  - count_turn_tokens / count_history_tokens / count_context_tokens：数 token 数
  - manage_history(history, policy, n, budget)：六种历史管理策略
      full            全留
      last1 / last2   只留最近 1 / 2 轮
      questions_only  只留问题、答案清空（模板会变样，对照用）
      budget          按 token 预算丢最旧的整轮，直到装得下
  - make_long_history()：造一段 8 轮的长对话，专门用来看「历史膨胀」和「截断」
  - cut_mid_turn(turns, keep_tokens)：错误示范 —— 按 token 硬切，会把一轮拦腰砍断

运行：python day29_context.py   （打印策略演示）
"""
from collections import namedtuple

import day29_dialog as D

# 一轮对话 = 问题词 + 答案词 + 3 个特殊符号（<Q> <A> <EOS>）
# 当前这一问的开销 = 问题词 + 2 个特殊符号（<Q> <A>）
Turn = namedtuple("Turn", ["q", "a"])


def count_turn_tokens(turn):
    """一轮（问 + 答 + 3 个分隔符）占多少个 token"""
    return len(turn.q) + len(turn.a) + 3


def count_history_tokens(history):
    """整段历史占多少个 token"""
    return sum(count_turn_tokens(t) for t in history)


def count_context_tokens(history, q):
    """喂给模型的整条前缀有多少 token = 历史 + 当前问题 + <Q> <A>"""
    return count_history_tokens(history) + len(q) + 2


def manage_history(history, policy="full", n=None, budget=None):
    """
    输入历史（Turn 列表），输出「真正要拼进前缀」的那部分。
    返回一个新的列表，不改原历史（原历史是用户的对话记录，不能弄丢）。
    """
    history = list(history)
    if policy == "full":
        return history
    if policy == "no_history":
        return []
    if policy == "last":
        k = 1 if n is None else n
        return history[-k:] if k > 0 else []
    if policy == "questions_only":
        # 只留问题、答案留空：模板会变成 <Q> 问 <A> <EOS>，训练时从没见过
        return [Turn(t.q, []) for t in history]
    if policy == "budget":
        if budget is None:
            return history
        kept = list(history)
        # 从最旧的一轮开始丢，一次丢一整轮，直到历史 token 数 ≤ budget
        while kept and count_history_tokens(kept) > budget:
            kept.pop(0)
        return kept
    raise ValueError("未知策略：%s" % policy)


def make_long_history():
    """
    造一段 8 轮的长对话（词都来自词表），用来看「越聊越长」：
      番茄多少钱一斤 → 那土豆呢 → 那苹果呢 → 要运费吗 → 满减活动有吗
      → 怎么取消订单 → 那改地址呢 → 自提点在哪
    """
    raw = [
        ("番茄/多少钱/一斤", "番茄/五元/一斤"),
        ("那/土豆/呢", "土豆/三斤/十元"),
        ("那/苹果/呢", "苹果/六元/一斤"),
        ("要/运费/吗", "满/三十/免/运费"),
        ("满减/活动/有/吗", "满/三十/减/五元"),
        ("怎么/取消/订单", "截单/前/可以/取消"),
        ("那/改/地址/呢", "截单/前/可以/改/地址"),
        ("自提点/在/哪", "小区/东门/超市/门口"),
    ]
    return [Turn(D.toks(q), D.toks(a)) for q, a in raw]


def cut_mid_turn(turns, keep_tokens):
    """
    【错误示范】把拼好的 token 串从左边硬切，只留最后 keep_tokens 个。
    这样会把某一轮拦腰砍断：可能剩下半句 <A> 答案 或 半个问题，模板就坏了。
    正确做法是 manage_history(policy="budget") —— 一次丢一整轮。
    """
    flat = D.flatten_turns(turns)
    return flat[-keep_tokens:] if keep_tokens < len(flat) else flat


if __name__ == "__main__":
    h = make_long_history()
    print("长对话 8 轮，每轮 token 数：")
    for i, t in enumerate(h, 1):
        print("  第 %d 轮  %-14s → %-16s %d token"
              % (i, "".join(t.q), "".join(t.a), count_turn_tokens(t)))
    print("历史合计：%d token；再问一句「那 退款 呢」（4 词）整条前缀 %d token"
          % (count_history_tokens(h), count_context_tokens(h, ["那", "退款", "呢"])))
    print()
    print("策略对照（当前问题「那 退款 呢」，4 词）：")
    print("  %-16s %-10s %-8s %s" % ("策略", "留下轮数", "历史token", "拼出来的前缀（截前 60 字）"))
    print("  " + "-" * 78)
    for name, kw in (("full", dict(policy="full")),
                     ("last1", dict(policy="last", n=1)),
                     ("last2", dict(policy="last", n=2)),
                     ("budget=16", dict(policy="budget", budget=16)),
                     ("budget=32", dict(policy="budget", budget=32)),
                     ("questions_only", dict(policy="questions_only"))):
        kept = manage_history(h, **kw)
        pref = D.encode_turn(kept, ["那", "退款", "呢"])
        print("  %-16s %-10d %-8d %s"
              % (name, len(kept), count_history_tokens(kept), " ".join(pref)[:60]))
    print()
    print("错误示范：把 8 轮拼好的 token 硬切只剩 12 个 →")
    print("  %s" % " ".join(cut_mid_turn(h, 12)))
    print("  看开头：既不是 <Q> 也不是完整的一轮，模型从没见过这种开头。")
