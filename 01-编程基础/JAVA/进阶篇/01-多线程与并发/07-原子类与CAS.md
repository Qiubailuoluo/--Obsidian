> 上一篇：[[06-Lock族]]  
> 本篇属**保护层**：无锁怎么更新——**CAS 与原子类的主场**。死锁见上一篇；AQS 见章末选修。

# 1. CAS 是什么

**Compare-And-Swap**：内存值若为期望值 A，则更新为 B，否则失败重试。

```java
AtomicInteger n = new AtomicInteger(0);
n.compareAndSet(0, 1); // 仅当当前是 0 才改成 1
n.incrementAndGet();   // 等价于 CAS 循环 + 1
```

```
CAS 自旋：读当前值 V → 内存仍等于 V？→ 是则写入成功；否则重新读 V
```

| 优点 | 缺点 |
|------|------|
| 无阻塞加锁，低竞争快 | 高竞争自旋耗 CPU |
| 无死锁（无锁） | 只保证**单个变量**原子，复杂业务仍需锁 |

- 高竞争计数 → `LongAdder`（见下节）。
- **业务「先查再改」**（如余额扣减）往往要数据库乐观锁或分布式锁，不能只靠 `AtomicInteger`。分布式锁见 [[05-数据库与中间件/00-总览/00-索引]]（Redis）。

## ABA 问题

- 值从 A→B→A，CAS 可能误判「未变」。
- 解决：`AtomicStampedReference`（带版本号）。

```java
AtomicStampedReference<String> ref = new AtomicStampedReference<>("A", 0);
int[] stampHolder = new int[1];
String v = ref.get(stampHolder);
ref.compareAndSet("A", "C", stampHolder[0], stampHolder[0] + 1);
```

# 2. 常用原子类

| 类 | 用途 |
|----|------|
| `AtomicInteger` / `AtomicLong` | 计数、状态码 |
| `AtomicBoolean` | 一次性开关 |
| `AtomicReference<V>` | 引用原子替换（如配置对象整体切换） |
| `LongAdder` | **高并发计数**，比 `AtomicLong` 更省竞争 |
| `AtomicIntegerArray` 等 | 数组下标原子更新 |

```java
LongAdder qps = new LongAdder();
qps.increment();
long total = qps.sum(); // 读取汇总，非严格实时
```

**注意**：`check-then-act` 跨多字段仍不是原子 → 用锁、数据库乐观锁，或封装不变对象 + `AtomicReference`。

# 3. 何时用、别和谁搞混

| 场景 | 用 | 不用 |
|------|----|------|
| 简单计数、QPS、状态码 | `Atomic*` / `LongAdder` | 为计数去上重量级业务锁 |
| 仅「开/关」标志且无复合更新 | 也可 `volatile`（见锁与可见性篇） | 用 Atomic 硬上复杂逻辑 |
| 多字段一致性（下单扣库存） | 锁或事务 | 多个 Atomic 拼「看起来原子」 |

与悲观锁关系：原子类是**乐观**路径；临界区复杂仍回锁相关篇（见章首地图）。

# 小结

- CAS 适合单变量乐观更新；多字段业务仍要锁或事务。
- 简单计数 `AtomicInteger`；高并发计数优先 `LongAdder`；ABA 用带版本引用。
- 读 JUC 源码时再进 AQS 选修。

下一篇：[[08-并发容器]]
返回：[[01-多线程与并发]] · [[01-编程基础/JAVA/00-总览/00-索引]]
