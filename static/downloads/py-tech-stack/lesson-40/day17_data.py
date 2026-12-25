# -*- coding: utf-8 -*-
"""
day17_data.py —— 第 17 课的"公共小工具箱"
作用：读留言（自动认编码）+ 建词典 + 转向量 + 算 df/idf。
其他 day17_*.py 都 import 它，避免同一段代码抄三遍。
"""
import os
import glob
import math
from day16_clean import tokenize

HERE = os.path.dirname(os.path.abspath(__file__))
NOTE_DIR = os.path.join(HERE, "留言")


# ---------- 1. 读文件：三种编码挨个试 ----------
def read_text_safe(path):
    """按 utf-8-sig → utf-8 → gbk 顺序试，哪个能解开用哪个"""
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue                      # 这个编码解不开，换下一个
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(replace)"  # 兜底：坏字变问号，但程序不崩


def load_notes(folder=NOTE_DIR):
    """只收 .txt（跳过 说明.md），返回 [(文件名, 原文, 编码), ...]"""
    notes = []
    for path in sorted(glob.glob(os.path.join(folder, "*.txt"))):
        raw, enc = read_text_safe(path)
        notes.append((os.path.basename(path), raw, enc))
    return notes


def load_docs(folder=NOTE_DIR):
    """读 + 分词一步到位：返回 [(文件名, [词, 词, ...]), ...]"""
    return [(name, tokenize(raw)) for name, raw, _ in load_notes(folder)]


# ---------- 2. 词典与向量 ----------
def build_vocab(docs):
    """所有文档的词合起来去重排序 → 词典列表"""
    words = set()
    for tokens in docs:
        words.update(tokens)
    return sorted(words)


def make_pos(vocab):
    """词 → 列号"""
    return {w: i for i, w in enumerate(vocab)}


def to_vector(tokens, pos, size):
    """一条文档 → 词频向量（出现几次就是几）"""
    vec = [0] * size
    for t in tokens:
        if t in pos:
            vec[pos[t]] += 1
    return vec


# ---------- 3. df 与 idf ----------
def doc_freq(docs):
    """df：有多少条文档出现过这个词"""
    df = {}
    for tokens in docs:
        for w in set(tokens):
            df[w] = df.get(w, 0) + 1
    return df


def compute_idf(df, n_docs):
    """idf = ln(N / df) + 1"""
    return {w: math.log(n_docs / d) + 1 for w, d in df.items()}


if __name__ == "__main__":
    notes = load_notes()
    print("读到 %d 条留言：" % len(notes))
    for name, _, enc in notes:
        print("  %-22s 编码：%s" % (name, enc))
