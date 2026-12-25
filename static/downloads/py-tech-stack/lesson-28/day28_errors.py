# -*- coding: utf-8 -*-
"""
day28_errors.py —— 八个坑：会报错的、不报错但答歪的、口径错的

本课的坑分三类：
  A. 会直接抛异常的（好事，马上知道）：
     坑 4  问句里有词表外的词 → 直接查 idx[词] 报 KeyError
  B. 不报错、但悄悄答歪的（最坑）：
     坑 1  掩码写反：只对问题出题 → 模型只学会吐 <A>，一题都答不出
     坑 2  生成时忘了把新词接回前缀（断链）→ 同一个词吐 5 遍
     坑 3  推理时不判 <EOS> → 答完不停笔，继续往下乱接
     坑 4  词表外的词在 forward 里被静默跳过 → 模型当没看见
     坑 5  词表里没有 <EOS> → 训练样本里就没有「该停了」这一课
  C. 口径错（数字对、结论错）：
     坑 6  拿训练集当测试集 → 95.5% 的假象
     坑 7  把 PPL 低当成答得准 → 留出集 PPL 2.43，整句才 40%
     坑 8  用「词级重合 100%」当答对 → E02 多吐一个词，整句是错的

运行：python day28_errors.py
"""
import os

import day28_qa as Q
import day28_lm as L

HERE = os.path.dirname(os.path.abspath(__file__))
CKPT = os.path.join(HERE, "问答模型28.json")


def line(ch="=", n=76):
    print(ch * n)


pairs, words, idx, inv = Q.load_qa()
space = Q.build_space()
P = L.load_params(CKPT)
tr_pairs = Q.split_pairs("train")
te_pairs = Q.split_pairs("test")

# ============================================================
line()
print("坑 1：掩码写反 —— 只对「问题」出题，不对「答案」出题")
line()
print()
print("  正确做法（Q.samples）：目标从 <A> 后面开始，只猜答案词和 <EOS>。")
print("  写反的做法：目标只取问题那一段，模型学会的是「看到问题 → 继续写问题」。")
rows_bad = []
for p in tr_pairs:
    full = [Q.Q_TOK] + p["q"] + [Q.A_TOK] + p["a"] + [Q.EOS]
    for t in range(1, len(p["q"]) + 2):      # 只出到 <A> 为止：全是问题段的目标
        rows_bad.append((full[:t], idx[full[t]]))
print()
print("  写反版有 %d 道题，训练 15 轮：" % len(rows_bad))
Pbad, hist = L.train_qa(rows_bad, space, epochs=15, lr=0.05)
print("  实际最后损失：%.4f（看着降了很多，因为模型学会了「接着吐 <A>」）" % hist[-1])
r_bad_tr = L.answer_all(tr_pairs, space, Pbad)
r_bad_te = L.answer_all(te_pairs, space, Pbad)
print("  训练集整句命中：%d / 44；留出集：%d / 10"
      % (sum(r["exact"] for r in r_bad_tr), sum(r["exact"] for r in r_bad_te)))
print("  它答出来的东西长这样：")
for r in r_bad_te[:2]:
    print("    %s %s → %s" % (r["id"], "".join(r["q"]), " ".join(r["pred"][:10])))
print("  → 满屏都是 <A>：模型学会了「问题写完就写 <A>」，但从来没人教过它答案是什么。")
print("  教训：掩码掩错了，损失照样降、照样不报错，但模型学的是另一件事。")
print()

# ============================================================
line()
print("坑 2：生成时忘了把新词接回前缀（断链）")
line()
print()
print("  正确做法：每吐一个词，就 seq.append(w)，下一步带着它继续算。")
print("  写错版：不 append，每一轮都用同一个前缀重新猜 —— 于是每次都猜出同一个词。")
q0 = te_pairs[0]["q"]


def gen_no_append(q, max_new=5):
    seq = Q.encode_question(q)
    out = []
    for _ in range(max_new):
        probs, _, _ = L.forward(seq, space, P)
        c = max(range(L.V), key=lambda c: probs[c])
        w = inv[c]
        if w == Q.EOS:
            break
        out.append(w)                 # 忘了 seq.append(w)
    return out


print()
print("  断链版答「%s」：%s" % (" ".join(q0), " ".join(gen_no_append(q0))))
print("  正确版答「%s」：%s" % (" ".join(q0), " ".join(L.generate_answer(q0, space, P))))
print("  → 不报错，只是把第一个词复读了 5 遍。第 27 课的「自回归」在这里再踩一次。")
print()

# ============================================================
line()
print("坑 3：推理时不判 <EOS> —— 答完不停笔")
line()
print()
print("  正确做法：挑到 <EOS> 就 break。写错版：把 <EOS> 也当普通词接上去继续算。")


def gen_no_stop(q, max_new=10):
    seq = Q.encode_question(q)
    out = []
    for _ in range(max_new):
        probs, _, _ = L.forward(seq, space, P)
        c = max(range(L.V), key=lambda c: probs[c])
        w = inv[c]
        out.append(w)                 # 不判 <EOS>，直接接上去
        seq.append(w)
    return out


print()
for p in te_pairs[:2]:
    print("  答「%s」：%s" % ("".join(p["q"]), " ".join(gen_no_stop(p["q"]))))
print("  → 标准答案只有 5 个词，它吐了 10 个：<EOS> 后面又接了「退回 <EOS> 退回 退款」。")
print("  → 不报错，但整句命中全判错；也解释了为什么留出题 E02/E04 会「多吐一个词」。")
print()

# ============================================================
line()
print("坑 4：词表外的词 —— 直接查报 KeyError，forward 里却被静默跳过")
line()
print()
print("  ① 直接拿词去查编号表 idx：")
try:
    idx["发票"]
except Exception as e:
    print("     报错类型：%s" % type(e).__name__)
    print("     报错信息：%s" % e)
print()
print("  ② 但 forward 里写的是 `[space[w] for w in prefix if w in space]`：")
q_oov = ["退钱", "几天", "到账", "发票"]
ans_oov = L.generate_answer(q_oov, space, P)
ans_ok = L.generate_answer(["退钱", "几天", "到账"], space, P)
print("     问句带「发票」：%s" % " ".join(ans_oov))
print("     问句不带「发票」：%s" % " ".join(ans_ok))
print("     两次答案完全一样 —— 模型根本不知道你多问了「发票」两个字。")
print()
print("  → 不报错、不警告，词表外的词被当没看见。上线前必须检查「用户的话里有没有词表外的词」。")
print()

# ============================================================
line()
print("坑 5：词表里没有 <EOS> —— 训练时就没教过「该停了」")
line()
print()
idx_no_eos = {w: i for i, w in enumerate([w for w in words if w != Q.EOS])}
try:
    idx_no_eos[Q.EOS]
except Exception as e:
    print("  把 <EOS> 从词表里拿掉后再查 idx[Q.EOS]：%s: %s" % (type(e).__name__, e))
print("  后果：样本构造时 `idx[Q.EOS]` 直接炸；就算你跳过 EOS 不出题，")
print("        模型也从来没学过「答案写完要停」—— 推理时它会一直往下写（坑 3 那种）。")
print("  正确做法：词表必须有 <Q> <A> <EOS> 三个特殊符号，缺一不可。")
print()

# ============================================================
line()
print("坑 6：拿训练集当测试集 —— 95.5% 的假象")
line()
print()
r_tr = L.answer_all(tr_pairs, space, P)
r_te = L.answer_all(te_pairs, space, P)
print("  训练集 44 条：%d 条对 = %.1f%%" % (sum(r["exact"] for r in r_tr),
                                      100.0 * sum(r["exact"] for r in r_tr) / 44))
print("  留出集 10 条：%d 条对 = %.1f%%" % (sum(r["exact"] for r in r_te),
                                      100.0 * sum(r["exact"] for r in r_te) / 10))
print("  如果只拿训练集报喜：「我的客服助手准确率 95.5%！」—— 上线一测就露馅。")
print("  第 18 课（90% 测试集）、第 26 课（留一 70%）、第 27 课（留出集）都强调过：只看留出集。")
print()

# ============================================================
line()
print("坑 7：把 PPL 低当成答得准")
line()
print()
rows_tr = Q.samples(tr_pairs)
rows_te = Q.samples(te_pairs)
_, ppl_tr = L.eval_rows(rows_tr, space, P)
_, ppl_te = L.eval_rows(rows_te, space, P)
print("  训练集 PPL %.2f（整句命中 95.5%%）" % ppl_tr)
print("  留出集 PPL %.2f（整句命中 40.0%%）" % ppl_te)
print("  PPL 只看「每一步给正确词的概率」，整句要每个位置都对才命中；")
print("  而且 PPL 对短答案特别宽松：答对 4 个词里 3 个，PPL 依然很低，整句却是 0 分。")
print("  → 生成任务用 PPL 看训练进度，用「整句命中率」看交付质量，两把尺子不能互相替代。")
print()

# ============================================================
line()
print("坑 8：用「词级重合 100%」当答对")
line()
print()
for r in r_te:
    if r["id"] == "E02":
        print("  E02「%s」" % "".join(r["q"]))
        print("    标准：%s（%d 个词）" % (" ".join(r["gold"]), len(r["gold"])))
        print("    模型：%s（%d 个词）" % (" ".join(r["pred"]), len(r["pred"])))
        print("    词级重合：%d / %d = %.1f%%（按位置比前 4 个，全中）"
              % (r["hit"], r["n_gold"], 100.0 * r["hit"] / r["n_gold"]))
        print("    整句命中：错（多吐了一个「自提点」）")
print()
print("  → 词级重合会被「多吐词」骗出 100% 的假象；汇报时必须整句命中 + 词级重合一起报。")
print()
print("  总结：会报错的坑不可怕；本课真正危险的是 1/2/3/4/5 五个静默坑和 6/7/8 三个口径坑。")
