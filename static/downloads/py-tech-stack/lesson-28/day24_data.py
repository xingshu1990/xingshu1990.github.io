# -*- coding: utf-8 -*-
"""
day24_data.py —— 第 24 课的公共底座（注意力的原料仓 + 四把工具）

第 23 课我们训练出了 103 个词、每个 16 个数的坐标（词向量）。
那一课结尾留了个遗憾，写在这里：

    「词向量 + 最近质心」准确率只有 70%（30 条训练 / 10 条测试），
    输给第 18 课的朴素贝叶斯（90%）。
    原因是「平均」把一句话压成了一个点，正负态度被平均掉了。

本课就来治这个「平均」。治法只有一个字：**加权**。
不再让每个词各占 1/n，而是让每个词自己报一个「我该占多少」。

本文件负责六件事：
  ① 载入词向量（直接复用第 23 课的训练函数，不重新发明）
  ② 分词与「词表外」过滤（第 16/21 课的老规矩）
  ③ 造一个「问题向量」q：把训练集里好评的词减掉差评的词
  ④ 打分：score = 词向量 · q（点积），这是注意力的心脏
  ⑤ softmax：把分数变成加起来等于 1 的权重
  ⑥ 三种池化：平均 / 加权 / 取最大，以及评估函数（留一法）

运行：python day24_data.py   （只做体检打印，不写文件）
"""
import math
from collections import Counter

import day18_data as D18          # 第 18 课：标注语料、训练/测试切分
import day21_data as D21          # 第 21 课：分词 tokenize21
import day23_data as D23          # 第 23 课：语料与余弦
import day23_train as T23         # 第 23 课：Skip-gram 训练

DIM = 16                          # 第 23 课定下的维度，本课不改
SQRT_DIM = math.sqrt(DIM)         # 4.0，缩放因子（后面专门讲为什么要除它）

_CACHE = {}


# ---------- 1. 载入词向量 ----------
def load_space():
    """
    返回 (space, vocab, cnt)
      space : {词: [16 个数]}      第 23 课训练出来的坐标
      vocab : [词...]              103 个词
      cnt   : {词: 出现次数}
    训练一次约 1.4 秒，所以缓存起来，一个脚本里只训一次。
    """
    if "space" in _CACHE:
        return _CACHE["space"]
    sents, vocab, cnt = D23.load()
    W_in = T23.train_sg(sents, verbose=False)[1]
    space = {w: W_in[i] for i, w in enumerate(vocab)}
    _CACHE["space"] = (space, vocab, cnt)
    return _CACHE["space"]


# ---------- 2. 分词 + 词表过滤 ----------
def tokens_of(text, space):
    """
    一句话 → 词表里有的词（按原顺序）。
    词表外的词会被**静默丢掉**：这不是 bug，是本课的常客（第 22、23 课都踩过）。
    """
    return [w for w in D21.tokenize21(text) if w in space]


def vecs_of(tokens, space):
    """[词...] → [[16 个数], ...]"""
    return [space[w] for w in tokens]


# ---------- 3. 造「问题向量」q ----------
def q_attitude(train_rows, space):
    """
    从训练集里造一个「态度方向」：
        q = 好评留言里所有词的平均向量  −  差评留言里所有词的平均向量

    为什么减一下就有方向？
      好评里的词（新鲜、满意、放心）整体偏向某个方向，
      差评里的词（压坏、退款、失望）整体偏向另一个方向，
      两个平均一相减，剩下的就是「从差评指向好评」这根箭头。
    拿别的词跟这根箭头做点积，投影越长，说明它越「像好评」。

    注意：只许用训练集算，绝不能碰测试集 —— 碰了就是作弊（数据泄漏）。
    """
    pos = [space[w] for r in train_rows if r[2] == "好评" for w in tokens_of(r[1], space)]
    neg = [space[w] for r in train_rows if r[2] == "差评" for w in tokens_of(r[1], space)]
    if not pos or not neg:
        return [0.0] * DIM
    mp = mean_vec(pos)
    mn = mean_vec(neg)
    return [a - b for a, b in zip(mp, mn)]


def mean_vec(vecs):
    """若干个向量按位平均。空列表返回 None（这个 None 后面会咬人）"""
    vecs = [v for v in vecs if v is not None]
    if not vecs:
        return None
    n = len(vecs)
    return [sum(v[i] for v in vecs) / n for i in range(len(vecs[0]))]


# ---------- 4. 打分：点积 ----------
def dot(a, b):
    """点积：对应位置相乘，再全部加起来。两个 16 维向量 → 一个数"""
    return sum(x * y for x, y in zip(a, b))


def score(v, q, scale=True):
    """
    一个词的「相关分」= 它的向量 与 问题向量 q 的点积。
    scale=True 时再除以 √DIM（=4.0），这就是 Transformer 论文里的
    「scaled dot-product」里的那个 scaled，理由见 day24_tune.py。
    """
    s = dot(v, q)
    return s / SQRT_DIM if scale else s


def norm(a):
    return math.sqrt(sum(x * x for x in a))


def cos(a, b):
    """余弦：只看方向不看长度。任一为零向量就返回 0.0（不报错，是个坑）"""
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return dot(a, b) / (na * nb)


# ---------- 5. softmax ----------
def softmax(scores, temp=1.0):
    """
    一串任意实数 → 一串 0~1 之间、加起来等于 1 的数。
    三步：① 每个数取 e 的次方（变成正数）② 全部加起来 ③ 各自除以总和

    两个工程细节，缺一个就出事：
      · 先减去最大值：exp(800) 会溢出报错，减去最大值后最大项变成 exp(0)=1，安全。
      · 减最大值**不改变结果**（分子分母同乘一个常数），这叫「平移不变」。
      · temp（温度）：先把分数除以 temp 再算。temp 小 → 差距被放大 → 权重更集中。
    """
    if not scores:
        return []
    m = max(scores)
    ex = [math.exp((s - m) / temp) for s in scores]
    total = sum(ex)
    return [e / total for e in ex]


# ---------- 6. 三种池化 ----------
def pool(tokens, space, q=None, temp=1.0, mode="attn", scale=True):
    """
    把一句话里的若干个词向量，合成一个句向量。

    mode="mean"：平均。每个词固定占 1/n，不管重不重要 —— 第 23 课的做法。
    mode="attn"：加权。权重 = softmax(分数)，重要的词多占。
    mode="max" ：逐位取最大值。谁在某一位上最突出就留谁 —— 对照组。
    """
    vecs = vecs_of(tokens, space)
    if not vecs:
        return None
    if mode == "mean":
        return mean_vec(vecs)
    if mode == "max":
        return [max(v[i] for v in vecs) for i in range(DIM)]
    if mode == "attn":
        ws = softmax([score(v, q, scale) for v in vecs], temp)
        return [sum(w * v[i] for w, v in zip(ws, vecs)) for i in range(DIM)]
    raise ValueError("mode 只能是 mean / attn / max，收到：" + str(mode))


def weights_of(text, space, q, temp=1.0, scale=True):
    """返回 (词列表, 权重列表)，用来画「注意力权重表」。空句返回 ([], [])"""
    toks = tokens_of(text, space)
    if not toks:
        return [], []
    return toks, softmax([score(v, q, scale) for v in vecs_of(toks, space)], temp)


# ---------- 7. 评估 ----------
def rows():
    """40 条标注留言 [(编号, 留言, 标签), ...]"""
    return D18.load_corpus()


def split(rs=None):
    """第 18 课的老切法：30 训练 / 10 测试，种子固定"""
    return D18.split_data(rs or rows())


def evaluate(train_rows, test_rows, mode="mean", temp=1.0, scale=True):
    """
    训练集算两个「类别中心」，测试集逐条判。
    返回 (判对数, 判错明细[(编号, 真实, 判成)])
    """
    space = load_space()[0]
    q = q_attitude(train_rows, space) if mode == "attn" else None
    cent = {}
    for label in ("好评", "差评"):
        vs = [pool(tokens_of(r[1], space), space, q, temp, mode, scale)
              for r in train_rows if r[2] == label]
        cent[label] = mean_vec(vs)
    ok, bad = 0, []
    for num, text, label in test_rows:
        v = pool(tokens_of(text, space), space, q, temp, mode, scale)
        if v is None:
            pred = "好评"          # 一个词都没认出来，只能瞎猜一个
        else:
            pred = max(cent, key=lambda k: cos(v, cent[k]))
        ok += pred == label
        if pred != label:
            bad.append((num, label, pred))
    return ok, bad


def loo(mode="mean", temp=1.0, scale=True):
    """
    留一法：40 条里每次留 1 条当测试、其余 39 条当训练，轮 40 次。
    好处：测试集从 10 条变成 40 次单条，准确率粒度从 10% 细到 2.5%。
    坏处：跑 40 遍，慢一点（但向量已经训好，不重新训练）。
    """
    rs = rows()
    ok = 0
    for i, r in enumerate(rs):
        tr = [x for j, x in enumerate(rs) if j != i]
        ok += evaluate(tr, [r], mode, temp, scale)[0]
    return ok


# ---------- 8. 体检 ----------
if __name__ == "__main__":
    space, vocab, cnt = load_space()
    rs = rows()
    tr, te = split(rs)
    print("词向量：%d 个词 × %d 维（第 23 课 Skip-gram 训练结果）"
          % (len(space), len(space[vocab[0]])))
    print("标注语料：%d 条（训练 %d / 测试 %d）" % (len(rs), len(tr), len(te)))
    print()
    q = q_attitude(tr, space)
    print("问题向量 q：范数 %.4f，前 4 个数 %s"
          % (norm(q), ["%.4f" % x for x in q[:4]]))
    print()
    print("softmax 体检：")
    print("  softmax([0, 0, 0])      = %s" % ["%.4f" % x for x in softmax([0, 0, 0])])
    print("  softmax([1, 2, 3])      = %s" % ["%.4f" % x for x in softmax([1, 2, 3])])
    print("  softmax([101,102,103])  = %s  ← 整体平移，结果不变"
          % ["%.4f" % x for x in softmax([101, 102, 103])])
    print("  softmax([1,2,3], 0.25)  = %s  ← 温度调低，差距放大"
          % ["%.4f" % x for x in softmax([1, 2, 3], 0.25)])
    print("  softmax([1,2,3], 4.0)   = %s  ← 温度调高，趋向平均"
          % ["%.4f" % x for x in softmax([1, 2, 3], 4.0)])
    print()
    print("三种池化在 025 那条上的句向量前 3 位：")
    t025 = "包装结实，苹果一个没压坏，放心"
    toks = tokens_of(t025, space)
    print("  分词后能用的词：%s（「放心」不在 103 词表里，被丢掉）" % " / ".join(toks))
    for m in ("mean", "attn", "max"):
        v = pool(toks, space, q, 1.0, m)
        print("  %-5s → %s" % (m, ["%.4f" % x for x in v[:3]]))
    print()
    print("三种池化的准确率（留一法 40 条）：")
    for m in ("mean", "attn", "max"):
        ok = loo(m, 1.0)
        print("  %-5s %d / 40 = %.1f%%" % (m, ok, 100 * ok / 40))
