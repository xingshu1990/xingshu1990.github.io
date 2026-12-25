# -*- coding: utf-8 -*-
"""
day23_data.py —— 第 23 课的公共底座（「用邻居猜词」的原料仓）

第 22 课我们做完了一件事：把 103 维的共现向量压到 50 维，检索照样能用。
但有个硬伤没治：**词表还是那 103 个词**。
「贵」这个字在 81 条留言里一次都没出现，所以它连一个格子都没有，
降维、向量库、余弦，全都救不了它。

本课换一条路：不再「数邻居」，改成「猜邻居」。
猜的过程会自动给每个词长出一套坐标，词表外的新词也能靠上下文挤进来。

本文件负责五件事：
  ① 语料与词表（81 条留言 / 103 个词，直接复用第 21、22 课）
  ② 训练样本：窗口里「中心词 → 上下文词」的所有配对
  ③ 负采样表：按 词频^0.75 抽「假邻居」，这是 word2vec 能跑起来的关键
  ④ 50 维共现向量（第 22 课的随机投影，留作对照组）
  ⑤ 三把尺子：余弦 / Top-K 近义词 / 类比算式

运行：python day23_data.py   （只做体检打印，不写任何文件）
"""
import math
import os
import random
from collections import Counter

import day21_data as D21          # 第 21 课：分词 + 共现矩阵
import day22_data as D            # 第 22 课：余弦、Top-K、单位化
import day22_proj as P            # 第 22 课：随机投影 103 → 50

HERE = os.path.dirname(os.path.abspath(__file__))

WINDOW = 2                        # 左右各看 2 个词，共 4 个邻居
SEED = 20261213                   # 固定种子：你跑出来的数字和我写的一样
K_NEG = 3                         # 每个正样本配 3 个假邻居

# ---------- 1. 12 组同义词：用来量「学得像不像」 ----------
SYNONYM_GROUPS = [
    ("番茄", "西红柿"), ("土豆", "马铃薯"), ("送货", "配送"), ("退款", "退钱"),
    ("便宜", "实惠"), ("缺货", "没货"), ("坏果", "烂果"), ("自提点", "取货点"),
    ("团长", "群主"), ("压坏", "挤坏"), ("提前", "提早"), ("发霉", "长毛"),
]

# ---------- 2. 8 道类比题：(a, b, c, 标准答案) 意思是 a - b + c ≈ ? ----------
# 前 3 题是「关系真的在语料里」的题，后 5 题是「关系不在语料里」的题。
ANALOGIES = [
    ("到货", "配送", "退款", "到账"),      # 动作 → 结果：送货到货 / 退款到账
    ("团长", "群主", "送货", "配送"),      # 同义替换：团长=群主，送货也该换成同义词
    ("退款", "坏果", "补发", "缺货"),      # 因果：坏果→退款，缺货→补发
    ("很甜", "番茄", "很面", "土豆"),      # 属性搭配：甜的是番茄，面的是土豆
    ("新鲜", "番茄", "发霉", "土豆"),      # 同类结构，但语料里没有平行句 → 应该算不出
    ("压坏", "苹果", "烂了", "番茄"),      # 同上
    ("退款", "坏果", "理赔", "烂果"),      # 「坏果→退款」换一种说法
    ("到货", "送货", "到账", "退款"),      # 把方向反过来说
]


# ---------- 3. 语料 ----------
def load():
    """
    返回 (sents, vocab, cnt)
      sents : [(编号, [词...]), ...]   81 条留言的分词结果
      vocab : [词...]                  103 个词，按拼音排序
      cnt   : {词: 出现次数}
    """
    sents = D21.load_sentences()
    vocab = sorted({w for _, toks in sents for w in toks})
    cnt = Counter(w for _, toks in sents for w in toks)
    return sents, vocab, cnt


def flat_tokens(sents):
    """把 81 条留言的分词结果拍平成一长串词（285 个）。"""
    return [w for _, toks in sents for w in toks]


# ---------- 4. 训练样本：窗口里所有「中心词 → 邻居」配对 ----------
def pairs(sents, window=WINDOW):
    """
    返回 [(中心词, 邻居词), ...]，按出现顺序，**不去重**。
    一条留言有 5 个词、窗口 2，就会产出 5×4 = 20 个配对（边缘少几个）。

    为什么不去重？因为「出现 3 次」和「出现 1 次」对训练的影响不一样，
    这正是「频率」进入模型的通道。
    """
    out = []
    for _, toks in sents:
        n = len(toks)
        for i, center in enumerate(toks):
            lo = max(0, i - window)
            hi = min(n, i + window + 1)
            for j in range(lo, hi):
                if j != i:
                    out.append((center, toks[j]))
    return out


def context_groups(sents, window=WINDOW):
    """
    CBOW 用的样本：[(中心词, [左1, 左2, 右1, 右2]), ...]
    和 pairs() 是同一批数据，只是「打包方式」不同：
      Skip-gram：一个中心词，拆成 4 个样本（1 对 1）
      CBOW     ：一个中心词，合成 1 个样本（4 对 1）
    """
    out = []
    for _, toks in sents:
        n = len(toks)
        for i, center in enumerate(toks):
            ctx = [toks[j] for j in range(max(0, i - window), min(n, i + window + 1)) if j != i]
            if ctx:
                out.append((center, ctx))
    return out


# ---------- 5. 负采样表 ----------
def neg_table(cnt, power=0.75):
    """
    把「词频」变成「抽样累积表」。
    power=0.75 是 word2vec 论文里的经验值，作用是**压低高频词、抬高低频词**：
      原始频率：到货 3.2%，很甜 0.4%（差 8 倍）
      0.75 次方：到货 0.99%，很甜 0.20%（差 5 倍）
    为什么要压？高频词（到货、便宜）本来就会出现几百次，
    再按原频率抽它当假邻居，模型光学会「否定到货」就占满了训练预算。
    返回 [(词, 累积概率), ...]，最后一项的累积概率 = 1.0
    """
    items = [(w, cnt[w] ** power) for w in cnt]
    total = sum(x for _, x in items)
    acc = 0.0
    table = []
    for w, x in sorted(items, key=lambda p: -p[1]):
        acc += x / total
        table.append((w, acc))
    table[-1] = (table[-1][0], 1.0)          # 抹掉浮点误差，保证一定抽得到
    return table


def sample_neg(table, rng, forbid=None):
    """
    从累积表里抽一个词。做法是「随机落一个点，看它落在哪一段」——
    和二分类里的「按比例抽奖」是同一件事，用二分查找加速。
    forbid：不要抽到这个词（正样本本身不能当负样本）
    """
    while True:
        r = rng.random()
        lo, hi = 0, len(table) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if table[mid][1] < r:
                lo = mid + 1
            else:
                hi = mid
        w = table[lo][0]
        if w != forbid:
            return w


# ---------- 6. 对照组：50 维共现向量（第 22 课原样） ----------
_CACHE = {}


def space_cooc50():
    """
    返回 {词: 50 维向量}。就是第 22 课那套「随机投影」，一行不改。
    本课拿它当对照组：同样 103 个词，看「数邻居」和「猜邻居」差在哪。
    """
    if "cooc50" in _CACHE:
        return _CACHE["cooc50"]
    sents, vocab, _cnt = load()
    _v, mat, _t = D21.cooc_matrix(sents)
    R = P.make_matrix(len(vocab), 50, 20261212)
    space = {w: P.project(D.vec(mat, w), R) for w in vocab}
    _CACHE["cooc50"] = space
    return space


# ---------- 7. 三把尺子 ----------
def cosine(a, b):
    """余弦：只看方向。0 向量返回 0.0（不报错，这是坑，后面专门讲）"""
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def topk(space, word, k=5):
    """找 word 最像的 k 个词（不含自己）。词不在表里返回 []。"""
    if word not in space:
        return []
    base = space[word]
    scored = [(cosine(base, v), w) for w, v in space.items() if w != word]
    scored.sort(reverse=True)
    return scored[:k]


def analogy(space, a, b, c, k=3):
    """
    算 a - b + c ≈ ?，返回 Top-K 候选。
    三个词有一个不在表里，就返回 None（这就是「词表外」的硬墙）。
    """
    for w in (a, b, c):
        if w not in space:
            return None
    va, vb, vc = space[a], space[b], space[c]
    q = [va[i] - vb[i] + vc[i] for i in range(len(va))]
    scored = [(cosine(q, v), w) for w, v in space.items() if w not in (a, b, c)]
    scored.sort(reverse=True)
    return scored[:k]


def synonym_hit(space, groups=SYNONYM_GROUPS):
    """同义词命中：每组两个词，看对方的 Top1 是不是自己。返回 (命中数, 总数, 明细)"""
    hit = 0
    rows = []
    for a, b in groups:
        r = topk(space, a, 1)
        ok = bool(r) and r[0][1] == b
        hit += ok
        rows.append((a, b, r[0][1] if r else "—", r[0][0] if r else 0.0, ok))
    return hit, len(groups), rows


def analogy_hit(space, cases=ANALOGIES):
    """类比命中：Top1 是否等于标准答案。返回 (命中数, 总数, 明细)"""
    hit = 0
    rows = []
    for a, b, c, want in cases:
        r = analogy(space, a, b, c, 3)
        if r is None:
            rows.append((a, b, c, want, "OOV", 0.0, False))
            continue
        ok = r[0][1] == want
        hit += ok
        rows.append((a, b, c, want, r[0][1], r[0][0], ok))
    return hit, len(cases), rows


# ---------- 8. 体检 ----------
if __name__ == "__main__":
    sents, vocab, cnt = load()
    toks = flat_tokens(sents)
    print("语料：%d 条留言 / %d 个词 / 词表 %d 个"
          % (len(sents), len(toks), len(vocab)))
    print("平均每条留言：%.2f 个词" % (len(toks) / len(sents)))
    print()
    print("训练样本（窗口 %d）：%d 对" % (WINDOW, len(pairs(sents))))
    print("CBOW 样本（窗口 %d）：%d 个" % (WINDOW, len(context_groups(sents))))
    print()
    print("词频 Top8：%s" % cnt.most_common(8))
    print()
    tb = neg_table(cnt)
    print("负采样表前 3 段（累积概率）：")
    for w, p in tb[:3]:
        print("      %-4s 到 %0.6f" % (w, p))
    print()
    rng = random.Random(SEED)
    draw = Counter(sample_neg(tb, rng) for _ in range(20000))
    print("抽 20000 次的 Top6：%s" % draw.most_common(6))
    print("对照原始频率 Top6：%s" % cnt.most_common(6))
    print()
    s50 = space_cooc50()
    print("50 维共现向量：%d 个词 × %d 维" % (len(s50), len(s50[vocab[0]])))
    print("「贵」在词表里吗？%s   「蔬菜」呢？%s"
          % ("贵" in s50, "蔬菜" in s50))
    print()
    print("同义词命中（50 维）：%d / %d" % (synonym_hit(s50)[0], synonym_hit(s50)[1]))
    print("类比命中（50 维）：%d / %d" % (analogy_hit(s50)[0], analogy_hit(s50)[1]))
