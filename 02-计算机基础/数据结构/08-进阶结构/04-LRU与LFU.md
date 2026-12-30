> 上一篇：[[03-LSM树]]  
> 缓存容量有限，满了必须踢掉一个。LRU 踢「最久没用的」，LFU 踢「用得最少的」。两者都要求 get / put 是 O(1)，靠的是哈希表 + 链表的组合。

# 1. 两种淘汰策略

- **LRU**（Least Recently Used）：按**最近一次访问时间**排队，踢队尾。假设是「最近用过的，马上还会用」。
- **LFU**（Least Frequently Used）：按**访问次数**排队，踢次数最少的；次数相同踢其中最久没用的。假设是「热门的一直热门」。

| | LRU | LFU |
|--|-----|-----|
| 记什么 | 访问先后 | 访问次数（+ 先后） |
| 优点 | 简单，适应热点变化快 | 抗一次性扫描，热点更稳 |
| 弱点 | 一次全表扫描就把热点冲掉 | 旧热点积累了高次数，迟迟不走（需衰减） |

# 2. LRU：哈希表 + 双向链表

只用哈希表，找得到但不知道谁最旧；只用链表，知道先后但查找 O(n)。组合起来：

- 哈希表 `key → 链表结点`，O(1) 定位。
- 双向链表按访问时间排，**头部最新、尾部最旧**。访问一个结点就把它摘下来挪到头部，双向链表摘除是 O(1)。
- 满了删尾部结点，同时从哈希表里删 key。

```mermaid
flowchart LR
    subgraph MAP["HashMap"]
        k1["key A"]
        k2["key B"]
        k3["key C"]
    end
    H["head 哨兵"] <--> A["A 最新"] <--> B["B"] <--> C["C 最旧"] <--> T["tail 哨兵"]
    k1 -.-> A
    k2 -.-> B
    k3 -.-> C
```

`get(B)` 后链表变成 `A`、`B` 互换位置；再 `put(D)` 且已满，删掉 `C`。

```java
import java.util.HashMap;
import java.util.Map;

public class LRUCache {
    private static class Node {
        int key, val;
        Node prev, next;
        Node(int k, int v) { key = k; val = v; }
    }

    private final int cap;
    private final Map<Integer, Node> map = new HashMap<>();
    private final Node head = new Node(0, 0), tail = new Node(0, 0); // 哨兵

    public LRUCache(int capacity) {
        this.cap = capacity;
        head.next = tail;
        tail.prev = head;
    }

    public int get(int key) {
        Node n = map.get(key);
        if (n == null) {
            return -1;
        }
        moveToHead(n);
        return n.val;
    }

    public void put(int key, int val) {
        Node n = map.get(key);
        if (n != null) {
            n.val = val;
            moveToHead(n);
            return;
        }
        if (map.size() == cap) {
            Node old = tail.prev; // 最久没用
            unlink(old);
            map.remove(old.key);
        }
        n = new Node(key, val);
        map.put(key, n);
        addFirst(n);
    }

    private void moveToHead(Node n) {
        unlink(n);
        addFirst(n);
    }

    private void unlink(Node n) {
        n.prev.next = n.next;
        n.next.prev = n.prev;
    }

    private void addFirst(Node n) {
        n.next = head.next;
        n.prev = head;
        head.next.prev = n;
        head.next = n;
    }
}
```

结点里存 `key` 是为了删尾时能反查哈希表。

**Java 现成写法**：`LinkedHashMap` 内部就是「哈希表 + 双向链表」。构造时 `accessOrder = true`，链表按访问顺序排；重写 `removeEldestEntry`，插入后自动踢最旧的：

```java
class LruMap<K, V> extends java.util.LinkedHashMap<K, V> {
    private final int cap;

    LruMap(int cap) {
        super(16, 0.75f, true); // 第三个参数：按访问顺序
        this.cap = cap;
    }

    @Override
    protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
        return size() > cap;
    }
}
```

它不是线程安全的；多线程场景用 Caffeine 这类缓存库。

# 3. LFU：频次桶 + 最小频次

要 O(1)，不能每次排序。做法是**按频次分桶**：

- `keyToNode`：key → (val, freq)。
- `freqToKeys`：freq → 一个按插入顺序的集合（`LinkedHashSet`），同频次里最前面的就是最久没用的。
- `minFreq`：当前最小频次。

访问 key：从 `freq` 桶移到 `freq+1` 桶；若原桶空了且它正是 `minFreq`，`minFreq++`。插入新 key：频次为 1，`minFreq = 1`。淘汰：从 `freqToKeys[minFreq]` 取第一个。

```java
import java.util.*;

public class LFUCache {
    private final int cap;
    private int minFreq = 0;
    private final Map<Integer, int[]> kv = new HashMap<>(); // key → {val, freq}
    private final Map<Integer, LinkedHashSet<Integer>> buckets = new HashMap<>();

    public LFUCache(int capacity) {
        this.cap = capacity;
    }

    public int get(int key) {
        int[] e = kv.get(key);
        if (e == null) {
            return -1;
        }
        touch(key, e);
        return e[0];
    }

    public void put(int key, int val) {
        if (cap == 0) {
            return;
        }
        int[] e = kv.get(key);
        if (e != null) {
            e[0] = val;
            touch(key, e);
            return;
        }
        if (kv.size() == cap) {
            Iterator<Integer> it = buckets.get(minFreq).iterator();
            int victim = it.next(); // 最小频次里最旧的
            it.remove();
            kv.remove(victim);
        }
        kv.put(key, new int[]{val, 1});
        buckets.computeIfAbsent(1, f -> new LinkedHashSet<>()).add(key);
        minFreq = 1;
    }

    private void touch(int key, int[] e) {
        int f = e[1];
        LinkedHashSet<Integer> set = buckets.get(f);
        set.remove(key);
        if (set.isEmpty() && f == minFreq) {
            minFreq++;
        }
        e[1] = f + 1;
        buckets.computeIfAbsent(f + 1, x -> new LinkedHashSet<>()).add(key);
    }
}
```

# 4. 中间件呼应

- **Redis 淘汰策略**：`maxmemory-policy` 可选 `noeviction`（默认，写满报错）、`allkeys-lru`、`volatile-lru`、`allkeys-lfu`、`volatile-lfu`、`allkeys-random`、`volatile-random`、`volatile-ttl`。`volatile-*` 只在设了过期时间的 key 里挑。
- **Redis 的 LRU 是近似的**：不维护全局链表（太费内存），每个对象只记 24 位的访问时钟；淘汰时随机采样 `maxmemory-samples`（默认 5）个 key，踢其中最旧的，并用一个候选池提高准确度。
- **Redis 的 LFU**：同样 24 位里拆成 16 位「上次衰减时间」+ 8 位**对数计数器**（最大 255，次数越多越难再加一），并按 `lfu-decay-time` 定期衰减，解决「旧热点赖着不走」。
- **本地缓存**：Caffeine 用的是 W-TinyLFU：一个小 LRU 窗口接新数据，再用 Count-Min Sketch 估算频次决定能否进入主区，命中率通常高于纯 LRU。

Redis 淘汰与过期配置见 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。

# 5. 典型题

- 146. LRU 缓存：第 2 节的手写版。
- 460. LFU 缓存：第 3 节的频次桶。

# 小结

- LRU = 哈希表定位 + 双向链表排先后，get / put 都 O(1)；Java 里 `LinkedHashMap(accessOrder=true)` 就是现成的。
- LFU = 哈希表 + 频次桶 + `minFreq`，淘汰最小频次里最旧的。
- Redis 用采样近似 LRU、对数计数 + 衰减实现 LFU，用精度换内存。

下一篇：[[05-Trie]]  
返回：[[02-计算机基础/数据结构/00-索引|数据结构]]
