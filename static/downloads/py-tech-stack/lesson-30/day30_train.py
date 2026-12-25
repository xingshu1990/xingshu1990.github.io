# -*- coding: utf-8 -*-
"""
day30_train.py —— 第 30 课的正式训练：把「工具调用」教给 5923 个参数

两阶段（都在 day30_data.samples 的「工具调用填空题」上做）：
    第 1 阶段：从头训（warm=False），180 轮，lr 0.05，回答题重复 2 遍（ans_repeat=2）
    第 2 阶段：接着训 120 轮，lr 0.03，回答题重复 4 遍（ans_repeat=4）
    历史记法：last1（只带上一轮 —— 一轮工具记录 40 个 token，带 3 轮就 120 个）
    语料 18 段训练对话 = 42 轮（35 轮用工具 + 7 轮直接答）

为什么不用热启动（从第 29 课存档出发）？
    第 29 课的模型有个很强的惯性：「看到问题就背答案」。热启动后它总想直接开口，
    工具选择反而学得慢（对照实验见 day30_tune.py）。所以本课从头训 ——
    但词表、模板、block 结构、训练代码全部沿用第 26~29 课，没有推倒重来。

产物：工具模型30.json（163 出口 × 16 维，block 3152 + 词表头 2771 = 5923 参数）

运行：python day30_train.py   （约 4 分钟；打印损失曲线 + 训练/留出集指标）
"""
import math
import time

import day30_data as D
import day30_lm as L
import day30_agent as A

CHUNK = 30


def report(tag, space, P):
    tr, sm_tr = A.eval_split("train", space, P, constrained=True, history_mode="last1")
    te, sm_te = A.eval_split("test", space, P, constrained=True, history_mode="last1")
    print("  [%s] 训练 端到端 %d/%d（%.1f%%）工具 %d/%d ｜ 留出 端到端 %d/%d（%.1f%%）"
          " 模式 %d/%d 工具 %d/%d JSON %d/%d"
          % (tag, sm_tr["e2e_ok"], sm_tr["n_all"], sm_tr["e2e_rate"],
             sm_tr["tool_ok"], sm_tr["n_tool"],
             sm_te["e2e_ok"], sm_te["n_all"], sm_te["e2e_rate"],
             sm_te["mode_ok"], sm_te["n_all"], sm_te["tool_ok"], sm_te["n_tool"],
             sm_te["json_ok"], sm_te["n_tool"]))
    return sm_tr, sm_te, tr, te


def main():
    space = D.build_space()
    rows1 = D.samples(ans_repeat=2, hist="last1")
    rows2 = D.samples(ans_repeat=4, hist="last1")

    print("=" * 66)
    print("模型：出口 163（第 29 课 134 + 新词 29）｜参数 5923 = block 3152 + 词表头 2771")
    print("训练语料：18 段 / 42 轮（用工具 35 轮 + 直接答 7 轮）")
    print("第 1 阶段填空题：%d 道（ans_repeat=2）" % len(rows1))
    print("第 2 阶段填空题：%d 道（ans_repeat=4）" % len(rows2))
    print("=" * 66)

    t0 = time.time()
    P = L.make_params(warm=False)                  # 从头训：随机初始化
    loss0, ppl0 = L.eval_rows(rows1, space, P)
    print("随机初始化时：损失 %.4f  困惑度 %.2f（瞎猜 163 个词的 ln163 = %.4f）"
          % (loss0, ppl0, math.log(163)))
    print()
    print("第 1 阶段：lr 0.05，180 轮")
    for c in range(6):
        P, hist = L.train_rows(rows1, space, P, epochs=CHUNK, lr=0.05)
        ep = CHUNK * (c + 1)
        print("  第 %3d 轮  平均损失 %.4f  困惑度 %.2f  （累计 %.0f 秒）"
              % (ep, hist[-1], math.exp(hist[-1]), time.time() - t0), flush=True)
        if ep in (60, 120, 180):
            report("ep%d" % ep, space, P)
    print()
    print("第 2 阶段：lr 0.03，120 轮（回答题配比 4 倍）")
    for c in range(4):
        P, hist = L.train_rows(rows2, space, P, epochs=CHUNK, lr=0.03)
        ep = 180 + CHUNK * (c + 1)
        print("  第 %3d 轮  平均损失 %.4f  困惑度 %.2f  （累计 %.0f 秒）"
              % (ep, hist[-1], math.exp(hist[-1]), time.time() - t0), flush=True)
        if ep in (210, 240, 270, 300):
            report("ep%d" % ep, space, P)

    L.save_params(P, L.CKPT30)
    print()
    print("已保存：%s（%d 字节）" % (L.CKPT30, __import__("os").path.getsize(L.CKPT30)))
    print()
    print("=" * 66)
    print("最终模型（第 300 轮）逐轮明细")
    print("=" * 66)
    for split in ("train", "test"):
        recs, sm = A.eval_split(split, space, P, constrained=True, history_mode="last1")
        print("[%s] 共 %d 轮：模式对 %d/%d ｜ 工具对 %d/%d ｜ 参数对 %d/%d ｜ 端到端 %d/%d（%.1f%%）"
              % (split, sm["n_all"], sm["mode_ok"], sm["n_all"],
                 sm["tool_ok"], sm["n_tool"], sm["arg_ok"], sm["n_tool"],
                 sm["e2e_ok"], sm["n_all"], sm["e2e_rate"]))
        for r in recs:
            if not r["exact"]:
                print("    ✗ %s 第%d轮「%s」 模型：%s %s ｜ 答「%s」 ｜ 标准：「%s」"
                      % (r["sid"], r["turn"], " ".join(r["q"]), r["mode"],
                         r["raw"] or "", " ".join(r["answer"]), " ".join(r["gold_answer"])))


if __name__ == "__main__":
    main()
