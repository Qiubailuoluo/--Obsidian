> 上一篇：[[02-BFS]]

# 1. DFS 在干什么

BFS 是铺开；DFS 是**一条路走到不能走，再回头换岔路**。实现可以是递归（系统栈）或自己维护栈。

适合：连通性、有没有环、拓扑排序的一种写法、回溯搜方案。不保证最短路——第一条走到终点的路径可能绕远。

```
起点 → 一直往下 → 再往下 → 走不动才回头
```

# 2. 递归写法

```java
void dfs(List<Integer>[] g, int u, boolean[] vis) {
    vis[u] = true;
    visit(u);
    for (int v : g[u]) {
        if (!vis[v]) {
            dfs(g, v, vis);
        }
    }
}
```

要从每个还没走过的点启动一次，才能扫到不连通的另一片（森林、多连通块）。

# 3. 有向图判环：三色

只靠 `vis` 不够区分「正在这条递归链上」和「以前走完了」。用三种状态：

- 0 未走
- 1 在栈上（递归还没返回）
- 2 已走完

若走到一个状态是 1 的点，当前路径构成环。

```java
boolean hasCycle(List<Integer>[] g) {
    int n = g.length;
    int[] st = new int[n];
    for (int i = 0; i < n; i++) {
        if (st[i] == 0 && dfsCycle(g, i, st)) {
            return true;
        }
    }
    return false;
}

boolean dfsCycle(List<Integer>[] g, int u, int[] st) {
    st[u] = 1;
    for (int v : g[u]) {
        if (st[v] == 1) {
            return true;
        }
        if (st[v] == 0 && dfsCycle(g, v, st)) {
            return true;
        }
    }
    st[u] = 2;
    return false;
}
```

无向图判环要额外跳过「刚从哪个父亲来」，否则父子边会被当成环。

```mermaid
stateDiagram-v2
    [*] --> 未走: 初始 0
    未走 --> 在栈上: 进入 dfs(u)，置 1
    在栈上 --> 已走完: 所有邻居处理完，置 2
    在栈上 --> 有环: 碰到状态 1 的邻居
```

# 4. 连通块与回溯

**数连通块**：外层循环每遇到一个没走过的点就 `dfs` 一次，计数 +1。网格上把「1」当点、上下左右当边，就是数岛屿。

**回溯**：DFS 走的不是图上的点，而是「已经做了哪些选择」。进入时做选择，返回时撤销，这样兄弟分支看到的状态是干净的。

```java
void backtrack(int[] nums, boolean[] used, List<Integer> path, List<List<Integer>> res) {
    if (path.size() == nums.length) {
        res.add(new ArrayList<>(path));
        return;
    }
    for (int i = 0; i < nums.length; i++) {
        if (used[i]) {
            continue;
        }
        used[i] = true;          // 做选择
        path.add(nums[i]);
        backtrack(nums, used, path, res);
        path.remove(path.size() - 1); // 撤销
        used[i] = false;
    }
}
```

递归很深（比如 10⁵ 个点连成一条链）时，Java 默认线程栈可能溢出，改成自己维护 `Deque` 的迭代写法。

# 5. 和 BFS 怎么记

| | BFS | DFS |
|--|-----|-----|
| 结构 | 队列 | 栈 / 递归 |
| 空间 | 一层的宽度 | 一条路的深度 |
| 最短无权路 | 能 | 不能保证 |
| 环、连通、回溯 | 也能变种做 | 更直接 |

# 6. 典型题

- **连通块**：200. 岛屿数量、695. 岛屿的最大面积、547. 省份数量。
- **有向判环**：207. 课程表（三色 DFS，或下一篇的 Kahn）。
- **回溯**：46. 全排列、78. 子集、39. 组合总和。

# 小结

- DFS：走到底再回头；图上必须记访问状态。
- 有向判环用三色；不要用 DFS 当最短路。
- 回溯 = DFS + 返回时撤销选择。

下一篇：[[04-拓扑与最短路]]  
返回：[[../00-总览/00-索引]]
