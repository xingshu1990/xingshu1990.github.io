# -*- coding: utf-8 -*-
"""
day21_rag.py —— 第 21 课（收尾）：把检索结果拼成提示词（RAG 的 R）

RAG = Retrieval-Augmented Generation
     Retrieval  检索：先去你的资料里找 3 条最相关的
     Augmented  增强：把找到的内容塞进提示词
     Generation 生成：让大模型照着这些材料回答

本脚本只做前两步（检索 + 拼提示词）。
第三步需要大模型接口，本机没有联网密钥，所以最后留一个占位符，
你把它复制到任何聊天窗口里就能用。

运行：python day21_rag.py
产出：提示词_检索增强.md
"""
import os

import day21_data as D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "提示词_检索增强.md")

QUERY = "番茄甜不甜"
TOP_K = 3

TEMPLATE = """你是社区团购的客服助理。请**只根据下面的「资料」**回答用户问题。

规则：
1. 只能使用资料里出现的信息，资料里没有就说「资料里没有提到」，不许猜。
2. 每条结论后面用 [编号] 标出依据，例如「番茄很甜 [2]」。
3. 回答控制在 60 字以内，用口语。

【资料】
{context}

【用户问题】
{question}

【回答】"""


def main():
    sents = D.load_sentences()
    vocab, mat, _ = D.cooc_matrix(sents)

    q_tokens = D.tokenize21(QUERY)
    qv, used = D.sentence_vector(q_tokens, mat, vocab, skip_oov=True)

    scored = []
    for n, toks in sents:
        sv, _ = D.sentence_vector(toks, mat, vocab, skip_oov=True)
        scored.append((D.cosine(qv, sv), n, toks))
    scored.sort(reverse=True)
    hits = scored[:TOP_K]

    print("=" * 70)
    print("一、第一步：检索（Retrieval）")
    print("=" * 70)
    print("用户问题：%s" % QUERY)
    print("分词：%s（%d 个词进入向量）" % (q_tokens, used))
    print()
    print("  编号  相似度   原文")
    print("  " + "-" * 60)
    for rank, (s, n, toks) in enumerate(hits, start=1):
        print("  [%d]   %.4f   %s  %s" % (rank, s, n, " ".join(toks)))

    # ---------- 第二步：拼提示词 ----------
    lines = []
    for rank, (s, n, toks) in enumerate(hits, start=1):
        lines.append("[%d] 留言 %s：%s" % (rank, n, " ".join(toks)))
    context = "\n".join(lines)
    prompt = TEMPLATE.format(context=context, question=QUERY)

    print()
    print("=" * 70)
    print("二、第二步：增强（Augmented）—— 把 3 条资料塞进提示词")
    print("=" * 70)
    print(prompt)

    print()
    print("=" * 70)
    print("三、第三步：生成（Generation）—— 这里需要大模型，本机没有")
    print("=" * 70)
    print("  ↑ 上面那段完整的提示词，复制到任何聊天窗口都能用。")
    print("  模型应当回：「番茄很甜 [1]，一斤三块五，比菜市场便宜 [2]。」")
    print("  注意它必须带 [编号]，你才能回头核对它有没有瞎编。")

    # ---------- 对照：不给资料的提示词 ----------
    bare = "用户问题：%s\n\n请回答。" % QUERY
    print()
    print("=" * 70)
    print("四、对照：如果不给资料，提示词长这样")
    print("=" * 70)
    print(bare)
    print()
    print("  两种问法的区别，就是 RAG 的全部价值：")
    print("  · 不给资料 → 模型只能凭「常识」答，答得越流畅越危险（可能是编的）")
    print("  · 给了资料 → 模型的活儿从「回忆」变成「阅读理解」，答案可核对")

    # ---------- 写文件 ----------
    doc = []
    doc.append("# 提示词：检索增强（RAG）示例\n")
    doc.append("> 生成脚本：`day21_rag.py`　｜　问句：%s　｜　检索 Top%d\n" % (QUERY, TOP_K))
    doc.append("\n## 一、检索到的资料\n")
    for rank, (s, n, toks) in enumerate(hits, start=1):
        doc.append("- **[%d]** 留言 %s（相似度 %.4f）：%s\n" % (rank, n, s, " ".join(toks)))
    doc.append("\n## 二、拼好的提示词\n")
    doc.append("```text\n%s\n```\n" % prompt)
    doc.append("\n## 三、不带资料的对照版\n")
    doc.append("```text\n%s\n```\n" % bare)
    doc.append("\n## 四、检查清单\n")
    doc.append("- [ ] 每条结论都有 [编号]\n")
    doc.append("- [ ] 资料里没写的东西，模型说了「没提到」\n")
    doc.append("- [ ] 编号能对回原文（点开 [2] 就是留言 002）\n")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("".join(doc))

    print()
    print("=" * 70)
    print("五、落盘")
    print("=" * 70)
    print("已写出：%s" % OUT)
    print("提示词长度：%d 字符" % len(prompt))
    print("资料部分长度：%d 字符" % len(context))
    print("→ 资料越长，提示词越长，成本和延迟越高。")
    print("  所以 Top3 不是随便定的：够用就行，塞太多反而让模型抓不住重点。")


if __name__ == "__main__":
    main()
