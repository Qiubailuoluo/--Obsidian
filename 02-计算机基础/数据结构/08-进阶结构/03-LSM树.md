> 上一篇：[[02-布隆过滤器]]  
> B+ 树为读优化：每次写都要找到那一页原地改，随机 I/O 多。LSM 树（Log-Structured Merge-Tree）反过来，把随机写变成顺序写，代价挪到读和后台合并上。

# 1. LSM 树是什么

LSM 不是一棵「树」，而是**一组按层堆起来的有序文件**加上一套合并规则。三个部件：

- **WAL**（预写日志）：每次写先顺序追加到日志，崩溃后靠它重放。
- **MemTable**：内存里的有序结构（通常是跳表）。写入只改这里，所以很快。
- **SSTable**（Sorted String Table）：MemTable 满了，整体冻结、按 key 顺序**一次性**写成磁盘上的只读文件。文件内有序，自带索引块和布隆过滤器。

```mermaid
flowchart TB
    W["put(k, v)"] --> WAL["WAL 顺序追加"]
    W --> MT["MemTable（跳表）"]
    MT -- "写满，冻结" --> IMT["Immutable MemTable"]
    IMT -- "flush 顺序写" --> L0["L0：若干 SSTable<br/>彼此 key 范围可重叠"]
    L0 -- "compaction 归并" --> L1["L1：key 范围不重叠"]
    L1 -- "compaction" --> L2["L2：容量约为 L1 的 10 倍"]
```

**删除**不是真删，而是写一条「墓碑」（tombstone）记录；**更新**也只是写一条新版本。旧数据要等合并时才被清掉。

# 2. 读、写与合并

**写**：WAL + MemTable，两次都是顺序或内存操作，O(log n) 且没有随机 I/O。

**读 key**：按新到旧依次问 MemTable → Immutable MemTable → L0 每个文件 → L1 → L2……第一次找到就是最新版本（可能是墓碑，表示已删）。每个 SSTable 先问布隆过滤器，「一定没有」就跳过；有可能才用块索引二分到具体数据块。

**范围扫描**：每层开一个迭代器做多路归并（和堆章「合并 K 个有序链表」同一个套路）。

**Compaction**：把几份有序文件**归并排序**成新文件，同一 key 只留最新版本，墓碑足够老就丢掉。两种主流策略：

| | Leveled（RocksDB 默认） | Tiered / Size-tiered（Cassandra 默认） |
|--|--------------------------|----------------------------------------|
| 做法 | 每层 key 不重叠，上层文件和下层重叠部分一起重写 | 攒够几份差不多大的文件再合成一份大的 |
| 写放大 | 高（一份数据可能被重写十几次） | 低 |
| 读放大 | 低（每层最多查一个文件） | 高（同层要查多份） |
| 空间放大 | 低 | 高（合并期间新旧并存） |

# 3. 三种放大

评价存储引擎常用这三个比值，LSM 的所有调参几乎都在它们之间取舍：

- **写放大**：磁盘实际写入量 / 用户写入量。一条数据进 L0 后每下一层就被重写一次，Leveled 下常见 10～30 倍。SSD 寿命和后台带宽都受它影响。
- **读放大**：一次读要碰几个文件 / 几次 I/O。靠布隆过滤器和「每层不重叠」压下来。
- **空间放大**：磁盘占用 / 有效数据量。旧版本、墓碑在合并前都占空间。

RUM 猜想：读（Read）、更新（Update）、内存/空间（Memory）三者最多同时优化两个。B+ 树偏读，LSM 偏写。

# 4. Java 骨架

只演示内存层与 flush 的逻辑：用 `TreeMap` 代替跳表，用有序 `List` 代替磁盘文件，不写 WAL 和 Compaction。

```java
import java.util.*;

public class MiniLsm {
    private static final String TOMBSTONE = "\u0000DEL";
    private static final int MEM_LIMIT = 4;

    private TreeMap<String, String> mem = new TreeMap<>();
    // 越靠前越新；每个元素模拟一个只读 SSTable
    private final Deque<TreeMap<String, String>> sstables = new ArrayDeque<>();

    public void put(String k, String v) {
        mem.put(k, v);
        if (mem.size() >= MEM_LIMIT) {
            flush();
        }
    }

    public void delete(String k) {
        put(k, TOMBSTONE); // 删除也是一次写
    }

    public String get(String k) {
        String v = mem.get(k);
        if (v == null) {
            for (TreeMap<String, String> t : sstables) { // 新 → 旧
                v = t.get(k);
                if (v != null) {
                    break;
                }
            }
        }
        return TOMBSTONE.equals(v) ? null : v;
    }

    private void flush() {
        sstables.addFirst(mem); // 冻结后整体落盘
        mem = new TreeMap<>();
    }

    // 把所有文件合成一份：新版本覆盖旧版本，丢掉墓碑
    public void compactAll() {
        TreeMap<String, String> merged = new TreeMap<>();
        Iterator<TreeMap<String, String>> it = sstables.descendingIterator(); // 旧 → 新
        while (it.hasNext()) {
            merged.putAll(it.next());
        }
        merged.values().removeIf(TOMBSTONE::equals);
        sstables.clear();
        sstables.addFirst(merged);
    }
}
```

真实实现里 `get` 每查一个 SSTable 前都会先问布隆过滤器；`compactAll` 是按层、按 key 范围分批做的多路归并，不会一次读进全部数据。

# 5. 中间件呼应

- **RocksDB / LevelDB**：最典型的 LSM 嵌入式引擎。RocksDB 被 MyRocks、TiKV、CockroachDB（早期）、Kafka Streams 的状态存储等拿来当底座。
- **HBase、Cassandra、ScyllaDB**：分布式 KV / 宽列存储，写入路径就是 WAL → MemStore/MemTable → HFile/SSTable。
- **日志型思路**：Kafka 的分区日志、Elasticsearch（Lucene）的 segment + merge、时序数据库，都是「只追加 + 后台合并」，和 LSM 一脉相承。
- **对照 MySQL InnoDB**：InnoDB 是 B+ 树原地更新，读稳定、写有随机 I/O；写多读少、数据量大时才会考虑 LSM 系引擎。

各引擎的部署与调参见 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。

# 小结

- LSM = WAL + 内存有序表 + 分层只读文件 + 后台归并。
- 把随机写变成顺序写，代价是读要查多层、合并带来写放大。
- 布隆过滤器压读放大，Leveled/Tiered 在写放大与读放大之间取舍。

下一篇：[[04-LRU与LFU]]  
返回：[[02-计算机基础/数据结构/00-索引|数据结构]]
