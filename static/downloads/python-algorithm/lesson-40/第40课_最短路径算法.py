# -*- coding: utf-8 -*-
"""
第40课 最短路径算法：在地图上找最短的路
核心：无权图用 BFS（一层层扩散，先到即最短）；带权图用 Dijkstra（贪心挑当前最近点 + 松弛）。
承接第25课图（邻接表）、第36课回溯、第38课贪心、第39课动态规划思想。
本课只用已学知识：列表、字典、函数、for/while、if、min、time 计时，不引入新语法。
"""
import time

INF = 10 ** 9  # 用一个很大的数表示「暂时走不到」

print("=" * 62)
print("第40课 最短路径算法：在地图上找最短的路")
print("=" * 62)

# ---------------------------------------------------------------
# 第 1 段：生活引入 + 邻接表建图（复习第25课）
# ---------------------------------------------------------------
print("\n【第1段】生活引入：奶茶店外卖配送 + 邻接表建图")
print("-" * 62)
print("场景：7 家门店 A~G 之间有路相连，骑手从总店 A 出发送餐。")
print("  问题1（无权）：到每家店最少要经过几条路？—— 广度优先搜索 BFS")
print("  问题2（带权）：每条路耗时不同，到每家店最快几分钟？—— Dijkstra")
print("图怎么存？第25课学过「邻接表」：字典 {店: [能直接到的店]}")

# 统一的边集：(起点, 终点, 耗时分钟)。无向：双向都要记（复习第25课「只记单边反向查不到」）
EDGES = [
    ("A", "B", 4), ("A", "C", 2), ("B", "C", 1),
    ("B", "D", 5), ("C", "D", 8), ("C", "E", 10),
    ("D", "E", 2), ("D", "F", 6), ("E", "F", 2),
    ("E", "G", 3), ("F", "G", 4),
]


def build_undirected_weighted(edges):
    """把 [(u,v,w), ...] 转成双向带权邻接表 {u:{v:w}}。"""
    g = {}
    for u, v, w in edges:
        g.setdefault(u, {})[v] = w
        g.setdefault(v, {})[u] = w
    return g


wgraph = build_undirected_weighted(EDGES)                 # 带权邻接表
graph = {u: list(nb.keys()) for u, nb in wgraph.items()}  # 无权邻接表（忽略权重）
print("  无权邻接表：", graph)
print("  对称性核对（A通B 且 B通A）:", "B" in graph["A"] and "A" in graph["B"])

# ---------------------------------------------------------------
# 第 2 段：BFS 求无权最短边数（队列 + 距离表 + 还原路径）
# ---------------------------------------------------------------
print("\n【第2段】BFS 求无权最短边数：一层层扩散，先到就是最短")
print("-" * 62)


def bfs_shortest(graph, start):
    """无权图：返回 (dist, prev)。dist[v]=最少边数，prev[v]=从哪个点走过来。"""
    dist = {start: 0}          # 起点到自己 0 条边；没在表里 = 还没走到
    prev = {start: None}       # 记录来路，用于还原路径
    queue = [start]            # 队列：append 进队尾，pop(0) 出队头（第20课 FIFO）
    while queue:
        cur = queue.pop(0)
        for nb in graph[cur]:
            if nb not in dist:         # 第一次走到 = 最短（BFS 按层，先到即最短）
                dist[nb] = dist[cur] + 1
                prev[nb] = cur
                queue.append(nb)
    return dist, prev


def restore_path(prev, target):
    """沿 prev 从 target 倒走回起点，再翻正；到不了返回 None。"""
    if target not in prev:
        return None
    path = []
    cur = target
    while cur is not None:
        path.append(cur)
        cur = prev[cur]
    return path[::-1]


def path_cost(wgraph, path):
    """算一条路径在带权图上的总耗时。"""
    return sum(wgraph[path[i]][path[i + 1]] for i in range(len(path) - 1))


dist_bfs, prev_bfs = bfs_shortest(graph, "A")
print("  从 A 出发到各店最少边数:", dist_bfs)
print("  还原到 G 的一条最短路径:", " -> ".join(restore_path(prev_bfs, "G")))

# ---------------------------------------------------------------
# 第 3 段：逐层演示 BFS 怎么扩散
# ---------------------------------------------------------------
print("\n【第3段】逐层演示：BFS 一层一层往外铺")
print("-" * 62)


def trace_bfs(graph, start):
    """按层打印 BFS：每轮只处理当前这一层的点，新发现的进入下一层。"""
    dist = {start: 0}
    prev = {start: None}
    queue = [start]
    layer = 0
    while queue:
        size = len(queue)          # 当前层有几个点
        cur_layer, nxt = [], []
        for _ in range(size):
            u = queue.pop(0)
            cur_layer.append(u)
            for v in graph[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    prev[v] = u
                    nxt.append(v)
        print("  第 %d 层：处理 %-18s -> 新发现 %s" % (layer, str(cur_layer), str(nxt)))
        queue = nxt
        layer += 1
    return dist


trace_bfs(graph, "A")
print("  每家店第一次被发现的那一层，就是它的最少边数。")

# ---------------------------------------------------------------
# 第 4 段：复杂度 + 性能实测（BFS vs 回溯枚举所有路径）
# ---------------------------------------------------------------
print("\n【第4段】复杂度与性能：BFS 为什么比「枚举所有路径」快")
print("-" * 62)
print("BFS：每个点进队一次、每条边看一次 -> 时间 O(V+E)，空间 O(V)。")
print("  V=顶点数，E=边数。回溯枚举所有简单路径会随路网增长指数级爆炸。")


def backtrack_all_paths(graph, start, end):
    """第36课回溯：枚举 start 到 end 的所有简单路径，返回路径总数。"""
    count = 0

    def dfs(u, visited):
        nonlocal count
        if u == end:
            count += 1
            return
        for v in graph[u]:
            if v not in visited:
                visited.add(v)          # 做选择
                dfs(v, visited)         # 递归
                visited.remove(v)       # 撤销选择

    dfs(start, {start})
    return count


# 9 个路口两两相连（完全图 K9），A -> I 的简单路径会爆炸到上万条
nodes9 = "ABCDEFGHI"
kdense = {v: [u for u in nodes9 if u != v] for v in nodes9}
REPEAT = 100
t0 = time.perf_counter()
for _ in range(REPEAT):
    d9, p9 = bfs_shortest(kdense, "A")
t1 = time.perf_counter()
path_cnt = backtrack_all_paths(kdense, "A", "I")
t2 = time.perf_counter()
print("性能实测（9 路口稠密路网 A->I，一次实测有波动）：")
print("  BFS 跑 %d 次合计: %.6f 秒，单次约 %.6f 秒，最少边数 %d" %
      (REPEAT, t1 - t0, (t1 - t0) / REPEAT, d9["I"]))
print("  回溯枚举跑 1 次: %.6f 秒，共 %d 条不同路径" % (t2 - t1, path_cnt))
print("  路网越密，路径条数爆炸越快；BFS 只按层扫一遍就锁定最短。")

# ---------------------------------------------------------------
# 第 5 段：边界测试 + Dijkstra 带权最短时间
# ---------------------------------------------------------------
print("\n【第5段】边界测试 + Dijkstra 求带权最短时间")
print("-" * 62)
print("边界：起点=终点", bfs_shortest(graph, "A")[0]["A"], "条边")


def dijkstra(weights, start):
    """带权图（边权非负）：dist[v]=从 start 到 v 的最短总权重。"""
    dist = {v: INF for v in weights}   # 全设「暂时走不到」
    prev = {v: None for v in weights}
    dist[start] = 0                    # 起点到自己 0 分钟
    visited = set()                    # 已确定最短的点，不再改动
    while True:
        cand = [v for v in dist if v not in visited]
        if not cand:
            break
        u = min(cand, key=lambda v: dist[v])   # 贪心：挑当前最近的点
        if dist[u] >= INF:
            break                              # 剩下的都不可达
        visited.add(u)
        for v, w in weights[u].items():
            if dist[u] + w < dist[v]:          # 松弛：借 u 过去更短就更新
                dist[v] = dist[u] + w
                prev[v] = u
    return dist, prev


dw, pw = dijkstra(wgraph, "A")
p_f_hop = restore_path(prev_bfs, "F")
print("  Dijkstra 从 A 到各店最快分钟:", dw)
print("  最快到 F 的路径:", " -> ".join(restore_path(pw, "F")), "耗时", dw["F"], "分钟")
print("  对比：BFS 到 F 只数最少边数 = %d 条边，路径 %s，耗时 %d 分钟；" %
      (dist_bfs["F"], " -> ".join(p_f_hop), path_cost(wgraph, p_f_hop)))
print("        但 Dijkstra 绕更多路（5 条边）反而只要 %d 分钟。" % dw["F"])
print("  结论：路最少 ≠ 用时最短；带权要用 Dijkstra，不能直接用 BFS。")

# ---------------------------------------------------------------
# 第 6 段：实战 —— 奶茶店配送中心 + 负权边了解
# ---------------------------------------------------------------
print("\n【第6段】实战：配送中心调度 + 负权边提醒（了解）")
print("-" * 62)
print("实战：总店 A 要给 B、D、F、G 四家店送餐。")
for shop in ("B", "D", "F", "G"):
    hops = dist_bfs[shop]
    mins = dw[shop]
    p_hop = " -> ".join(restore_path(prev_bfs, shop))
    p_min = " -> ".join(restore_path(pw, shop))
    print("  %s：最少 %d 条路(%s) | 最快 %d 分钟(%s)" %
          (shop, hops, p_hop, mins, p_min))

# 了解：Dijkstra 要求边权非负。有负权边会静默给错，后续课程会讲 Bellman-Ford。
neg_edges = [("S", "A", 1), ("S", "B", 2), ("B", "A", -2), ("A", "T", 1)]
neg_graph = build_undirected_weighted(neg_edges)
dn, pn = dijkstra(neg_graph, "S")
print("  负权边了解：S->A 1, S->B 2, B->A -2, A->T 1")
print("    Dijkstra 算到 T =", dn["T"], "分钟；真实最短 S->B->A->T = 2-2+1 = 1 分钟")
print("    原因：Dijkstra 贪心先定下 A 就不再改，负权会推翻这个假设 -> 静默错。")
print("    记住：Dijkstra 只适用于非负权；有负权要换 Bellman-Ford（后续课程）。")

print("\n" + "=" * 62)
print("本课结束：无权最少边用 BFS（队列），带权最短路用 Dijkstra（贪心+松弛）。")
print("=" * 62)
