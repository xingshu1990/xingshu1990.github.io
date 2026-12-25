---
title: "第16课｜文本清洗与词频统计·正式版：12 条脏留言 → 一份能交差的关键词报告"
url: "/py-tech-stack/16/"
slug: "16"
date: 2026-12-10T00:00:09+08:00
description: "学习路线位置：Python 基础 ✅ → Python 实战（第 4 个项目） → NLP 入门 上一课：第 15 课 批量生成 Word 通知单 + 自动发邮件 本课定位：把'一堆看不懂的脏文字'变成'一张能拍在老板桌…"
categories:
  - Python技术栈
tags:
  - 词频统计
  - 文本清洗
  - Python技术栈
lesson: 16
---

> 学习路线位置：Python 基础 ✅ → **Python 实战（第 4 个项目）** → [NLP](/py-tech-stack/32-nlp/) 入门
> 上一课：[第 15 课](/py-tech-stack/15-word/) 批量生成 [Word](/py-tech-stack/15-word/) 通知单 + 自动发邮件
> 本课定位：**把"一堆看不懂的脏文字"变成"一张能拍在老板桌上的表"**，同时为 NLP 入门把地基打完

---

## 一、开场：这次不是练习，是交差

第 11 课我们洗过一条留言——就是那句"　　团长你好！！我订的苹果什么时候到？"。当时洗完打印出来看看，就算过关了。

现在情况变了。

你在一个社区团购平台做运营。一周下来，客服群里躺着 **12 条**顾客留言（真实场景是 1200 条）。老板周一早上说：

> "这一周顾客到底在骂什么？给我一个结论，我要看哪个环节最烂。"

你打开第一个文件，看到的是这个：

```
　　团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。　
```

你打开第二个：

```
坏果太多了，一半都烂了，要退款！！！
```

十二个文件看下来，你能"感觉"到大家在说退款、说配送慢、说坏果。**但"感觉"不能交差。** 老板要的是：

- 哪个词出现最多？（不是"退款挺多的"，是"退款，6 次"）
- 有多少比例的顾客提到了它？（不是"很多人"，是"41.7%"）
- 问题分几类、各占多少？（不是"退款和配送都挺多"，是"退款 5 条、配送 4 条"）

**这就是"词频统计"要解决的事：把模糊的感觉，换成能被追问的数字。**

十二个文件手工数还行。一千二百个呢？而且下周还有一千二百个。

所以本课的目标很明确：**写一个程序，扔进去一个文件夹，吐出来一份报告。** 下周换一批文件，重跑一次，三秒钟出新报告。

---

## 二、为什么这件事比想象的难：中文的"三个死结"

如果这些留言是英文，事情简单到无聊：

```python
text = "the apple is not fresh"
print(text.split())
```

```
['the', 'apple', 'is', 'not', 'fresh']
```

`split()` 一按空格，五个词整整齐齐。为什么？因为**英文天生用空格分词**。

中文呢？我们刚才在 `day16_basics.py` 第 1 节里真跑了一遍：

```
原文        ： 团长你好我订的苹果什么时候到
split() 结果： ['团长你好我订的苹果什么时候到']
切出几个词  ： 1
```

**切出 1 个词。** 整句话被当成一个巨大的词。

这就是第一个死结：**中文词与词之间没有空格。**

第二个死结：**中文标点会跟词粘在一起。** `要退款！！！` 里，"退款"后面粘着三个感叹号，不洗掉的话"退款！！！"和"退款"会被当成两个不同的词。

第三个死结：**同一条留言里，同一个词可能出现两次。** 比如第 6 条"苹果收到了，包装破了，**苹果**压坏了三个"——"苹果"出现 2 次。那"有多少顾客提到苹果"该怎么算？算 2 次还是算 1 次？**这是两个不同的指标，后面要分开算。**

三个死结，对应本课三个核心动作：

| 死结 | 解法 | 本课对应 |
|---|---|---|
| 中文没空格 | 自己切词（词典最大匹配 / 2-gram / 按字） | 第三部分·零件 2、3 |
| 标点粘连 | `clean_text` 洗菜（第 11 课升级版） | 第四部分 `day16_clean.py` |
| 同词重复 | 两个计数器：总次数 + 出现条数 | 第五部分 `build_report` |

---

## 三、整件事的流程图（先看全景，再看零件）

```
 留言/                    ① 扫文件夹          ② 逐条读（编码兜底）
┌──────────────┐      ┌──────────────┐      ┌──────────────┐
│001.txt       │      │ 只要 .txt    │      │ utf-8-sig    │
│002.txt       │ ───► │ 排序保证     │ ───► │   ↓ utf-8    │
│...           │      │ 结果可复现   │      │   ↓ gbk      │
│006.txt (GBK) │      └──────────────┘      └──────┬───────┘
│009.txt (BOM) │                                   │
│说明.md ✗     │                                   ▼
└──────────────┘                          ③ 清洗 clean_text
                                          去空白/标点换空格/小写/压空格
                                                   │
                                                   ▼
                                          ④ 切词 tokenize
                                          按空格分段 → 最大匹配 → 过滤
                                          （长度≥2 + 非数字 + 非停用词）
                                                   │
                              ┌────────────────────┼────────────────────┐
                              ▼                    ▼                    ▼
                      ⑤ 总次数 Counter    ⑥ 出现条数 doc_freq   ⑦ 分类规则表
                      （一个词共几次）    （几条留言提到它）    （贴一个类别）
                              └────────────────────┼────────────────────┘
                                                   ▼
                                          ⑧ 出报告（三份）
                                  词频表.csv ／ 词频报告.md ／ 词频报告.json
                                                   │
                                                   ▼
                                          ⑨ 回读自检 17 项
```

九个步骤，本课全部实现。别被吓到——**其中七个步骤你都已经学过了**：

| 步骤 | 用的是哪一课 |
|---|---|
| ① 扫文件夹 | 第 12 课 `os.listdir` + 第 13 课 `os.walk` 的简化版 |
| ② 读文件 | 第 9 课 `open` + `encoding` |
| ③ 清洗 | 第 11 课 `clean_text` 七步法 |
| ④ 切词 | **本课新内容**（唯一真正的新东西） |
| ⑤ 计数 | 第 6 课[字典](/py-tech-stack/05-dict/)计数 → 本课升级成 `Counter` |
| ⑥ 出现条数 | 第 6 课 + 本课新概念"覆盖率" |
| ⑦ 分类 | 第 11 课"规则表代替一堆 if" |
| ⑧ 出报告 | 第 9 课 CSV + 第 10 课 [JSON](/py-tech-stack/10-json/) |
| ⑨ 自检 | 第 14、15 课"回读自检"的延续 |

**所以本课真正的新知识只有一个：中文怎么切词。** 剩下全是你学过的东西，重新排了一次队。

---

## 四、八个零件，一个一个拆

打开 `code/day16_basics.py`，八个小节，每节只讲一件事。下面按真实输出逐节讲。

### 零件 1：`split()` 对中文失效（已在上文看过）

补一句英文那边的对照，这是理解"为什么"的关键：

```
英文原文    ： the apple is not fresh
split() 结果： ['the', 'apple', 'is', 'not', 'fresh']
切出几个词  ： 5
```

**同一行 `split()`，英文切出 5 个，中文切出 1 个。** 差别不在代码，在语言本身。这就是"编程知识"和"语言知识"的交界处——以后做 NLP，一大半的麻烦都来自中文这个特点。

### 零件 2：按字切 与 2-gram（不装任何库的两种土办法）

```
原句        ： 要退款
按字切      ： ['要', '退', '款'] → 每个字一个词，切太碎
2-gram      ： ['要退', '退款'] → 两两相邻，能保住『退款』
3-gram      ： ['要退款']
```

**按字切**：一个汉字一个词。听着很傻，但**中文"字频统计"是个正经方法**——你想知道大家最常提哪个字，"退"字出现 20 次是有信息量的。缺点是切得太碎，"退款"这个完整概念被拆成"退"和"款"。

**2-gram（二元组）**：把相邻两个字两两拼起来。`要退款` → `要退`、`退款`。**妙处在于"退款"被完整保住了。** 坏处是产生大量"半截词"——你看第 3 节里 `坏果太多了要退款` 的 2-gram 结果：

```
['坏果', '果太', '太多', '多了', '了要', '要退', '退款']
```

七个结果里，只有 `坏果` 和 `退款` 是真词，其余五个（`果太`、`太多`、`多了`、`了要`、`要退`）全是噪声。

**这就是 NLP 里最经典的取舍：召回 vs 精确。** 2-gram 不会漏（真词一定在里面），但会带来一堆垃圾；按字切更碎；词典法最准但会漏（词典里没有就切不出来）。

### 零件 3：正向最大匹配（本课主角）

```
原句        ： 坏果太多了要退款
最大匹配结果： ['坏果', '太', '多', '了', '要', '退款']
```

看到没？`坏果` 和 `退款` 都被整块切下来了，中间那些没意义的字退成单字，后面会被过滤掉。

**算法只有四行逻辑，我用大白话讲三遍：**

第一遍（人话版）：**站在第一个字上，先试着读 4 个字，看词典里有没有这一整块；没有就试 3 个字；再没有试 2 个字；还没有，就认命，把第一个字单独切下来，往前走一步。**

第二遍（举例版）：拿 `坏果太多了要退款` 走一遍——

| 步骤 | 站在哪 | 试 4 字 | 试 3 字 | 试 2 字 | 试 1 字 | 结果 |
|---|---|---|---|---|---|---|
| 1 | 坏 | 坏果太多 ✗ | 坏果太 ✗ | **坏果 ✓** | — | 切走"坏果"，跳到第 3 字 |
| 2 | 太 | 太多了要 ✗ | 太多了 ✗ | 太多 ✗ | 太 ✓（兜底） | 切走"太"，跳 1 字 |
| 3 | 多 | 多了要退 ✗ | 多了要 ✗ | 多了 ✗ | 多 ✓ | 切走"多" |
| 4 | 了 | 了要退款 ✗ | 了要退 ✗ | 了要 ✗ | 了 ✓ | 切走"了" |
| 5 | 要 | 要退款 ✗ | 要退款 ✗ | 要退 ✗ | 要 ✓ | 切走"要" |
| 6 | 退 | 退款 ✗ | **退款 ✓** | — | — | 切走"退款"，结束 |

第三遍（代码版）：

```python
for size in range(min(max_len, len(text) - i), 0, -1):   # 4 → 3 → 2 → 1
    piece = text[i:i + size]
    if piece in word_dict:      # 词典里有
        matched = piece
        break                   # 立刻停，不再试短的
```

**这里有一个特别容易写错的地方：`range` 必须从大到小。** 写成 `range(1, max_len+1)` 就变成"从最短开始试"，第一个字命中就切走，`坏果` 永远切不出来（因为 `坏` 不在词典里……但如果 `坏` 在词典里，就会切出 `坏`+`果`，`坏果` 永远没机会）。**"最大匹配"的"最大"两个字，就体现在这个倒序上。**

再看第二个例子，看它怎么处理词典里没有的词：

```
原句        ： 今天的水果很新鲜
最大匹配结果： ['今天', '的', '水果', '很', '新鲜']
```

`很` 不在词典里，退成单字。`的` 也不在词典里（其实在停用词表里，不在词典里），也退成单字。**这就是词典法的代价：词典没写的词，一定会被切碎。**

**最大匹配的三个已知毛病，你必须知道（面试也会问）：**

| 毛病 | 说明 | 例子 |
|---|---|---|
| 依赖词典 | 词典没有就切碎 | "预制菜"不在词典 → 切成"预制"+"菜"或四个单字 |
| 有歧义 | 同一串字有多种切法，它只选"最长"那条 | "结婚的和尚未结婚的"→ 可能切出"和尚" |
| 不能识别新词 | 网络新词、人名、品牌名一律失效 | "绝绝子""山姆" |

**行业里的标准答案是 `jieba`（结巴分词）**，它用统计模型 + 词典，准确率高得多，一行代码搞定。但——

> **本机实测：`jieba` 未安装，`pip install jieba` 因 PyPI 直连 SSL 阻断装不上（和[第 14 课](/py-tech-stack/14-excel/)装 `openpyxl` 时同一个问题）。**
> 所以本课用**手写最大匹配**。不是为了让你以后都手写，而是**只有自己写一遍，你才知道 `jieba.cut()` 那一行背后在干什么**。等哪天网络通了，`pip install jieba` 之后，把 `tokenize` 里的 `max_match` 换成 `jieba.cut` 即可，其余代码一个字都不用改——**这就是[第 12 课](/py-tech-stack/12-import/)"[函数](/py-tech-stack/08-def/)封装"的价值**。

### 零件 4：停用词——把"废话"扔掉

```
分词后      ： ['今天', '的', '蔬菜', '很', '新鲜', '谢谢', '团长']
去停用词后  ： ['蔬菜', '新鲜', '团长']
```

七个词变三个。扔掉了 `今天`、`的`、`很`、`谢谢`。

**为什么必须扔？** 因为如果统计全平台一万条留言，排第一的永远是"的"，第二是"了"，第三是"我"。这三个词占了 20% 的量，却**一个字的信息都没告诉你**。老板问"顾客在骂什么"，你答"顾客最常说'的'"——这个月奖金没了。

**停用词（stopword）= 出现频率极高、但不携带主题信息的词。** 中文常见停用词大约 700~1200 个，本课 `停用词.txt` 里放了 **124 个**最常用的，够这个量级的任务用。

**关键设计：停用词写在文件里，不写在代码里。**

```python
def load_stopwords(path=None):
    path = path or os.path.join(HERE, "停用词.txt")
    if not os.path.exists(path):
        print("警告：没找到停用词表，本次不过滤停用词")
        return set()
    words = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if w:                       # 跳过空行
                words.add(w)
    return words
```

为什么这么写？三个理由：

1. **改词表不用改代码。** 明天发现"团长"太吵想屏蔽，打开 `停用词.txt` 加一行就行，不用碰 `.py`。
2. **词表可以复用。** 下一个项目（比如分析商品评论）直接把这份表复制过去。
3. **词表可以换。** 分析法律文书和分析外卖评论，停用词完全不一样。

**这就是第 11 课"能写成数据的东西，就不要写成代码"的第二次应用。** 记住这句话，它值很多钱。

另外注意 `if not os.path.exists(path): return set()` 这一行——**文件没了程序也不崩，只是打个警告继续跑。** 这叫"降级"：宁可少一个功能，也别整个程序死掉。当然，也可以选择直接报错停下（更严格）。**两种都对，取决于你希望"错了也要出个粗结果"还是"错了就别出结果"。**

### 零件 5：`Counter`——一行顶过去十行

```
词列表      ： ['退款', '苹果', '退款', '配送', '退款', '苹果', '团长']
老办法 dict ： {'退款': 3, '苹果': 2, '配送': 1, '团长': 1}
Counter     ： Counter({'退款': 3, '苹果': 2, '配送': 1, '团长': 1})
退款 出现   ： 3
不存在的词  ： 0 ← 不报 KeyError，直接给 0
Top2        ： [('退款', 3), ('苹果', 2)] ← 返回列表套元组
总词数      ： 7
不同词数    ： 4
```

`Counter` 是标准库 `collections` 里的一个"专门用来数数"的字典。第 6 课你手写过这行：

```python
counter[word] = counter.get(word, 0) + 1
```

`Counter` 把这件事包成了一个方法。四个必会用法：

| 用法 | 作用 | 备注 |
|---|---|---|
| `Counter(列表)` | 一次性数完 | 也可以 `Counter("字符串")` 数字符 |
| `c.update(列表)` | **批量追加计数** | 本课主力：一条留言的 5 个词一次加进去 |
| `c.most_common(n)` | 取前 n 名 | 返回 `[(词, 次数), ...]`，**是列表不是字典** |
| `c[词]` | 取某词次数 | **不存在返回 0，不报 KeyError** ← 和第 5 课普通字典不一样 |

**特别注意最后一条。** 普通字典 `d["西瓜"]` 报 `KeyError`（第 5 课第一大坑）；`Counter` 的 `c["西瓜"]` 直接给 `0`。这不是 bug，是设计——数数的时候"没出现过"本来就该是 0 次。

**那 `Counter` 和普通字典是什么关系？** `Counter` 是 `dict` 的子类，本质就是个字典，只是多了几个方便的方法。所以你第 5、6 课学的 `in`、`len()`、`.items()`、`sorted()` 全部照用：

```
总词数      ： 7      ← sum(c.values())
不同词数    ： 4      ← len(c)
```

**`sum(c.values())` 和 `len(c)` 的区别，是本课第一个必须分清的点：**

- `sum(c.values())` = 7 → **所有词加起来一共出现 7 次**（"退款"算 3 次）
- `len(c)` = 4 → **一共有 4 个不同的词**（"退款"只算 1 个）

一个算"总量"，一个算"种类"。后面算占比要用"总量"，算"词汇丰富度"要用"种类"。

### 零件 6：占比 与 覆盖率——两个分母不同的百分比

这是本课**最容易被混掉**的一组概念。

```
退款     次数 3  占比 3/7 = 42.9%
苹果     次数 2  占比 2/7 = 28.6%
配送     次数 1  占比 1/7 = 14.3%

覆盖率 = 含这个词的留言条数 ÷ 总条数
4 条留言里有 3 条提到『退款』→ 覆盖率 3/4 = 75%
```

**看两个分母：**

| 指标 | 公式 | 分母是什么 | 回答什么问题 |
|---|---|---|---|
| 占比 | 该词次数 ÷ **总词数** | 词 | 这个词在"所有词"里占多大份量 |
| 覆盖率 | 含该词的条数 ÷ **总条数** | 留言 | 有多少顾客提到了它 |

**为什么必须两个都算？** 看真实报告里这一行：

```
苹果              3     6.2%    16.7%
```

苹果出现 **3 次**，但覆盖率只有 **16.7%**（= 2/12，只有 2 条留言提到）。为什么？因为第 6 条留言"**苹果**收到了，包装破了，**苹果**压坏了三个"里"苹果"出现了 2 次。

- 如果你只看"次数"，会以为"苹果问题很严重（3 次）"；
- 看"覆盖率"才知道：**只有 2 个顾客（16.7%）在说苹果，只是其中一个人说了两遍。**

**这就是数据分析里最重要的一句话：同一个现象，换个分母，结论可能反过来。** 老板问"多少人受影响"，答案永远是覆盖率；老板问"讨论热度多高"，答案才是次数。

**覆盖率怎么算出来的？靠第二个计数器 + `set` 去重：**

```python
counter.update(n["tokens"])          # 总次数：有几个算几个
doc_freq.update(set(n["tokens"]))    # 出现条数：同一条里重复的只算 1 次
```

`set(n["tokens"])` 把 `['苹果','包装','苹果','压坏','退款']` 变成 `{'苹果','包装','压坏','退款'}`——**重复的"苹果"被合并成一个**。然后 `update` 这个集合，就等于"这条留言给每个词各投一票"。

**一行 `set()`，解决"同词重复"这个死结。** 第 2 课学 `set` 的时候你可能觉得没用，今天用上了。

### 零件 7：编码兜底——一个文件三种编码，怎么都能读开

```
2026-11-01_001.txt  用 utf-8-sig 读开，34 字
   内容： '\u3000\u3000团长你好！！我订的苹果什么时候到'
2026-11-03_006.txt  用 gbk       读开，24 字
   内容： '苹果收到了，包装破了，苹果压坏了三个'
2026-11-05_009.txt  用 utf-8-sig 读开，32 字
   内容： '配送太慢了，说好五点到的，七点才到，'
```

三个文件，三种编码：一个是普通 UTF-8、一个是 **GBK**（老 Windows 记事本存的）、一个带 **BOM**（`utf-8-sig`）。

**为什么真实世界会这样？** 因为这些文件不是一个人写的：同事 A 用 Mac（UTF-8）、同事 B 用老版记事本（GBK）、同事 C 从 Excel 导出（带 BOM）。**你不可能要求所有人都统一编码，只能让自己的程序都能读。**

```python
def read_text_safe(path):
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(replace)"
```

**四个细节，全是坑：**

1. **`utf-8-sig` 排第一**。它能读"带 BOM 的 UTF-8"，也能读"不带 BOM 的 UTF-8"（BOM 是可选的）。所以它一举两得。反过来，用 `utf-8` 读带 BOM 的文件不会报错，但**第一个字符会多一个看不见的 `\ufeff`**——这就是零件 8 之后的"坑 F"。
2. **`gbk` 排最后**。GBK 是很宽松的编码，很多乱七八糟的字节它都能"读"出来（读成乱码但不报错）。如果把它排前面，UTF-8 文件会被它读成乱码，**而且不报错**。所以顺序必须是"严格 → 宽松"。
3. **`except UnicodeDecodeError: continue`**，不是 `pass`。`continue` 是"这一轮不算，试下一个编码"，`pass` 是"什么都不做往下走"——写 `pass` 会直接走到函数末尾返回 `None`，然后你在别处收到一个 `AttributeError: 'NoneType'`（绕了一圈又回来了）。
4. **最后一道保险 `errors="replace"`**：三种编码全失败，也不崩，把读不出的字节换成 `�` 继续。**宁可有一条留言读成乱码，也不要 1200 条全部处理失败。**

**返回 `(text, enc)` 两个值**，是为了在报告里能标出"这条是用什么编码读的"。真出问题时，一眼能看出是哪条留言的编码有问题。这是第 8 课"`return a, b` 一次交回多件"的实战用法。

### 零件 8：词袋（bag of words）——把一句话变成一个计数器

```
原句  ： 苹果坏了要退款苹果不新鲜
词袋  ： {'苹果': 2, '坏': 1, '了': 1, '要': 1, '退款': 1, '不': 1, '新鲜': 1}
```

**这一节是整个 NLP 的地基，请慢一点看。**

一句话进来，出来的是一个字典：`{词: 次数}`。**注意丢了什么——顺序。**

原句里"苹果"在前，"退款"在后，这个顺序被彻底扔掉了。程序现在只知道：这句话里有 2 个苹果、1 个退款、1 个新鲜……**至于谁先谁后，不知道了。**

**这个"丢掉顺序、只留计数"的表示方法，就叫"词袋模型"（bag of words）。** 比喻：把一句话的所有词扔进一个布袋里，摇一摇，然后伸手进去数——**袋子里没有先后，只有多少。**

**为什么要这么干？** 因为计算机不会"读"文字，只会算数。要把一句话喂给算法，必须先把它变成一串数字。词袋就是最朴素的那一步：

```
"苹果坏了要退款"  →  {苹果:1, 坏:1, 了:1, 要:1, 退款:1}
                  →  [1, 1, 1, 1, 1, 0, 0, 0, ...]   ← 按固定词表顺序排成一排数字
                     （这叫"向量"，NLP 里所有模型吃的都是这个）
```

后面 NLP 入门课要讲的<mark class="term-hl">分词</mark>、TF-IDF、朴素贝叶斯情感分类，全部建立在这个"词袋 → 向量"的转换上。**今天你已经把它写出来了，只是还没叫它"向量"。**

**词袋的代价也要知道**（这是它的天花板）：

| 原句 | 词袋 | 问题 |
|---|---|---|
| 水果很新鲜 | {水果:1, 新鲜:1} | — |
| 水果不新鲜 | {水果:1, 新鲜:1, 不:1} | 去掉停用词"不"之后，**和上一句一模一样** |
| 我不喜欢这个，也不讨厌 | {喜欢:1, 讨厌:1} | 两个相反的词同时出现，词袋分不清态度 |

**"不"这个字被当停用词扔掉之后，"不新鲜"和"新鲜"就变成同一个东西了。** 这是词袋模型最著名的缺陷，也是为什么后面要做 2-gram（`不新`、`新鲜` 能保住一点语序）、要用情感词典、要上深度学习。

**今天先做到"能数清楚"，不追求"能理解"。** 一步一步来。

---

## 五、实战代码：六个文件，从造数据到自检

`code/` 下六个文件，按运行顺序：

| 序号 | 文件 | 作用 | 要不要改 |
|---|---|---|---|
| 1 | `day16_make_notes.py` | 造 12 条脏留言（混三种编码） | 不用改，跑一次就行 |
| 2 | `day16_basics.py` | 八个零件演示 | 学习用，随便改 |
| 3 | `day16_clean.py` | **工具箱**：清洗 + 分词 + 停用词 | 以后项目直接 import |
| 4 | `day16_report.py` | **主程序**：批量处理 + 出三份报告 | 本课重点 |
| 5 | `day16_check.py` | 回读自检 17 项 | 交差前必跑 |
| 6 | `day16_errors.py` | 六个报错现场 | 出错了来对照 |
| — | `停用词.txt` | 124 个停用词，一行一个 | **要改就改这个** |
| — | `留言/` | 12 个 .txt + 1 个 .md（应被跳过） | 换成你自己的文件 |

**运行顺序（在 `code/` 目录下）：**

```
python day16_make_notes.py     ← 造数据（只跑一次）
python day16_basics.py         ← 看八个零件
python day16_clean.py          ← 看工具箱自测
python day16_report.py         ← 出报告（主角）
python day16_check.py          ← 自检
python day16_errors.py         ← 看报错长什么样
```

### 5.1 造数据：`day16_make_notes.py`

```python
# -*- coding: utf-8 -*-
"""
day16_make_notes.py —— 造数据：12 条"脏"客服留言，故意混三种编码
运行：python day16_make_notes.py
产出：code/留言/ 下 12 个 .txt（其中 1 个 GBK、1 个带 BOM）+ 1 个无关文件
"""
import os

# 留言内容：全是真人打字的原始状态——没有空格、中文标点、全角空格、多余换行
NOTES = [
    ("2026-11-01_001", "　　团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。　", "utf-8"),
    ("2026-11-01_002", "坏果太多了，一半都烂了，要退款！！！", "utf-8"),
    ("2026-11-02_003", "今天的蔬菜很新鲜，谢谢团长，下次还买。", "utf-8"),
    ("2026-11-02_004", "缺货为什么不提前说？我等了两天！要退款。", "utf-8"),
    ("2026-11-03_005", "自提点太远了，能不能换一个近一点的自提点？", "utf-8"),
    ("2026-11-03_006", "苹果收到了，包装破了，苹果压坏了三个，申请退款。", "gbk"),
    ("2026-11-04_007", "团长回复很快，服务很好，点赞！", "utf-8"),
    ("2026-11-04_008", "订单A1024的鸡蛋少了一盒，麻烦补发或者退款。", "utf-8"),
    ("2026-11-05_009", "配送太慢了，说好五点到的，七点才到，饭都凉了。\n\n下次不敢买了。", "utf-8-sig"),
    ("2026-11-05_010", "水果质量一般，价格便宜，还可以吧。", "utf-8"),
    ("2026-11-06_011", "退款到账了吗？昨天申请的退款到现在没动静。", "utf-8"),
    ("2026-11-06_012", "强烈建议增加无接触配送，小区门口就行。", "utf-8"),
]

FOLDER = "留言"

if not os.path.exists(FOLDER):
    os.makedirs(FOLDER)

for name, text, enc in NOTES:
    path = os.path.join(FOLDER, name + ".txt")
    with open(path, "w", encoding=enc) as f:
        f.write(text)

# 故意放一个不是留言的文件，用来演示"按扩展名过滤"
with open(os.path.join(FOLDER, "说明.md"), "w", encoding="utf-8") as f:
    f.write("# 这是文件夹说明，不是留言\n统计时应该被跳过。\n")

print("已生成留言文件：")
for name, text, enc in NOTES:
    print("  %s.txt  [%s]  %d 字" % (name, enc, len(text)))
print("另加 1 个无关文件 说明.md（统计时应跳过）")
print("合计 %d 个文件在 %s/" % (len(NOTES) + 1, FOLDER))
```

**真实输出：**

```
已生成留言文件：
  2026-11-01_001.txt  [utf-8]  34 字
  2026-11-01_002.txt  [utf-8]  18 字
  2026-11-02_003.txt  [utf-8]  19 字
  2026-11-02_004.txt  [utf-8]  20 字
  2026-11-03_005.txt  [utf-8]  21 字
  2026-11-03_006.txt  [gbk]  24 字
  2026-11-04_007.txt  [utf-8]  15 字
  2026-11-04_008.txt  [utf-8]  24 字
  2026-11-05_009.txt  [utf-8-sig]  32 字
  2026-11-05_010.txt  [utf-8]  17 字
  2026-11-06_011.txt  [utf-8]  21 字
  2026-11-06_012.txt  [utf-8]  19 字
另加 1 个无关文件 说明.md（统计时应跳过）
合计 13 个文件在 留言/
```

三个细节值得说：

1. **`"utf-8"` 和 `"utf-8-sig"` 写出来长得不一样。** 用 `utf-8-sig` 写文件，开头会多三个字节 `EF BB BF`（BOM，Byte Order Mark，"字节顺序标记"）。老 Windows 软件靠它判断"这是 UTF-8"。用 `utf-8` 写就没有。
2. **`[gbk]` 那条**：`open(..., encoding="gbk")` 写出去的是 GBK 字节。等下用 `utf-8` 读它就会炸（坑 A）。
3. **`说明.md` 是故意放的**，用来验证"按扩展名过滤"这一行真的起作用了。

### 5.2 工具箱：`day16_clean.py`

```python
# -*- coding: utf-8 -*-
"""
day16_clean.py —— 第 16 课：清洗 + 分词的"工具箱"
本文件只放函数，不跑主流程；可以被 day16_report.py import 复用。
运行：python day16_clean.py   （单独运行时只做自测演示）
"""
import os

# ---------- 1. 停用词：从文件读，不从代码里写死 ----------
HERE = os.path.dirname(os.path.abspath(__file__))


def load_stopwords(path=None):
    """一行一个词读进 set；文件不存在就返回空集合（不让程序崩）"""
    path = path or os.path.join(HERE, "停用词.txt")
    if not os.path.exists(path):
        print("警告：没找到停用词表，本次不过滤停用词")
        return set()
    words = set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            w = line.strip()
            if w:                       # 跳过空行
                words.add(w)
    return words


STOPWORDS = load_stopwords()


# ---------- 2. 清洗：第 11 课 clean_text 的升级版 ----------
CN_PUNCT = "，。！？；：、“”‘’（）《》【】…—～·〈〉「」『』"
EN_PUNCT = ",.!?;:\"'()[]{}<>/\\|-_=+*&^%$#@~`"


def clean_text(text):
    """把脏文本洗成"干净的一段话"：去空白 → 标点换空格 → 转小写 → 压空格"""
    if text is None:                     # 第一行永远是 None 防御
        return ""
    text = text.replace("\u3000", " ")   # 全角空格 → 半角空格
    for p in CN_PUNCT:
        text = text.replace(p, " ")      # 中文标点换成空格（不能直接删！）
    for p in EN_PUNCT:
        text = text.replace(p, " ")
    text = text.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    text = text.lower()                  # 统一小写，A1024 → a1024
    return " ".join(text.split())        # 连续空格压成一个


# ---------- 3. 词典：决定"什么算一个词" ----------
WORD_DICT = {
    "团长", "苹果", "自提点", "坏果", "退款", "蔬菜", "新鲜", "缺货", "配送",
    "包装", "鸡蛋", "补发", "水果", "质量", "价格", "建议", "无接触", "订单",
    "服务", "回复", "点赞", "小区", "门口", "提前", "到账", "压坏", "太慢",
    "太远", "很快", "很好", "一般", "便宜", "凉了", "烂了", "没动静",
    "什么时候", "为什么",
}


# ---------- 4. 分词：正向最大匹配 ----------
def max_match(text, word_dict=WORD_DICT, max_len=4):
    """从当前位置往最长试，命中就整块切走；都不中就当单字"""
    tokens = []
    i = 0
    while i < len(text):
        matched = None
        for size in range(min(max_len, len(text) - i), 0, -1):
            piece = text[i:i + size]
            if piece in word_dict:
                matched = piece
                break
        if matched:
            tokens.append(matched)
            i += len(matched)
        else:
            tokens.append(text[i])
            i += 1
    return tokens


# ---------- 5. 过滤：只留"有信息量"的词 ----------
def is_meaningful(token):
    """长度≥2、不是纯数字、不在停用词表里 → 才算关键词"""
    if len(token) < 2:
        return False
    if token.isdigit():
        return False
    if token in STOPWORDS:
        return False
    return True


def tokenize(text, mode="word"):
    """一条原始文本 → 一串干净关键词。mode: word(词典) / char(按字) / bigram(二元)"""
    text = clean_text(text)
    tokens = []
    for chunk in text.split():           # 先按空格分段（标点已变成空格）
        if mode == "word":
            tokens.extend(max_match(chunk))
        elif mode == "char":
            tokens.extend(list(chunk))
        elif mode == "bigram":
            tokens.extend([chunk[i:i + 2] for i in range(len(chunk) - 1)])
        else:
            raise ValueError("mode 只能是 word / char / bigram，收到：" + str(mode))
    if mode == "char":
        return tokens                   # 字频统计要保留单字，不过滤
    return [t for t in tokens if is_meaningful(t)]


# ---------- 6. 单独运行时的自测演示 ----------
if __name__ == "__main__":
    print("停用词表载入：%d 个" % len(STOPWORDS))
    raw = "　　团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。　"
    print("原文  ：", raw)
    print("清洗后：", clean_text(raw))
    print("分词  ：", tokenize(raw))
    print()
    print("三种切法对比（同一句）：")
    s = "坏果太多了要退款"
    for m in ("word", "char", "bigram"):
        print("  %-7s → %s" % (m, tokenize(s, m)))
```

**真实输出（单独运行）：**

```
停用词表载入：124 个
原文  ： 　　团长你好！！我订的苹果什么时候到？自提点说还没到，等了一天了。　
清洗后： 团长你好 我订的苹果什么时候到 自提点说还没到 等了一天了
分词  ： ['团长', '苹果', '什么时候', '自提点']

三种切法对比（同一句）：
  word    → ['坏果', '退款']
  char    → ['坏', '果', '太', '多', '了', '要', '退', '款']
  bigram  → ['坏果', '果太', '太多', '多了', '了要', '要退', '退款']
```

**逐段拆解这个文件：**

**（1）`HERE = os.path.dirname(os.path.abspath(__file__))`**

这一行解决一个老问题：**"停用词.txt 到底在哪？"**

第 9 课讲过"相对路径的当前文件夹是命令行所在目录，不是 .py 文件所在目录"。所以如果用户在别的目录运行这个脚本，`open("停用词.txt")` 就找不到文件。

`__file__` 是"当前这个 .py 文件的路径"，`os.path.abspath` 转成绝对路径，`os.path.dirname` 取它所在的文件夹。**合起来 = "跟我同一个文件夹"**。这是 Python 项目里找"同目录下的数据文件"的标准写法。

**（2）`clean_text` 为什么标点换成空格而不是删掉**

```python
for p in CN_PUNCT:
    text = text.replace(p, " ")
```

第 11 课的第一铁律，今天再用一次：`快递，到了` 如果删掉逗号，变成 `快递到了`（两个词粘死）；换成空格才是 `快递 到了`（两个词分开）。

**但今天有个新变化**：因为后面要"先按空格分段再切词"，所以**标点换空格这一步不只是为了干净，而是为了让"段"的边界正确**。你看清洗结果：

```
团长你好 我订的苹果什么时候到 自提点说还没到 等了一天了
```

四个"段"，正好对应原文四个用标点隔开的小句。**如果标点是被删掉的，整句会粘成一段**，最大匹配就得从"团长你好我订的苹果什么时候到自提点说还没到"这 22 个字里一口气切——虽然也能切（最大匹配不怕长），但"等了一天了"里的"等了一天"就有机会跟前面的字错误地拼在一起。

**（3）`" ".join(text.split())` 这一句为什么最后还要来一次**

前面已经把全角空格、换行、Tab 都换成半角空格了，为什么还要 `join(split())`？

因为 `replace` 之后会留下**连续多个空格**（`！！` 两个感叹号 → 两个空格）。`split()` 不写参数时会把连续空白当一次分隔，`join` 再用单个空格粘回去——**这一句是"压缩连续空格"的万能句**，第 11 课学的，今天原封不动搬过来。

**（4）`tokenize` 里为什么要 `for chunk in text.split()`**

```python
for chunk in text.split():           # 先按空格分段（标点已变成空格）
    tokens.extend(max_match(chunk))
```

两个理由：

1. **段与段之间绝对不能连起来切。** `...什么时候到 自提点说...` 如果整段丢进 `max_match`，空格本身不在词典里，会被当单字切出来（然后被过滤，没事）。但万一词典里有跨段的词，就会切出错词。分段更安全。
2. **`extend` 而不是 `append`。** `extend` 是"把列表里的东西一件件加进来"，`append` 是"把整个列表当成一件加进来"。写错成 `append`，你会得到 `[['团长','苹果'], ['自提点']]`——**列表套列表**，后面 `Counter` 数的时候直接崩（`TypeError: unhashable type: 'list'`）。

**（5）`is_meaningful` 三条规则**

```python
if len(token) < 2:      return False    # 单字不要
if token.isdigit():     return False    # 纯数字不要
if token in STOPWORDS:  return False    # 停用词不要
```

- **长度 < 2 不要**：单字歧义太大。`好` 可能是"很好"也可能是"好气"，`多` 可能是"太多"也可能是"很多"。而且最大匹配切出来的单字，绝大多数是词典没覆盖的碎片。
- **纯数字不要**：`a1024` 里的 `1024` 是订单号，不是<mark class="term-hl">关键词</mark>。`isdigit()` 判断"是不是全是数字"。
- **停用词不要**：见零件 4。

**注意 `mode == "char"` 时提前 return，不过滤。** 因为字频统计就是要单字，过滤掉就什么都不剩了。**同一个函数，两种模式，两种过滤规则**——这是"参数决定行为"的典型写法。

### 5.3 主程序：`day16_report.py`（本课重点）

```python
# -*- coding: utf-8 -*-
"""
day16_report.py —— 第 16 课主程序：12 条脏留言 → 一份关键词报告
运行：python day16_report.py
产出：词频表.csv（给 Excel）、词频报告.md（给人看）、词频报告.json（给程序读）
"""
import os
import json
import csv
from collections import Counter

from day16_clean import clean_text, tokenize, STOPWORDS

SRC_DIR = "留言"
TOP_N = 15

# 分类规则表：顺序就是优先级，命中就停（第 11 课"规则表代替一堆 if"）
CATEGORY_RULES = [
    ("退款诉求", ["退款", "补发", "到账", "没动静", "少"]),
    ("配送问题", ["配送", "自提点", "太慢", "什么时候", "提前", "无接触", "远"]),
    ("商品质量", ["坏果", "压坏", "烂了", "质量", "新鲜", "包装", "缺货"]),
    ("服务态度", ["团长", "服务", "回复", "点赞", "建议"]),
]


def read_text_safe(path):
    """按 utf-8-sig → utf-8 → gbk 顺序试，哪个通用哪个"""
    for enc in ("utf-8-sig", "utf-8", "gbk"):
        try:
            with open(path, encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read(), "utf-8(replace)"


def load_notes(folder):
    """扫描文件夹，只收 .txt，逐条读成字典"""
    notes = []
    if not os.path.exists(folder):
        print("找不到文件夹：", folder)
        return notes
    for name in sorted(os.listdir(folder)):
        if not name.lower().endswith(".txt"):   # 过滤掉 说明.md 之类
            continue
        path = os.path.join(folder, name)
        raw, enc = read_text_safe(path)
        notes.append({
            "id": name.replace(".txt", ""),
            "raw": raw,
            "enc": enc,
        })
    return notes


def classify(text):
    """按规则表给一条留言贴一个类别；都不中就归『其他』"""
    for cat, kws in CATEGORY_RULES:
        for kw in kws:
            if kw in text:
                return cat
    return "其他"


def build_report(notes):
    """核心统计：词频、覆盖率、分类、字数"""
    counter = Counter()      # 词 → 总次数
    doc_freq = Counter()     # 词 → 出现在几条留言里（覆盖率用）
    cat_counter = Counter()  # 类别 → 条数
    total_chars = 0

    for n in notes:
        text = clean_text(n["raw"])
        n["text"] = text
        n["chars"] = len(text.replace(" ", ""))
        n["tokens"] = tokenize(n["raw"])
        n["cat"] = classify(text)
        total_chars += n["chars"]

        counter.update(n["tokens"])                 # 一次加一整批
        doc_freq.update(set(n["tokens"]))           # set 去重 → 每条只算 1 次
        cat_counter[n["cat"]] += 1

    total_tokens = sum(counter.values())
    rows = []
    for word, n in counter.most_common(TOP_N):
        rows.append({
            "词": word,
            "次数": n,
            "占比": round(n / total_tokens * 100, 1) if total_tokens else 0.0,
            "覆盖率": round(doc_freq[word] / len(notes) * 100, 1) if notes else 0.0,
        })

    return {
        "notes": notes,
        "rows": rows,
        "total_tokens": total_tokens,
        "unique": len(counter),
        "total_chars": total_chars,
        "cat": cat_counter,
        "doc_freq": doc_freq,
        "counter": counter,
    }


def print_console(rep):
    """在屏幕上打一份能直接读的报告"""
    notes = rep["notes"]
    print("=" * 64)
    print("客服留言关键词报告")
    print("=" * 64)
    print("留言 %d 条 ｜ 有效字数 %d ｜ 关键词 %d 个 ｜ 去重后 %d 个"
          % (len(notes), rep["total_chars"], rep["total_tokens"], rep["unique"]))
    print("平均每条 %d 字、%.1f 个关键词"
          % (rep["total_chars"] / len(notes), rep["total_tokens"] / len(notes)))
    print()

    print("-" * 64)
    print("Top %d 关键词" % TOP_N)
    print("-" * 64)
    print("%-10s %6s %8s %8s" % ("词", "次数", "占比", "覆盖率"))
    for r in rep["rows"]:
        print("%-10s %6d %7.1f%% %7.1f%%" % (r["词"], r["次数"], r["占比"], r["覆盖率"]))

    top10 = sum(r["次数"] for r in rep["rows"][:10])
    print("Top10 累计占全部关键词的 %.1f%%" % (top10 / rep["total_tokens"] * 100))
    print()

    print("-" * 64)
    print("留言分类")
    print("-" * 64)
    for cat, n in rep["cat"].most_common():
        print("%-8s %2d 条  %5.1f%%" % (cat, n, n / len(notes) * 100))
    print()

    print("-" * 64)
    print("逐条明细")
    print("-" * 64)
    for n in notes:
        print("%s [%s] %s" % (n["id"], n["cat"], "／".join(n["tokens"])))


def write_csv(rep, path="词频表.csv"):
    """给 Excel 看的表：必须 utf-8-sig + newline=''"""
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["排名", "词", "次数", "占比(%)", "覆盖率(%)"])
        for i, r in enumerate(rep["rows"], start=1):
            w.writerow([i, r["词"], r["次数"], r["占比"], r["覆盖率"]])
    return path


def write_markdown(rep, path="词频报告.md"):
    """给人看的报告：Markdown 表格，可直接贴到文档/邮件里"""
    lines = []
    lines.append("# 客服留言关键词报告")
    lines.append("")
    lines.append("- 留言条数：%d" % len(rep["notes"]))
    lines.append("- 有效字数：%d" % rep["total_chars"])
    lines.append("- 关键词总数：%d（去重后 %d）" % (rep["total_tokens"], rep["unique"]))
    lines.append("")
    lines.append("## 一、Top %d 关键词" % TOP_N)
    lines.append("")
    lines.append("| 排名 | 词 | 次数 | 占比 | 覆盖率 |")
    lines.append("|---|---|---|---|---|")
    for i, r in enumerate(rep["rows"], start=1):
        lines.append("| %d | %s | %d | %.1f%% | %.1f%% |"
                     % (i, r["词"], r["次数"], r["占比"], r["覆盖率"]))
    lines.append("")
    lines.append("## 二、留言分类")
    lines.append("")
    lines.append("| 类别 | 条数 | 占比 |")
    lines.append("|---|---|---|")
    for cat, n in rep["cat"].most_common():
        lines.append("| %s | %d | %.1f%% |" % (cat, n, n / len(rep["notes"]) * 100))
    lines.append("")
    lines.append("## 三、结论")
    lines.append("")
    top = rep["rows"][0]
    worst = rep["cat"].most_common(1)[0]
    lines.append("1. 最热的词是「%s」，出现 %d 次，%d 条留言里有 %.1f%% 提到它。"
                 % (top["词"], top["次数"], len(rep["notes"]), top["覆盖率"]))
    lines.append("2. 最大的问题是「%s」，占 %d/%d 条。"
                 % (worst[0], worst[1], len(rep["notes"])))
    lines.append("3. Top10 关键词覆盖了全部关键词的 %.1f%%，剩下的是长尾。"
                 % (sum(r["次数"] for r in rep["rows"][:10]) / rep["total_tokens"] * 100))
    lines.append("")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def write_json(rep, path="词频报告.json"):
    """给程序读的：整包搬运，结构不丢"""
    data = {
        "生成时间": "2026-12-10",
        "留言条数": len(rep["notes"]),
        "有效字数": rep["total_chars"],
        "关键词总数": rep["total_tokens"],
        "去重词数": rep["unique"],
        "词频": rep["rows"],
        "分类": dict(rep["cat"]),
        "明细": [{"id": n["id"], "类别": n["cat"], "词": n["tokens"]} for n in rep["notes"]],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def main():
    notes = load_notes(SRC_DIR)
    if not notes:
        print("没有读到任何留言，先跑 day16_make_notes.py 造数据")
        return
    rep = build_report(notes)
    print_console(rep)
    print()
    print("已写出：", write_csv(rep), "/", write_markdown(rep), "/", write_json(rep))


if __name__ == "__main__":
    main()
```

**真实输出：**

```
================================================================
客服留言关键词报告
================================================================
留言 12 条 ｜ 有效字数 220 ｜ 关键词 48 个 ｜ 去重后 36 个
平均每条 18 字、4.0 个关键词

----------------------------------------------------------------
Top 15 关键词
----------------------------------------------------------------
词              次数       占比      覆盖率
退款              6    12.5%    41.7%
团长              3     6.2%    25.0%
苹果              3     6.2%    16.7%
自提点             3     6.2%    16.7%
配送              2     4.2%    16.7%
什么时候            1     2.1%     8.3%
坏果              1     2.1%     8.3%
烂了              1     2.1%     8.3%
蔬菜              1     2.1%     8.3%
新鲜              1     2.1%     8.3%
缺货              1     2.1%     8.3%
提前              1     2.1%     8.3%
太远              1     2.1%     8.3%
包装              1     2.1%     8.3%
压坏              1     2.1%     8.3%
Top10 累计占全部关键词的 45.8%

----------------------------------------------------------------
留言分类
----------------------------------------------------------------
退款诉求      5 条   41.7%
配送问题      4 条   33.3%
商品质量      2 条   16.7%
服务态度      1 条    8.3%

----------------------------------------------------------------
逐条明细
----------------------------------------------------------------
2026-11-01_001 [配送问题] 团长／苹果／什么时候／自提点
2026-11-01_002 [退款诉求] 坏果／烂了／退款
2026-11-02_003 [商品质量] 蔬菜／新鲜／团长
2026-11-02_004 [退款诉求] 缺货／提前／退款
2026-11-03_005 [配送问题] 自提点／太远／自提点
2026-11-03_006 [退款诉求] 苹果／包装／苹果／压坏／退款
2026-11-04_007 [服务态度] 团长／回复／很快／服务／很好／点赞
2026-11-04_008 [退款诉求] 订单／鸡蛋／补发／退款
2026-11-05_009 [配送问题] 配送／太慢／凉了
2026-11-05_010 [商品质量] 水果／质量／一般／价格／便宜
2026-11-06_011 [退款诉求] 退款／到账／退款／没动静
2026-11-06_012 [配送问题] 建议／无接触／配送／小区／门口

已写出： 词频表.csv / 词频报告.md / 词频报告.json
```

**这份报告，你现在可以原封不动发给老板了。** 因为它每一行都有出处，每一个数字都能被追问。

**逐段拆解（这是本课最该看的部分）：**

**（1）`from day16_clean import clean_text, tokenize, STOPWORDS`**

第 12 课的模块知识，第一次用在"自己写的项目"上。**注意这不是"炫技"，是必需品**：`day16_check.py` 也要用同样的 `clean_text` 和 `tokenize`。如果复制一份过去，哪天改了分词规则，两处不一致，自检就会假报错。**一份代码、两个地方用 = import，不是复制。**

**（2）`load_notes` 里的两行过滤**

```python
if not name.lower().endswith(".txt"):   # 过滤掉 说明.md 之类
    continue
```

`name.lower()` 先转小写，再 `endswith(".txt")` 判断。为什么先 lower？因为可能出现 `001.TXT`（大写扩展名），不转小写就漏了。**这是第 11 课 `endswith` + `lower` 的组合用法。**

`continue` 是"跳过这一个，继续下一个文件"（第 4 课学的）。写 `break` 就完蛋——遇到 `说明.md` 直接整个循环停掉，后面 6 条留言全漏。

**（3）`sorted(os.listdir(folder))` 为什么要 sorted**

`os.listdir` 返回的顺序是**操作系统给的，不保证**。今天跑是这个顺序，明天可能变。加了 `sorted` 之后，每次都按文件名字典序，**结果永远一样**。第 14 课讲"`sorted(os.listdir())` 保证可复现"，同一个道理。

**为什么这件事重要？** 因为你的报告要给别人看，别人可能会重跑一遍对账。如果两次顺序不同，"第 3 名是苹果还是自提点"就可能变，看起来像 bug。**可复现性（reproducibility）是数据工作的底线。**

**（4）`build_report` 里的四个累加器**

```python
counter = Counter()      # 词 → 总次数
doc_freq = Counter()     # 词 → 出现在几条留言里（覆盖率用）
cat_counter = Counter()  # 类别 → 条数
total_chars = 0
```

**四个变量，四个"账本"，互不干扰。** 这个模式你在第 4 课（余额 / 已花 / 件数）和第 13 课（按日期分组）都见过。**一次遍历、多个账本同时记账**，是数据处理的标准写法——比"遍历四遍"快四倍，也更不容易写错。

**（5）`n["chars"] = len(text.replace(" ", ""))` 这一行有讲究**

为什么要 `replace(" ", "")` 再去 `len`？因为 `clean_text` 把标点换成了空格，如果直接数字符，**空格也被算进字数了**。而"有效字数"应该是"真正有内容的字数"，不含空格。

对比一下第 1 条留言：**原文 34 个字符**（含两个全角空格、一个句号、一个感叹号、两个问号），清洗后变成 `团长你好 我订的苹果什么时候到 自提点说还没到 等了一天了`——**29 个字符，其中 3 个是空格**，去掉空格只剩 **26 字**。

你看到的报告里"有效字数 220"就是这么来的——**12 条加起来 220 个"有内容的字"**（不含标点、不含空格）。

**这类"口径"问题（算不算空格？算不算标点？）在真实工作里天天吵架。** 唯一的原则：**在报告里写清楚你怎么算的。**

**（6）`rows` 里两个 `round(..., 1)`**

```python
"占比": round(n / total_tokens * 100, 1) if total_tokens else 0.0,
```

`round(x, 1)` 保留一位小数。后面的 `if total_tokens else 0.0` 是**防零除**：万一文件夹是空的，`total_tokens` 是 0，`n / 0` 会报 `ZeroDivisionError`。虽然 `most_common` 在空的情况下不会返回任何行，但**这种"防御性写法"该养成习惯**——你永远不知道哪天数据会空。

**（7）`print_console` 里的格式化**

```python
print("%-10s %6s %8s %8s" % ("词", "次数", "占比", "覆盖率"))
```

`%-10s` = 左对齐占 10 格；`%6d` = 右对齐占 6 格。**为什么要手工对齐？** 因为第 15 课讲过的坑：**中文字符在终端里占 2 格，但 `%10s` 只按 1 格算**，所以表头会对不齐。

你看真实输出里就是这样：

```
词              次数       占比      覆盖率
退款              6    12.5%    41.7%
```

"退款"（2 个汉字 = 4 格宽）后面跟了 6 个空格，而"词"（1 个汉字 = 2 格宽）后面跟了 14 个空格——**数字列是齐的，中文列是歪的**。

**这不是 bug，是终端的显示特性。** 三种处理办法：① 忍了（大多数人这么干）；② 用第 15 课的中文宽度算法自己补空格；③ 干脆输出成表格文件（CSV/Markdown），让别人用 Excel 看。**本课选 ③——所以有了下面三个文件。**

**（8）`write_csv` 的两个参数**

```python
with open(path, "w", encoding="utf-8-sig", newline="") as f:
```

- `utf-8-sig`：第 11 课学的，让 Excel 打开中文不乱码（BOM 告诉 Excel"我是 UTF-8"）。
- `newline=""`：**不加这个，Windows 上 CSV 每行之间会多一个空行。** 因为 `csv` 模块自己会写 `\r\n`，而 Python 的文本模式又会把 `\n` 转成 `\r\n`，两边一叠加就变 `\r\r\n`。`newline=""` 是关掉 Python 的自动转换，让 `csv` 自己管。

**这两个参数，写 CSV 时永远一起写。** 记住这个组合：`encoding="utf-8-sig", newline=""`。

**（9）`write_markdown` 里的"结论"三条**

```python
lines.append("1. 最热的词是「%s」，出现 %d 次，%d 条留言里有 %.1f%% 提到它。")
lines.append("2. 最大的问题是「%s」，占 %d/%d 条。")
lines.append("3. Top10 关键词覆盖了全部关键词的 %.1f%%，剩下的是长尾。")
```

**这三行是全课最值钱的三行代码。** 为什么？因为——

> **表格是"数据"，结论是"信息"。老板要的是信息。**

一份只有表格的报告，老板要自己看完 15 行才能得出"退款最多"；一份带结论的报告，老板三秒钟就知道该干什么。**写程序的人如果只交表格，等于把最费脑子的活留给了老板。**

而且注意这三条结论是**程序算出来的**，不是手写的——换一批数据，结论自动跟着变。**这才是"自动化报告"和"手工报告"的本质区别。**

**（10）`write_json` 里为什么又存一遍**

CSV 给 Excel 看，Markdown 给人看，JSON 给**下一个程序**读。

想象下周你要做"退款类留言的情感分析"，或者要把这份统计接到公司看板上——**读 JSON 是最省事的**（第 10 课：类型保真、加字段不用改代码）。

**同一份数据、三种格式，各服务一种读者。** 这是数据交付的标准做法，不是重复劳动。

### 5.4 回读自检：`day16_check.py`

```python
# -*- coding: utf-8 -*-
"""
day16_check.py —— 回读自检：机器查"对不对"
运行：python day16_check.py
思路：不看生成时的变量，重新把三个文件读回来，一条条对账
"""
import os
import csv
import json

from day16_clean import clean_text, tokenize
from day16_report import load_notes, build_report, SRC_DIR, TOP_N

ok, bad = 0, 0


def check(name, cond, detail=""):
    global ok, bad
    if cond:
        ok += 1
        print("[通过] %s %s" % (name, detail))
    else:
        bad += 1
        print("[失败] %s %s" % (name, detail))


# ---------- 0. 先重算一份"标准答案" ----------
notes = load_notes(SRC_DIR)
rep = build_report(notes)
print("重算：%d 条留言 / %d 个关键词 / %d 个去重词"
      % (len(notes), rep["total_tokens"], rep["unique"]))
print()

# ---------- 1. CSV 检查 ----------
rows = []
with open("词频表.csv", encoding="utf-8-sig") as f:
    for r in csv.reader(f):
        rows.append(r)
check("CSV 行数 = 表头 + %d 行" % TOP_N, len(rows) == TOP_N + 1, "实际 %d 行" % len(rows))
check("CSV 表头正确", rows[0] == ["排名", "词", "次数", "占比(%)", "覆盖率(%)"], str(rows[0]))
check("CSV 第 1 名是退款且 6 次", rows[1][1] == "退款" and rows[1][2] == "6", str(rows[1]))
check("CSV 次数是递减的",
      all(int(rows[i][2]) >= int(rows[i + 1][2]) for i in range(1, len(rows) - 1)))
check("CSV 没有 BOM 残留在第一格", rows[0][0] == "排名", repr(rows[0][0]))

# ---------- 2. JSON 检查 ----------
data = json.load(open("词频报告.json", encoding="utf-8"))
check("JSON 留言条数 = 12", data["留言条数"] == 12, str(data["留言条数"]))
check("JSON 词频条数 = %d" % TOP_N, len(data["词频"]) == TOP_N)
check("JSON 分类合计 = 12", sum(data["分类"].values()) == 12, str(data["分类"]))
check("JSON 词频与 CSV 一致",
      [d["词"] for d in data["词频"]] == [r[1] for r in rows[1:]])
check("JSON 明细条数 = 12", len(data["明细"]) == 12)

# ---------- 3. 业务口径检查 ----------
check("分类合计 = 留言条数",
      sum(rep["cat"].values()) == len(notes),
      "%d vs %d" % (sum(rep["cat"].values()), len(notes)))
check("覆盖率都不超过 100%",
      all(r["覆盖率"] <= 100 for r in rep["rows"]))
check("Top 次数之和 ≤ 关键词总数",
      sum(r["次数"] for r in rep["rows"]) <= rep["total_tokens"],
      "%d ≤ %d" % (sum(r["次数"] for r in rep["rows"]), rep["total_tokens"]))
check("每个词都出现在至少一条留言里",
      all(rep["doc_freq"][r["词"]] >= 1 for r in rep["rows"]))

# ---------- 4. 残留脏东西检查（最容易漏的一关） ----------
DIRTY = "，。！？；：、“”‘’（）　 \n\t"
bad_tokens = []
for n in notes:
    for t in n["tokens"]:
        if any(ch in DIRTY for ch in t):
            bad_tokens.append((n["id"], t))
check("关键词里没有标点/空格残留", len(bad_tokens) == 0, str(bad_tokens[:3]))
check("关键词没有单字",
      all(len(t) >= 2 for n in notes for t in n["tokens"]))

# ---------- 5. 幂等检查：同一份数据跑两次结果一样 ----------
rep2 = build_report(load_notes(SRC_DIR))
check("跑两次结果一致（幂等）", rep2["rows"] == rep["rows"])

print()
print("=" * 50)
print("自检结果：通过 %d 项，失败 %d 项" % (ok, bad))
print("=" * 50)
```

**真实输出：**

```
重算：12 条留言 / 48 个关键词 / 36 个去重词

[通过] CSV 行数 = 表头 + 15 行 实际 16 行
[通过] CSV 表头正确 ['排名', '词', '次数', '占比(%)', '覆盖率(%)']
[通过] CSV 第 1 名是退款且 6 次 ['1', '退款', '6', '12.5', '41.7']
[通过] CSV 次数是递减的 
[通过] CSV 没有 BOM 残留在第一格 '排名'
[通过] JSON 留言条数 = 12 12
[通过] JSON 词频条数 = 15 
[通过] JSON 分类合计 = 12 {'配送问题': 4, '退款诉求': 5, '商品质量': 2, '服务态度': 1}
[通过] JSON 词频与 CSV 一致 
[通过] JSON 明细条数 = 12
[通过] 分类合计 = 留言条数 12 vs 12
[通过] 覆盖率都不超过 100% 
[通过] Top 次数之和 ≤ 关键词总数 27 ≤ 48
[通过] 每个词都出现在至少一条留言里 
[通过] 关键词里没有标点/空格残留 []
[通过] 关键词没有单字 
[通过] 跑两次结果一致（幂等）

==================================================
自检结果：通过 17 项，失败 0 项
==================================================
```

**自检的核心思想只有一句：不看内存里的变量，重新把文件读回来对账。**

为什么要这样？因为"内存里对"不等于"文件里对"。可能 `write_csv` 少写了一行、可能 `json.dump` 漏了个字段、可能 BOM 让第一格变成 `\ufeff排名`。**只有回读，才验证了"交付物"本身。**

**七类检查，每一类都在防一种真实事故：**

| 检查 | 防什么事故 |
|---|---|
| CSV 行数 = 表头 + 15 | 少写一行 / 多写一行 |
| 表头完全相等 | 改字段名时漏改一处 |
| 第 1 名是退款且 6 次 | 排序写反 / 取错列 |
| 次数递减 | `sorted` 忘了 `reverse=True` |
| 第一格没有 BOM 残留 | 用 `utf-8` 而不是 `utf-8-sig` 读回来 |
| 分类合计 = 条数 | 有留言被漏分类（`if/elif` 少一个分支） |
| 关键词没有标点残留 | `clean_text` 漏了一种标点 |

**特别讲两个：**

**① `check("CSV 没有 BOM 残留在第一格", rows[0][0] == "排名")`**

用 `encoding="utf-8-sig"` 读，BOM 会被自动吃掉，第一格就是干净的"排名"。如果误写成 `encoding="utf-8"` 读，第一格会变成 `'\ufeff排名'`，这个检查立刻失败。**这就是"用一个检查，同时验证了写和读两侧的编码"。**

**② `check("跑两次结果一致（幂等）", rep2["rows"] == rep["rows"])`**

**幂等（idempotent）= 同一个操作执行一次和执行多次，结果一样。** 第 13 课讲过"整理完再跑预览会提示没有可处理的图片"，那就是幂等。

这里验证的是"重算一遍结果相同"。为什么可能不同？因为 `os.listdir` 顺序不定、因为 `Counter` 的遍历顺序、因为随机数。**幂等是"能反复跑"的前提**——不能反复跑的程序，你不敢改，也不敢重跑。

**注意 `27 ≤ 48` 这个数字。** Top15 的次数加起来只有 27，总词数是 48。差的 21 次在哪？在 Top15 之外的长尾里。**这说明"看 Top15 就掌握了全部"是错觉**——这也是后面要讲的"长尾"。

### 5.5 六个报错现场：`day16_errors.py`

```python
# -*- coding: utf-8 -*-
"""
day16_errors.py —— 五个真实报错现场 + 一个"不报错但结果错"的坑
运行：python day16_errors.py
每个现场都用 try/except 抓住，把真实的报错原文打出来
"""
import os
import traceback

LINE = "=" * 64


def show(title, func):
    print(LINE)
    print(title)
    print(LINE)
    try:
        func()
        print("（居然没报错——这本身就是要警惕的信号）")
    except Exception as e:
        print("报错类型：", type(e).__name__)
        print("报错原文：", e)
    print()


# ---------- 坑 A：编码不对 ----------
def a():
    with open(os.path.join("留言", "2026-11-03_006.txt"), encoding="utf-8") as f:
        f.read()


show("坑 A  用 utf-8 去读 GBK 文件", a)


# ---------- 坑 B：路径不存在 ----------
def b():
    for name in os.listdir("留言记录"):
        print(name)


show("坑 B  文件夹名字写错（留言记录 不存在）", b)


# ---------- 坑 C：None 调方法 ----------
def c():
    text = None                      # 相当于 JSON 里的 null
    return text.replace("，", " ")   # 少了 if text is None 的防御


show("坑 C  忘了 None 防御，直接 .replace()", c)


# ---------- 坑 D：普通字典取不存在的键 ----------
def d():
    counts = {"苹果": 3, "退款": 6}
    print(counts["西瓜"])


show("坑 D  用普通字典取一个没出现过的词", d)


# ---------- 坑 E：参数写错 ----------
def e():
    from day16_clean import tokenize
    tokenize("坏果太多了", mode="wordd")


show("坑 E  分词模式拼错一个字母", e)


# ---------- 坑 F：不报错但结果错（最危险） ----------
print(LINE)
print("坑 F  BOM 头：不报错，但字数和判断全被带偏")
print(LINE)
path = os.path.join("留言", "2026-11-05_009.txt")
with open(path, encoding="utf-8") as f:          # 故意用 utf-8，不是 utf-8-sig
    text = f.read()
print("前 3 个字符的编码：", [hex(ord(ch)) for ch in text[:3]])
print("开头是不是 BOM ：", text.startswith("\ufeff"))
print("文本长度        ：", len(text), "（比真实字数多 1）")
print("以『配送』开头吗：", text.startswith("配送"), "← 明明是配送开头，却判 False")
from day16_clean import tokenize
print("按字切前 3 个   ：", tokenize(text, "char")[:3], "← 字频表里混进一个看不见的字符")
print("按词切          ：", tokenize(text))
print("→ 关键词层面侥幸没坏（未知字符被当单字丢掉），")
print("  但字数统计 +1、开头判断失败、字频表里多一个幽灵字符——")
print("  这类错误程序一声不响，只能靠自检或肉眼看出来")
```

**真实输出（报错原文一字未改）：**

```
================================================================
坑 A  用 utf-8 去读 GBK 文件
================================================================
报错类型： UnicodeDecodeError
报错原文： 'utf-8' codec can't decode byte 0xb9 in position 2: invalid start byte

================================================================
坑 B  文件夹名字写错（留言记录 不存在）
================================================================
报错类型： FileNotFoundError
报错原文： [WinError 3] 系统找不到指定的路径。: '留言记录'

================================================================
坑 C  忘了 None 防御，直接 .replace()
================================================================
报错类型： AttributeError
报错原文： 'NoneType' object has no attribute 'replace'

================================================================
坑 D  用普通字典取一个没出现过的词
================================================================
报错类型： KeyError
报错原文： '西瓜'

================================================================
坑 E  分词模式拼错一个字母
================================================================
报错类型： ValueError
报错原文： mode 只能是 word / char / bigram，收到：wordd

================================================================
坑 F  BOM 头：不报错，但字数和判断全被带偏
================================================================
前 3 个字符的编码： ['0xfeff', '0x914d', '0x9001']
开头是不是 BOM ： True
文本长度        ： 33 （比真实字数多 1）
以『配送』开头吗： False ← 明明是配送开头，却判 False
按字切前 3 个   ： ['\ufeff', '配', '送'] ← 字频表里混进一个看不见的字符
按词切          ： ['配送', '太慢', '凉了']
→ 关键词层面侥幸没坏（未知字符被当单字丢掉），
  但字数统计 +1、开头判断失败、字频表里多一个幽灵字符——
  这类错误程序一声不响，只能靠自检或肉眼看出来
```

**坑 F 特别值得说，因为它的结论和我们"想当然"的不一样。**

我原本以为"BOM 会让 `配送` 变成 `\ufeff配送`，于是词典匹配不上，`配送` 就丢了"。**实测结果是：`配送` 没丢。**

为什么？因为最大匹配遇到 `\ufeff` 这个不认识的字符时，会把它当单字切出来（`\ufeff`），然后往后走一个字，从"配"开始重新匹配，`配送` 就正常切出来了。最后那个 `\ufeff` 单字被 `is_meaningful` 过滤掉——**误打误撞救回来了。**

**但伤害是真实的，只是藏在别处：**

| 伤害 | 表现 |
|---|---|
| 字数统计偏大 | 长度 33 而不是 32 |
| 开头判断失效 | `text.startswith("配送")` 返回 `False` |
| 字频表被污染 | 按字切时出现 `'\ufeff'` 这个"词" |

**这件事的教学价值在于：不要相信"我以为"。** 你以为会崩的地方，程序可能悄悄绕过去了；你以为没事的地方，数字可能已经错了。**唯一可靠的办法是实跑 + 自检 + 打开文件肉眼看。**

---

## 六、数学小灶：这一课的六个算式，全部摊开算

你数学弱，所以这一节不跳步。每一个百分比，我都把除法写出来。

### 算式 1：占比 = 次数 ÷ 总词数 × 100

"退款"出现 6 次，总词数 48。

```
6 ÷ 48 = 0.125
0.125 × 100 = 12.5%
```

报告里写 `12.5%`。**先除后乘**——先算出"占几成"（0.125，也就是 12.5 成里的 1.25 成），再乘 100 换成百分号。也可以理解成"6 里面有几个 48 的百分之一"。

"团长"3 次：`3 ÷ 48 = 0.0625` → `6.25%` → 四舍五入一位 → **6.2%**。

### 算式 2：覆盖率 = 含该词的条数 ÷ 总条数 × 100

"退款"出现在 5 条留言里（002、004、006、008、011），总条数 12。

```
5 ÷ 12 = 0.41666...
0.41666 × 100 = 41.666...%
四舍五入到一位 → 41.7%
```

**注意：6 次 ≠ 5 条。** 011 那条"退款到账了吗？昨天申请的退款到现在没动静"里"退款"出现了 **2 次**，所以 6 次分布在 5 条留言里。

这就是零件 6 讲的：**次数和条数是两个东西。**

### 算式 3：为什么"苹果"3 次却只有 16.7%

```
次数：3（001 一次、006 两次）
条数：2（001、006）
覆盖率：2 ÷ 12 = 0.16666 → 16.7%
```

**3 次只落在 2 条留言上。** 如果只看次数，你会以为"苹果"比"自提点"（也是 3 次）更普遍——其实两者一样，都只有 2 条留言提到。**但"自提点"的覆盖率也是 16.7%，因为 005 那条里"自提点"也出现了 2 次**（"自提点太远了，能不能换一个近一点的自提点"）。

**两个词都是"3 次 / 2 条"，一个说苹果，一个说自提点。这就是"次数"掩盖真相的活例子。**

### 算式 4：平均数

```
平均每条字数 = 220 ÷ 12 = 18.333... → 报告写 18 字
平均每条关键词 = 48 ÷ 12 = 4.0 个
```

**为什么 18.333 写成 18 而不是 18.3？** 因为字数必须是整数（没有"0.3 个字"）。所以这里用 `int` 效果（`%d` 格式化），小数直接砍掉。**但"平均每条关键词 4.0"保留一位**，因为 4.0 和 4 在这里表达的是"精确到 4"和"约等于 4"，语义不同。

**这不是数学问题，是"这个数字该怎么呈现"的问题。** 字数报整数、比率报一位小数、钱报两位小数——**行业惯例，跟着走就对了。**

### 算式 5：Top10 累计占比 45.8%

Top10 的次数：6 + 3 + 3 + 3 + 2 + 1 + 1 + 1 + 1 + 1 = **22**

```
22 ÷ 48 = 0.458333... → 45.8%
```

**45.8% 这个数字说明了什么？**

说明 **Top10 这十个词，只覆盖了全部关键词出现的 45.8%**。剩下 54.2% 的次数，散落在 **26 个只出现 1 次的词**里（48 - 22 = 26 次，36 - 10 = 26 个词）。

**这就是"长尾"（long tail）。** 画成图是这样：

```
次数
 6 |█
 3 |███
 2 |█
 1 |██████████████████████████   ← 26 个词，每个 1 次
   +---------------------------
     退款 团长 苹果 自提点 配送 ...（长尾）
```

**为什么长尾这么重？因为语料太小（12 条 / 48 个词）。** 语料一大，头部会变厚（常见词反复出现），长尾占比会下降。但<strong>"头部少数词占大头"这个规律，在任何真实语料里都成立</strong>——这就是著名的"二八定律"在文本上的体现。

**对你的实际意义：** 分析 1200 条留言时，Top20 的词可能覆盖 60%~70%，**看 Top20 就能抓住主要矛盾**；但**长尾里藏着"具体问题"**（比如"冰箱"只出现 1 次，但那是一个大件投诉）。**头部看趋势，长尾看个案。**

### 算式 6：分类占比，四个数加起来必须是 100%

```
退款诉求 5 条 → 5 ÷ 12 = 41.666... → 41.7%
配送问题 4 条 → 4 ÷ 12 = 33.333... → 33.3%
商品质量 2 条 → 2 ÷ 12 = 16.666... → 16.7%
服务态度 1 条 → 1 ÷ 12 =  8.333... →  8.3%

41.7 + 33.3 + 16.7 + 8.3 = 100.0 ✓
```

**这次正好凑成 100.0%，是运气。** 三个数各舍掉 0.0333，加起来舍掉 0.1，而 41.7+33.3+16.7+8.3 刚好补回来。

**换成别的数据，很可能算出 99.9% 或 100.1%。** 那不是错，是四舍五入的正常现象（第 14 课讲占比合计 100.01% 时说过）。**如果老板问"为什么不是 100"，你就答"四舍五入，原始数据是精确的"。**

**但有一个真错误要防：分类条数加起来必须等于总条数。** 5+4+2+1 = 12 ✓。如果算出 11 或 13，说明有留言被漏掉或被重复分类——这正是 `day16_check.py` 里 `check("分类合计 = 留言条数")` 要抓的。

---

## 七、英语小灶：这一课的高频词，认脸就行

| 英文 | 读音提示 | 中文 | 在哪出现 |
|---|---|---|---|
| token | /ˈtoʊkən/ 偷肯 | 词元／切出来的一个词 | `tokenize` 的返回值 |
| tokenize | /ˈtoʊkənaɪz/ 偷肯奈兹 | 分词（切成词元） | 函数名 |
| corpus | /ˈkɔːrpəs/ 靠泼斯 | 语料库（一堆待分析的文本） | 12 条留言就是一个 corpus |
| stopword | /ˈstɑːpwɜːrd/ 斯道普沃德 | 停用词 | `STOPWORDS`、`停用词.txt` |
| dictionary | /ˈdɪkʃəneri/ 迪克舍纳瑞 | 词典 | `WORD_DICT` |
| n-gram | /en ɡræm/ 恩格拉姆 | n 元组（相邻 n 个字拼一起） | 2-gram、3-gram |
| frequency | /ˈfriːkwənsi/ 弗瑞昆西 | 频率／次数 | 词频统计 |
| coverage | /ˈkʌvərɪdʒ/ 卡沃瑞吉 | 覆盖率 | 报告里的"覆盖率"列 |
| bag of words | /bæɡ əv wɜːrdz/ 拜格 欧夫 沃兹 | 词袋（只数次数、不管顺序） | 零件 8 |
| Counter | /ˈkaʊntər/ 考恩特 | 计数器 | `from collections import Counter` |
| most_common | /moʊst ˈkɑːmən/ 摩斯特 卡门 | 最常见的（前 n 个） | `c.most_common(15)` |
| rank | /ræŋk/ 软克 | 排名 | CSV 的"排名"列 |
| long tail | /lɔːŋ teɪl/ 朗 泰尔 | 长尾（大量低频项） | 算式 5 |
| normalize | /ˈnɔːrməlaɪz/ 诺默莱兹 | 归一化／标准化 | `clean_text` 干的事 |
| punctuation | /ˌpʌŋktʃuˈeɪʃn/ 庞克丘埃申 | 标点符号 | `CN_PUNCT` / `EN_PUNCT` |
| encoding | /ɪnˈkoʊdɪŋ/ 因扣丁 | 编码 | `read_text_safe` |
| BOM | /biː oʊ em/ 比欧艾姆 | 字节顺序标记（文件开头三个隐形字节） | `utf-8-sig` |
| idempotent | /ˌaɪdəmˈpoʊtnt/ 艾登波腾特 | 幂等的（跑一次和跑多次结果一样） | 自检最后一项 |
| delimiter | /dɪˈlɪmɪtər/ 迪利米特 | 分隔符 | CSV 的逗号 |

**三个词根帮你记：**

- `token` 本意是"代币/筹码"——**一个词就是一枚筹码**，切词就是"把句子换成一把筹码"。
- `corpus` 是拉丁语"身体"——**语料库就是"文本的身体"**，一堆文本的集合。
- `-ize` 结尾 = "使……化"：`tokenize` 使成词元、`normalize` 使标准化。**看到 `-ize` 就知道是"动词，做某个转换"。**

---

## 八、报错急救表（全部为真实报错原文）

| # | 报错原文 | 真实原因 | 怎么修 |
|---|---|---|---|
| 1 | `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb9 in position 2: invalid start byte` | 用 `utf-8` 读 GBK 文件 | 用 `read_text_safe`（三种编码轮着试）；或 `encoding="gbk"` |
| 2 | `FileNotFoundError: [WinError 3] 系统找不到指定的路径。: '留言记录'` | 文件夹名写错，或不在 `code/` 目录下运行 | `print(os.getcwd())` 看当前在哪；`os.path.exists` 先问 |
| 3 | `AttributeError: 'NoneType' object has no attribute 'replace'` | 传进来的是 `None`（空单元格/JSON null），没做防御 | `clean_text` 第一行 `if text is None: return ""` |
| 4 | `KeyError: '西瓜'` | 用**普通字典**取不存在的键 | 改 `Counter`（给 0）或 `d.get("西瓜", 0)` |
| 5 | `ValueError: mode 只能是 word / char / bigram，收到：wordd` | 参数拼错 | 这是**我们故意写的报错**，把可选值列出来 |
| 6 | `TypeError: unhashable type: 'list'` | `tokens.append(列表)` 而不是 `extend`，列表套列表进了 `Counter` | 改 `extend` |
| 7 | `ZeroDivisionError: division by zero` | 文件夹是空的，`total_tokens` 为 0 | `x if total_tokens else 0.0` |
| 8 | `TypeError: sequence item 0: expected str instance, int found` | `" ".join()` 里混了数字 | 先 `str()` |
| 9 | `ModuleNotFoundError: No module named 'day16_clean'` | 不在 `code/` 目录下运行，找不到同目录模块 | `cd` 到 `code/` 再跑 |
| 10 | 程序跑完**没有报错，但报告是空的** | ① 扩展名过滤太严（`.TXT`）② 路径错但 `listdir` 返回空 ③ `is_meaningful` 过滤太狠 | 先 `print(len(notes))`，再逐层打印中间结果 |

**第 10 条最重要。** 前面九条都会"喊"，第十条不喊——**它静静地给你一份空报告，你还以为"这周顾客没什么意见"。**

排查顺序固定三步：

1. `print(len(notes))` → 0？说明读文件那步就废了（路径 / 扩展名 / 编码）
2. `print(notes[0]["tokens"])` → 空？说明分词或过滤太狠（词典没命中 / 停用词表误杀）
3. `print(counter.most_common(3))` → 空？说明 `update` 没执行（缩进错了，写进 `if` 里了）

**"先看数据有没有进来，再看数据对不对"——这个排查顺序能省你一半时间。**

---

## 九、五个高频坑，对照着记

| # | 坑 | 错误写法 | 正确写法 | 后果 |
|---|---|---|---|---|
| 1 | 用 `split()` 切中文 | `text.split()` | `max_match()` / `jieba.cut()` | 整句变 1 个词，报告全废 |
| 2 | 最大匹配从短往长试 | `range(1, max_len+1)` | `range(max_len, 0, -1)` | 长词永远切不出来 |
| 3 | `append` 当 `extend` | `tokens.append(max_match(c))` | `tokens.extend(...)` | 列表套列表，`Counter` 崩 |
| 4 | 次数和条数混着用 | `doc_freq.update(n["tokens"])` | `doc_freq.update(set(n["tokens"]))` | 覆盖率虚高，苹果变 25% |
| 5 | 编码顺序反了 | `("gbk", "utf-8")` | `("utf-8-sig", "utf-8", "gbk")` | UTF-8 文件被 GBK 读成乱码，**且不报错** |

**第 5 个坑最阴。** GBK 太宽松，很多 UTF-8 字节它都能"读"出来，只是读成乱码。你不会看到任何报错，只会看到报告里全是"锟斤拷"——**等你发现时，已经分析完了。**

**防它的办法：报告里打印一条样例。** `print(notes[0]["text"])` 一眼就能看出是不是乱码。**"打开看一眼"永远比"相信程序"可靠。**

---

## 十、今日作业

**基础三步（必须做，约 15 分钟）：**

1. **跑通全流程。** 在 `code/` 目录下依次运行 `day16_make_notes.py` → `day16_report.py` → `day16_check.py`。确认看到"自检结果：通过 17 项，失败 0 项"，并用 Excel 打开 `词频表.csv` 确认中文不乱码、没有空行。

2. **改词表，看排名怎么变。** 打开 `停用词.txt`，在末尾加一行 `团长`，重跑 `day16_report.py`。**预期结果（已实测）：**

   - 关键词总数从 48 降到 **45**，去重词数从 36 降到 **35**
   - "团长"从榜上消失
   - "退款"占比从 12.5% 升到 **13.3%**（因为分母变小了：6 ÷ 45）
   - Top10 累计从 45.8% 变成 **44.4%**
   - **分类统计不变**（退款诉求仍 5 条）——想想为什么？

   > 提示：分类用的是 `clean_text` 洗过的**原文**，不是关键词列表。**改停用词只影响"词频"，不影响"分类"。** 这两个是独立的管线。

3. **加一条自己的留言。** 在 `留言/` 里新建 `2026-11-07_013.txt`，写一句你自己的抱怨（比如"团长我订的苹果又坏了，第三次了，必须退款"），重跑报告。观察：它被分到哪一类？"第三次"有没有被识别成关键词？

**进阶两题（选做）：**

4. **把 `TOP_N` 改成 30。** 预期：榜上出现 30 行，累计占比从 45.8% 升到 **87.5%**（已实测），末位是"便宜 1 次 2.1% 8.3%"。**看完之后回答：为什么加到 30 行还没到 100%？**（提示：去重词一共 36 个，还有 6 个没进榜）

5. **挑战：给词典加词。** 现在"你好""第三次""必须"都没被识别。打开 `day16_clean.py` 的 `WORD_DICT`，加进去，重跑，看它们出现在榜上。**然后思考一个问题：如果有一万条留言，词典要写多大？** ——这就是为什么真实项目要用 `jieba`（它的词典有 30 多万条）。

---

## 十一、如果数据量涨到 1200 条：三个升级方向

本课只处理了 12 条。真实场景是 1200 条、甚至 12 万条。**下面三个方向，你现在不用全做，但要知道"路在哪"。**

### 升级 1：性能——从"全读进内存"到"逐条流式"

现在的 `build_report` 是这样：先把所有留言读成一个列表，再遍历。12 条没问题（几十 KB），1200 条也没问题（几 MB）。**但 12 万条就危险了**——每条留言 500 字，12 万条就是 6000 万字，全塞进内存会吃掉几百 MB。

**改造思路：不攒原始文本，只攒计数器。**

```python
# 示意代码（本课未实跑，思路为主）
counter = Counter()
doc_freq = Counter()
for name in sorted(os.listdir(folder)):
    if not name.endswith(".txt"):
        continue
    text = read_text_safe(os.path.join(folder, name))[0]   # 读一条
    tokens = tokenize(text)
    counter.update(tokens)              # 只把"计数"留下
    doc_freq.update(set(tokens))
    # text 和 tokens 出了这轮就被回收，不占内存
```

**关键差别：不再有 `notes` 这个列表。** 每条留言处理完就扔掉，内存占用恒定。代价是**你没法再回头打印"逐条明细"**——所以要明细的话，边处理边写进 CSV，而不是攒到最后。

**这就是"空间换时间"和"时间换空间"的取舍。** 12 条的时候随便写；12 万条的时候必须选。

### 升级 2：同义词合并——让"苹果"和"水果"算一家

现在报告里"苹果 3 次""水果 1 次"是两个独立词。但老板心里它们是"水果类"。

**做法：加一张映射表（和第 11 课的规则表一个套路）。**

```python
# 示意代码（本课未实跑）
SYNONYM = {
    "苹果": "水果", "梨": "水果", "橘子": "水果", "香蕉": "水果",
    "坏果": "质量问题", "压坏": "质量问题", "烂了": "质量问题",
}

tokens = [SYNONYM.get(t, t) for t in tokens]   # 有映射就换，没有就原样
```

`SYNONYM.get(t, t)` 的意思是：**表里有就用表里的值，没有就用它自己。** 一行代码完成"归一化"。

**这一步在 NLP 里叫"同义词归一"或"实体对齐"**，是让统计结果"像人想的那样"的关键。不做这一步，你会得到 20 个只出现 1 次的近义词，而它们合起来是 20 次——**看起来是长尾，实际是同一个大问题被切碎了。**

### 升级 3：可视化——让老板三秒看懂

`词频表.csv` 用 Excel 打开后，三步出图：

1. 选中"词"和"次数"两列（按住 Ctrl 选不连续的两列）
2. 插入 → 条形图 → 簇状条形图
3. 右键纵坐标 → 设置坐标轴格式 → 勾选"逆序类别"（让第一名在最上面）

**为什么用条形图不用饼图？** 因为饼图超过 5 个类别就看不清了，而且**人眼比较长度比比较角度准得多**。15 个词用条形图，一眼看出"退款"那根最长。

**这是数据可视化的第一条规矩：想让人比较大小，用长度（条形）；想让人看构成，用面积（饼/堆叠）。**

---

## 十二、自测 6 题（答案就在题下，先自己答再看）

### 第 1 题

对 `要退款苹果` 这句话，分别用 `split()`、按字切、2-gram 处理，各得到什么？哪一种最适合做关键词统计？

**答案：**

- `split()` → `['要退款苹果']`，1 个元素，**完全失效**
- 按字切 → `['要','退','款','苹','果']`，5 个单字，太碎
- 2-gram → `['要退','退款','款苹','苹果']`，4 个二元组，`退款` 和 `苹果` 保住了，但混进 `要退`、`款苹` 两个噪声

**最适合的是"词典最大匹配"**（题里没列，但它是标准答案）：得到 `['退款','苹果']`，`要` 被当单字过滤。**2-gram 是"没有词典时的备选"，不是首选。**

---

### 第 2 题

报告里"苹果"出现 3 次，但覆盖率只有 16.7%。这两个数字矛盾吗？如果老板问"有多少顾客在抱怨苹果"，你该报哪个？

**答案：**

**不矛盾，是两个不同的分母。**

- 3 次 ÷ 48 个总词 = 6.2%（占比，回答"讨论热度"）
- 2 条 ÷ 12 条留言 = 16.7%（覆盖率，回答"影响面"）

矛盾的原因：第 6 条留言"苹果收到了，包装破了，**苹果**压坏了三个"里"苹果"说了 **2 次**，所以 3 次只落在 2 条留言上。

**老板问"多少顾客"，报覆盖率 16.7%（2 个顾客）。** 报"3 次"会让老板以为有 3 个人在抱怨，**这是数据汇报里最容易被抓的错**。

---

### 第 3 题

停用词表为什么放在 `停用词.txt` 里，而不是直接写在 `.py` 代码里？说出两个理由。

**答案：**

1. **改词表不用改代码。** 想屏蔽"团长"，打开 txt 加一行就行，不用碰 `.py`，也不会因为手滑改坏代码。
2. **词表可以复用和替换。** 下一个项目（分析商品评论）直接复制这份表；分析法律文书则换一份完全不同的表——**代码不动，只换数据。**

补充第三个理由：**非程序员也能维护。** 运营同事想加个词，你发他一个 txt 让他自己加，比让他改 Python 安全一百倍。

---

### 第 4 题（报错排查）

运行 `day16_report.py` 报：

```
UnicodeDecodeError: 'utf-8' codec can't decode byte 0xb9 in position 2: invalid start byte
```

这是什么原因？给出两种修法。

**答案：**

**原因**：某个留言文件不是 UTF-8 编码（很可能是 GBK，老 Windows 记事本存的），程序用 `utf-8` 去解码，碰到 `0xb9` 这个字节解不了。

`0xb9` 是 GBK 里"苹"字的一部分——**所以这条报错其实在告诉你"这是一个中文字，但用的不是 UTF-8 表"。**

**修法一（推荐，一劳永逸）**：用 `read_text_safe`，三种编码轮着试：

```python
for enc in ("utf-8-sig", "utf-8", "gbk"):
    try:
        ...
    except UnicodeDecodeError:
        continue
```

**修法二（临时）**：找到那个文件，用记事本打开 → 另存为 → 编码选 UTF-8。

**不推荐的修法**：直接 `errors="ignore"`——**会静默吞掉读不出的字**，报告里少几个词你还不知道。

---

### 第 5 题（报错排查）

报错：

```
AttributeError: 'NoneType' object has no attribute 'replace'
```

在哪一步会出这个错？为什么 `clean_text` 第一行必须写 `if text is None: return ""`？

**答案：**

**出在"清洗"这一步**：`clean_text(None)` 里执行 `None.replace(...)`。`None` 没有 `replace` 方法，所以报 `AttributeError`。

**为什么会有 `None`？** 三个常见来源：

1. 从 JSON 读进来，原文是 `null` → Python 里是 `None`（第 10 课）
2. 从 Excel 读到空单元格 → `None`（第 14 课）
3. 函数某条分支没 `return`，隐式返回 `None`（第 8 课）

**为什么第一行必须防御？** 因为**一条留言的备注是空的，不该让整批 1200 条全部失败**。`return ""` 让空值变成一个"洗过但还是空"的字符串，后面 `tokenize("")` 返回 `[]`，`Counter` 加 0 个词——**流程照常走完，只是这条留言不贡献关键词。**

这叫<strong>"守卫式提前返回"</strong>（第 8 课第 13 条），也是"降级"思想：**坏数据不该炸掉整个流程，只该被安静地跳过。**

---

### 第 6 题（设计题）

自检里有一项"跑两次结果一致（幂等）"。如果一个程序**不**幂等，会带来什么实际麻烦？举一个本课代码里"可能不幂等"的地方。

**答案：**

**不幂等的麻烦：**

1. **不敢重跑。** 报告写错了想重出一份，但怕重跑一次数字就变了——只能手工改，越改越乱。
2. **没法对账。** 同事跑一遍是 A 结果，你跑一遍是 B 结果，谁也说服不了谁。
3. **自动化失效。** 定时任务每天跑一次，结果天天不一样，看板上的曲线毫无意义。

**本课里"可能不幂等"的地方：`os.listdir` 的顺序。**

`os.listdir` 返回的文件顺序由操作系统决定，**不保证稳定**。虽然本课的统计是"求和"，顺序不影响总数，但：

- `most_common` 在**次数相同**时，谁排前面取决于"谁先进入 `Counter`"——顺序变了，第 6 名和第 15 名可能互换。
- 所以代码里写了 `sorted(os.listdir(folder))`，**把顺序钉死**，这才保证了幂等。

**这就是那行 `sorted` 的真正价值**——不是为了好看，是为了"结果可复现"。

---

## 十三、本课小结

### 你学到的 30 个知识点

| # | 知识点 |
|---|---|
| 1 | 中文没有空格，`split()` 只能切出 1 个词 |
| 2 | 中文分词三种土办法：按字 / n-gram / 词典最大匹配 |
| 3 | 按字切适合"字频统计"，不适合关键词 |
| 4 | 2-gram 不会漏真词，但产生大量"半截词"噪声 |
| 5 | 正向最大匹配：从长到短试，命中就切走，都不中退单字 |
| 6 | `range` 必须倒序，这是"最大"二字的体现 |
| 7 | 最大匹配三大毛病：依赖词典、有歧义、不识新词 |
| 8 | `jieba` 是行业标准（本机未装，PyPI SSL 阻断） |
| 9 | 停用词 = 高频但无主题信息的词 |
| 10 | 停用词写进文件，不写进代码 |
| 11 | 停用词表缺失时"降级"而不是崩 |
| 12 | 过滤三件套：长度≥2、非纯数字、非停用词 |
| 13 | `Counter` = 专用计数字典，是 `dict` 的子类 |
| 14 | `c.update(列表)` 批量计数 |
| 15 | `c.most_common(n)` 返回列表套元组 |
| 16 | `Counter` 取不存在的键返回 0，不报 `KeyError` |
| 17 | `sum(c.values())` 是总量，`len(c)` 是种类 |
| 18 | 占比分母是"总词数"，覆盖率分母是"总条数" |
| 19 | `set(tokens)` 让一条留言对每个词只投一票 |
| 20 | 次数 ≠ 覆盖率（苹果 3 次但只有 2 条） |
| 21 | 词袋模型：丢掉顺序，只留计数 |
| 22 | 词袋是"文本→向量"的第一步，NLP 的地基 |
| 23 | 词袋缺陷：`不新鲜` 和 `新鲜` 分不清 |
| 24 | 编码兜底顺序：`utf-8-sig` → `utf-8` → `gbk` |
| 25 | `utf-8-sig` 排第一，因为它兼容有 BOM 和无 BOM |
| 26 | BOM 会静默影响字数、`startswith`、字频表 |
| 27 | `sorted(os.listdir())` 保证结果可复现 |
| 28 | 三份报告：CSV 给 Excel、MD 给人、JSON 给程序 |
| 29 | 报告必须带"结论"，不能只有表格 |
| 30 | 回读自检 + 幂等 = 敢交差的两条底线 |

### 这一课在整条路线上的位置

```
Python 基础（第 1~12 课）
    print/变量 → 列表/for → if → while → 字典 → 字典进阶
    → 通讯录 → 函数 → 文件 → JSON → 字符串 → 模块
         ↓
Python 实战（第 12~16 课）
    ① 批量重命名（第 12、13 课）✅
    ② 批量处理 Excel（第 14 课）✅
    ③ Word 通知单 + 自动发邮件（第 15 课）✅
    ④ 文本清洗与词频统计（第 16 课，本课）✅
         ↓
NLP 入门（下一阶段）
    分词 → 词袋 → 停用词 → 关键词提取 → 简单情感判断
         ↑
    本课已经把"分词 / 词袋 / 停用词 / 词频"四件事全部做了一遍
```

**为什么说这一课是"承上启下"？**

- **承上**：把第 9 课的读文件、第 10 课的 JSON、第 11 课的清洗、第 12 课的模块、第 14 课的表格输出，**全部串成一个完整项目**。这是你第一次写"五个文件协同工作"的程序。
- **启下**：NLP 入门要讲的"分词、词袋、停用词、TF-IDF"，**前三个你今天已经手写过了**。下一阶段只是把它们做得更专业（换 `jieba`、算权重、上模型）。

**一句话总结：**

> **词频统计 = 洗菜（清洗）+ 切菜（分词）+ 挑出烂菜叶（停用词）+ 称重（计数）+ 摆盘（报告）。**
> [第 11 课](/py-tech-stack/11/)洗的是"一棵菜"，本课洗的是"一筐菜"，而且洗完之后**还给你算出了每样菜各多少斤**。

---

## 十四、下一站

**NLP 入门 · 第 1 课：把"词"变成"数"——词袋向量与 TF-IDF**

预告三个问题（本课已经埋好伏笔）：

1. 本课的词袋是 `{词: 次数}`，怎么把它变成**一排数字**（向量），让算法能算？
2. 为什么"退款"比"这个"重要？——**TF-IDF 就是给词加权重**，让高频废话自动降权。
3. 怎么判断一条留言是"好评"还是"差评"？——**情感词典 + 打分**，本课的"规则表"就是它的雏形。

**下节课你会用到今天写的 `day16_clean.py`，一个字都不用改，直接 import。** 这就是把代码写成"工具箱"的好处。

---

*本课全部代码在本机 Python 3.10.0 实跑验证，文中输出与真实输出逐字一致。*
*数据文件：`code/留言/`（12 个 .txt，含 1 个 GBK、1 个带 BOM）。*
*配套：`停用词.txt`（124 个）、`词频表.csv`、`词频报告.md`、`词频报告.json`。*