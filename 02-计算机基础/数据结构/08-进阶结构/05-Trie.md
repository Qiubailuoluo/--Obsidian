> 上一篇：[[04-LRU与LFU]]  
> 哈希表能回答「这个词在不在」，但回答不了「以 `app` 开头的有哪些」。Trie（前缀树、字典树）把公共前缀合并成同一条路径，前缀查询就变成走路。

# 1. Trie 是什么

一棵多叉树：根代表空串，每条边代表一个字符，从根走到某结点经过的字符拼起来就是一个前缀。结点上一个 `end` 标记表示「到这里是一个完整的词」。

插入 `app`、`apple`、`apt`、`bat`：

```mermaid
flowchart TB
    R(("根")) -- a --> A((a))
    R -- b --> B((b))
    A -- p --> AP((p))
    AP -- p --> APP(("p ✓"))
    AP -- t --> APT(("t ✓"))
    APP -- l --> APPL((l))
    APPL -- e --> APPLE(("e ✓"))
    B -- a --> BA((a))
    BA -- t --> BAT(("t ✓"))
```

✓ 表示 `end = true`。`app` 和 `apple` 共用前三个结点。

# 2. 操作与复杂度

设单词长度 L，字符集大小 Σ（小写字母为 26）：

- **插入**：逐字符往下走，没有就新建，最后置 `end`。O(L)。
- **查完整词**：走完 L 步且 `end == true`。O(L)。
- **查前缀**：走完 L 步不掉线即可。O(L)。
- **列出某前缀下所有词**：走到前缀结点，再对子树 DFS。

和元素个数 n 无关，这是它对比哈希（还要算哈希、处理冲突）和 BST（O(L·log n) 次字符比较）的优势。

代价是空间：每个结点用数组存孩子要 Σ 个指针，稀疏时浪费很多。两种改法：

- 孩子用 `HashMap<Character, Node>`，省空间但慢一点，字符集大（中文）时只能这样。
- **压缩前缀树**（Radix Tree / Patricia）：只有一个孩子的链压缩成一条边，边上存一段字符串。工程里大多是这种。

# 3. Java 骨架

```java
public class Trie {
    private static class Node {
        Node[] next = new Node[26];
        boolean end;
        int pass; // 经过该结点的单词数，便于统计前缀个数
    }

    private final Node root = new Node();

    public void insert(String w) {
        Node p = root;
        for (int i = 0; i < w.length(); i++) {
            int c = w.charAt(i) - 'a';
            if (p.next[c] == null) {
                p.next[c] = new Node();
            }
            p = p.next[c];
            p.pass++;
        }
        p.end = true;
    }

    public boolean search(String w) {
        Node p = walk(w);
        return p != null && p.end;
    }

    public boolean startsWith(String prefix) {
        return walk(prefix) != null;
    }

    public int countPrefix(String prefix) {
        Node p = walk(prefix);
        return p == null ? 0 : p.pass;
    }

    private Node walk(String s) {
        Node p = root;
        for (int i = 0; i < s.length() && p != null; i++) {
            p = p.next[s.charAt(i) - 'a'];
        }
        return p;
    }
}
```

这份只支持小写字母；`countPrefix` 对空前缀返回根的 `pass`（为 0），需要的话单独维护总词数。

# 4. 中间件呼应

- **Redis**：内部的 `rax` 就是压缩前缀树，Stream 用它按消息 ID 有序存储，客户端缓存（tracking）的前缀表也用它。
- **Web 路由**：Gin、httprouter 等按路径段建 Radix Tree，`/user/:id` 这样的参数段是一个特殊结点，匹配一次请求只走一遍路径。Spring 的 `PathPattern` 也是先把模式解析成段再逐段匹配。
- **消息主题匹配**：MQTT、RabbitMQ topic 交换机的 `a.*.c`、`a.#` 通配，本质是在按段切分的 Trie 上带回溯地走。
- **其他**：搜索框联想、敏感词过滤（多模式匹配的 Aho-Corasick 是 Trie + 失配指针）、IP 路由表的最长前缀匹配（按 bit 建的二叉 Trie）。

相关组件见 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。

# 5. 典型题

- **基本操作**：208. 实现 Trie (前缀树)、211. 添加与搜索单词 - 数据结构设计（`.` 通配，遇到就 DFS 所有孩子）。
- **Trie + DFS**：212. 单词搜索 II（把单词表建成 Trie，在网格上回溯时同步走 Trie 剪枝）。
- **按 bit 建 Trie**：421. 数组中两个数的最大异或值。

# 小结

- Trie 按字符分叉，公共前缀共用路径；插入、查词、查前缀都是 O(L)。
- 数组孩子快但费空间，Map 孩子省空间；工程上多用压缩的 Radix Tree。
- 路由匹配、主题通配、联想补全、最长前缀匹配都是它的变体。

下一篇：[[06-并查集]]  
返回：[[02-计算机基础/数据结构/00-索引|数据结构]]
