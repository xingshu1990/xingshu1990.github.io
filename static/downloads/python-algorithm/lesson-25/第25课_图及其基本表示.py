# -*- coding: utf-8 -*-
"""第25课 图及其基本表示 —— 可运行实战

场景：奶茶店的配送网络。把 5 个配送点当「点」，把能直接走的路当「边」，
用两种最基础的方式把这张图存进 Python：邻接矩阵、邻接表。

本课只讲「怎么表示图、怎么查两点相连、怎么找邻居」，
不讲搜索和最短路径（那是第三阶段的内容）。
"""
print("=" * 60)
print("第25课 · 图及其基本表示")
print("=" * 60)

# ---------- 第 1 段：图是什么（对比学过的树）----------
print("\n【第1段】图是什么：对比树，看懂「多对多」")
# 顶点（vertex / 节点）：图里的一个个对象，这里是一家家配送点
vertices = ["A总店", "B东站", "C西站", "D商场", "E大学"]
# 边（edge）：两个顶点之间的一条连线，这里是一条能直接走的路
# 三元组 (起点, 终点, 距离km)；距离叫「权（weight）」
roads = [
    ("A总店", "B东站", 4),
    ("A总店", "C西站", 2),
    ("B东站", "C西站", 3),
    ("B东站", "D商场", 5),
    ("C西站", "D商场", 8),
    ("D商场", "E大学", 1),
]
print("顶点（点）：", vertices)
print("边（路）共", len(roads), "条：", [u + "-" + v for u, v, w in roads])
print("对比树：树里一个子节点只有一个爹、层层分叉没有环；")
print("        图里谁都能连谁（B东站同时连 A/C/D），还能绕成一圈（A-B-C-A）。")

# ---------- 第 2 段：邻接矩阵 ----------
print("\n【第2段】邻接矩阵：n×n 的表格，格子里存距离")
# 思路：给每个顶点编一个下标，做一个 n 行 n 列的二维列表。
# matrix[i][j] = 0 表示 i 到 j 不通；非 0（这里是距离）表示直接相连。
idx = {name: i for i, name in enumerate(vertices)}  # 名字 → 下标
n = len(vertices)
matrix = [[0] * n for _ in range(n)]  # 先造一张全是 0 的空白表
for u, v, w in roads:                   # 把每条路填进表格
    i, j = idx[u], idx[v]
    matrix[i][j] = w                    # 无向图：A 连 B，B 也连 A，两个格子都填
    matrix[j][i] = w

def has_edge_matrix(u, v):
    """查两点是否直接相连：一步查表，O(1)。"""
    return matrix[idx[u]][idx[v]] != 0

def neighbors_matrix(u):
    """找某点的所有邻居：要扫这一整行，O(n)。"""
    i = idx[u]
    return [vertices[j] for j in range(n) if matrix[i][j] != 0]

# 打印表格（带表头，方便核对）
header = "      " + " ".join("%6s" % name for name in vertices)
print("邻接矩阵（行=出发点，列=到达点，数字=距离km，0=不通）：")
print(header)
for name in vertices:
    row = matrix[idx[name]]
    print("%6s" % name + " " + " ".join("%6d" % x for x in row))
print("A总店 → D商场 直接相连吗？", has_edge_matrix("A总店", "D商场"))
print("A总店 → B东站 直接相连吗？", has_edge_matrix("A总店", "B东站"),
      "距离", matrix[idx["A总店"]][idx["B东站"]], "km")
print("B东站的邻居：", neighbors_matrix("B东站"))
print("矩阵格子数 = n×n =", n, "×", n, "=", n * n, "个（不管有没有路，格子都占着）")

# ---------- 第 3 段：邻接表 ----------
print("\n【第3段】邻接表：每个点只挂自己的邻居，用字典实现")
# 思路：字典的键是顶点，值是一个列表，装「这个点能直达谁、多远」。
# 没连到的点根本不出现，不浪费格子。
adj = {name: [] for name in vertices}  # 每个顶点先挂一个空列表
for u, v, w in roads:                   # 每条路，在两端各记一笔
    adj[u].append((v, w))
    adj[v].append((u, w))

def has_edge_adj(u, v):
    """查两点是否相连：要扫 u 的邻居列表，O(度数)。"""
    return any(nb == v for nb, _ in adj[u])

def neighbors_adj(u):
    """找某点的所有邻居：列表就在手边，O(度数)。"""
    return [nb for nb, _ in adj[u]]

print("邻接表（点 → [(邻居, 距离), ...]）：")
for name in vertices:
    print(" ", name, "→", adj[name])
print("B东站的邻居：", neighbors_adj("B东站"))
print("A总店 → D商场 直接相连吗？", has_edge_adj("A总店", "D商场"))
items = sum(len(v) for v in adj.values())  # 每条无向边在两个点各记一次
print("邻接表实际存的邻居条目数 =", items, "（每条路记两遍：两端各一次）")

# ---------- 第 4 段：两种表示怎么选 ----------
print("\n【第4段】矩阵 vs 表：稀疏、稠密、查边、找邻居")
max_edges = n * (n - 1) // 2  # n 个点最多能连多少条无向边
print("5 个点最多能有", max_edges, "条路；本图只有", len(roads), "条 → 属于「稀疏图」")
print("稀疏图：矩阵占", n * n, "格，邻接表只占", n, "个点 +", items, "条邻居 =", n + items, "项 → 表省")
# 稠密图：每两点都相连，看格子是否划算
dense_items = n + 2 * max_edges
print("稠密图（10条路全连）：矩阵", n * n, "格 vs 邻接表", n, "+", 2 * max_edges, "=", dense_items, "项 → 接近、矩阵反而不吃亏")
print("查两点相连：矩阵一步 O(1)，邻接表扫邻居 O(度)")
print("找所有邻居：矩阵扫一整行 O(n)，邻接表直接拿 O(度)")
print("结论：路少（稀疏）用邻接表省内存；路多、频繁问「两点通不通」用矩阵快。")

# ---------- 第 5 段：有向图 + 带权 ----------
print("\n【第5段】有向图：单行道，A 能到 B 不等于 B 能到 A")
# 有向图：边带方向。用邻接表天然好表达——只在「出发端」记一笔。
directed = {
    "A总店": [("B东站", 4)],
    "B东站": [("C西站", 3)],
    "C西站": [("A总店", 2)],
    "D商场": [],
    "E大学": [],
}
def can_go(g, u, v):
    """有向图里，只能顺着 u 的邻居列表查。"""
    return any(nb == v for nb, _ in g.get(u, []))

print("单行道：A总店→B东站→C西站→A总店（绕成一圈）")
print("A总店 → B东站 可通行？", can_go(directed, "A总店", "B东站"))
print("B东站 → A总店 可通行？", can_go(directed, "B东站", "A总店"), "（方向反了，不通）")
print("带权：边上的 4/3/2 是距离；最短路径算法后面阶段再学，本课只读取权重。")

# ---------- 第 6 段：实战 —— 配送路线小助手 ----------
print("\n【第6段】实战：配送路线小助手（基于无向邻接表）")
def route_helper(graph, start):
    """列出起点的直达点，再找「中转一次」能到的点。只用本课学的邻接表遍历。"""
    direct = neighbors_adj(start)  # 直接能到的点
    print(start, "能直达：", direct)
    # 一跳中转：先到某个直达点，再从那里出发；排除自己、排除已直达的点
    via = []
    for mid in direct:
        for nb in neighbors_adj(mid):
            if nb != start and nb not in direct and (mid, nb) not in via:
                via.append((mid, nb))
    print(start, "中转一次可到（经→）：", [m + "→" + d for m, d in via])

route_helper(adj, "A总店")
route_helper(adj, "E大学")
print("\n本课小结：顶点+边描述关系；邻接矩阵=查边快但占 n² 格；邻接表=省内存、找邻居快。")
print("=" * 60)
