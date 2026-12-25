# -*- coding: utf-8 -*-
"""
day30_baseline.py —— 对照组：第 29 课的多轮模型，碰上「要查数据」的问题会怎样

第 29 课的模型只会「背答案」：
    问「番茄 多少钱 一斤」→ 背出「番茄 五元 一斤」
它没有查任何地方 —— 所以只要价目表一改，它说的就是错的。

本脚本做三件事：
  ① 让第 29 课模型（134 出口，不认新词）直接做第 30 课的留出题，看能对几道
  ② 看它遇到新词（鸡蛋 / 公司 / 乡下 / A1024）会怎样 —— 词表外的词被静默丢掉
  ③ 把「苹果」的价目表从 六元 改成 五元，再看两个模型谁答对：
        第 29 课模型：还是背「六元」
        第 30 课模型：调 查价格(苹果) → 读到新价目表 → 「五元」

运行：python day30_baseline.py
"""
import os

import day29_dialog as D29
import day29_lm as L29
import day29_context as C29
import day30_data as D
import day30_lm as L
import day30_agent as A

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    space29 = D29.build_space()
    P29 = L29.load_params(os.path.join(HERE, "多轮模型29.json"))
    _s, w29, i29, _inv29 = D29.load_dialog()
    idx29 = set(w29)

    print("=" * 64)
    print("① 第 29 课模型（134 出口）做第 30 课留出集：不认新词，也不会调工具")
    print("=" * 64)
    ok, total = 0, 0
    oov_q = 0
    for s in D.split_sessions("test"):
        hist = []
        for t, turn in enumerate(s["turns"]):
            total += 1
            q_raw = turn["q"]
            q_in = [w for w in q_raw if w in idx29]
            if len(q_in) < len(q_raw):
                oov_q += 1
            pred = L29.generate_answer(hist, q_in, space29, P29, max_new=12)
            gold = turn["a"]
            exact = (pred == gold)
            ok += exact
            note = ""
            if len(q_in) < len(q_raw):
                note = "（词表外被丢掉：%s）" % " ".join(w for w in q_raw if w not in idx29)
            print("  %s %s 第%d轮 问「%s」→ 答「%s」%s"
                  % ("✓" if exact else "✗", s["id"], t + 1, " ".join(q_raw),
                     " ".join(pred) if pred else "（空）", note))
            if not exact:
                print("      标准答案：「%s」" % " ".join(gold))
            hist.append(C29.Turn(q_in, pred))
    print()
    print("  合计：%d/%d 轮答对（%.1f%%）；含词表外词的轮次：%d/%d"
          % (ok, total, 100.0 * ok / total, oov_q, total))
    print()

    print("=" * 64)
    print("② 价目表改了：苹果从「六元」降到「五元」，谁还答得对？")
    print("=" * 64)
    old = list(D.PRICE["苹果"])
    D.PRICE["苹果"][1] = "五元"          # day30_tools 里的 PRICE 和这里是同一个字典
    try:
        space30 = D.build_space()
        P30 = L.load_params(L.CKPT30) if os.path.exists(L.CKPT30) else L.make_params(warm=True)
        q = D.toks("苹果/多少钱")
        pred29 = L29.generate_answer([], q, space29, P29, max_new=12)
        rec30 = A.run_turn([], q, space30, P30)
        print("  价目表：苹果 %s（原来是 六元）" % " ".join(D.PRICE["苹果"]))
        print("  第 29 课模型（背答案）：「%s」  %s"
              % (" ".join(pred29), "对" if pred29 == ["苹果", "五元", "一斤"] else "错 —— 它没去查，只是背了句旧台词"))
        print("  第 30 课模型（查工具）：「%s」  %s"
              % (" ".join(rec30["answer"]), "对" if rec30["answer"] == ["苹果", "五元", "一斤"] else "错"))
        print("    它开的办事单：%s" % rec30["raw"])
        print("    工具返回：%s" % rec30["result"]["data"])
    finally:
        D.PRICE["苹果"][:] = old
    print()
    print("=" * 64)
    print("③ 两个模型的分工：模型负责「决定查什么、怎么说」，程序负责「真的去查」")
    print("=" * 64)
    print("  第 29 课模型：参数量 5430，只会背 44+12 段对话里的话，数据一变就错。")
    print("  第 30 课模型：参数量 5923，多学了 29 个词和一套办事单写法，")
    print("               答案来自本地函数查出来的结果 —— 价目表改了，它跟着改。")


if __name__ == "__main__":
    main()
