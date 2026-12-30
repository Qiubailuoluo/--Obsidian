> 上一篇：[[01-图的存储]]

# 1. BFS 在干什么

从起点开始，**先处理完距离起点 0 的点，再 1 的，再 2 的**……像水面波纹。实现就是队列：起点入队；弹出一个，把它尚未访问的邻居入队。

树的层序遍历是 BFS；图多了环，所以要 `vis`，入队时就标记（避免同一点进队多次）。

```mermaid
flowchart TB
  s["起点"] --> l1["第1层 邻居"]
  l1 --> l2["第2层"]
  l2 --> l3["第3层"]
```

# 2. 代码

```java
void bfs(List<Integer>[] g, int start) {
    int n = g.length;
    boolean[] vis = new boolean[n];
    Queue<Integer> q = new ArrayDeque<>();
    q.offer(start);
    vis[start] = true;
    while (!q.isEmpty()) {
        int u = q.poll();
        visit(u);
        for (int v : g[u]) {
            if (!vis[v]) {
                vis[v] = true;
                q.offer(v);
            }
        }
    }
}
```

时间和邻接表规模成正比：每个点最多入队一次，每条边两端被看常数次，O(n + m)。

# 3. 无权最短步数

边权都是 1 时，**第一次**碰到某点，走过的层数就是最少边数。把距离数组一起维护：

```java
int[] dist = new int[n];
Arrays.fill(dist, -1);
dist[start] = 0;
// 入队时：dist[v] = dist[u] + 1;
```

带正权最短路不能靠普通 BFS，要用后面的 Dijkstra。

需要路径：再记 `from[v] = u`，从终点沿 `from` 走回起点再反转。

BFS 还常用来：判断二分图（染色）、网格地图最近出口。共同点都是「一层一层扩」。

# 4. 按层处理与多源 BFS

题目常问「第几层」「几分钟后」，就要知道每层从哪开始、到哪结束。做法是每轮先记下队列长度，只弹这么多个：

```java
int step = 0;
while (!q.isEmpty()) {
    int sz = q.size(); // 本层个数
    for (int i = 0; i < sz; i++) {
        int u = q.poll();
        for (int v : g[u]) {
            if (!vis[v]) {
                vis[v] = true;
                q.offer(v);
            }
        }
    }
    step++; // 一层处理完
}
```

**多源 BFS**：起点不止一个（比如所有腐烂的橘子同时往外扩），就把它们一开始全部入队、全部标记，当成第 0 层。等价于加一个虚拟超级源点连向它们。

```mermaid
flowchart LR
    S1["源 A"] --> L1["第 1 层"]
    S2["源 B"] --> L1
    L1 --> L2["第 2 层"]
```

# 5. 典型题

- **按层**：102. 二叉树的层序遍历（树上的 BFS）、752. 打开转盘锁（状态当点）。
- **网格最短步数**：1091. 二进制矩阵中的最短路径、200. 岛屿数量（BFS / DFS 都可）。
- **多源**：994. 腐烂的橘子、542. 01 矩阵。

# 小结

- 队列 + 入队时标记。
- 无权图第一次碰到 = 最短步数。
- 复杂度 O(n+m)。
- 要层数就按 `q.size()` 分批；多个起点一起入队就是多源 BFS。

下一篇：[[03-DFS]]  
返回：[[../00-总览/00-索引]]
