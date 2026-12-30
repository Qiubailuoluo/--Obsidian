> 上一篇：[[05-锁与可见性]]  
> 本篇属**保护层**：显式 **Lock** 比 `synchronized` **多什么**、读写锁、`Condition`、死锁怎么避。  
> 选型总表见 [[01-多线程与并发]]。

# 1. ReentrantLock（悲观 · 显式可重入）

- **可重入**：同一线程可多次 `lock()`。
- 比 `synchronized` 多：`lockInterruptibly()`、`tryLock(timeout)`、**公平/非公平**、多个 `Condition`。

```java
private final ReentrantLock lock = new ReentrantLock();

public void update() {
    lock.lock();
    try {
        // 临界区
    } finally {
        lock.unlock(); // 必须 finally，否则死锁风险
    }
}
```

| 对比 synchronized | 何时用 Lock |
|-------------------|-------------|
| 代码更啰嗦 | 需要超时、可中断、公平策略 |
| 功能更灵活 | 需要多个条件队列（`newCondition()`） |

```
同一线程可重入：第 1 次 lock → count=1；第 2 次 lock → count=2
unlock 两次后 count=0 才真正释放
```

公平 vs 非公平：默认非公平、吞吐通常更高；实现细节见章末 AQS 选修。

# 2. ReadWriteLock（读共享、写独占）

- **读锁**：多线程可同时持有。
- **写锁**：独占，与读/写互斥。

```java
ReadWriteLock rw = new ReentrantReadWriteLock();
rw.readLock().lock();
try { /* 读缓存 */ } finally { rw.readLock().unlock(); }

rw.writeLock().lock();
try { /* 写缓存 */ } finally { rw.writeLock().unlock(); }
```

适合：读远多于写的缓存、配置表。

| 当前持有 | 再申请读锁 | 再申请写锁 |
|----------|------------|------------|
| 无 | 允许 | 允许 |
| 读锁（一个或多个） | 允许 | 阻塞 |
| 写锁 | 阻塞 | 阻塞 |

# 3. StampedLock（乐观读）

- **`tryOptimisticRead()`**：假定没有写，先读，再 `validate(stamp)` 检查期间是否发生过写。
- 验证失败则升级为悲观读锁。

```java
StampedLock sl = new StampedLock();
long stamp = sl.tryOptimisticRead();
double value = readFromMemory();
if (!sl.validate(stamp)) {
    stamp = sl.readLock();
    try { value = readFromMemory(); } finally { sl.unlockRead(stamp); }
}
```

| 场景 | 选择 |
|------|------|
| 读极多、写很少、允许偶尔校验失败重读 | 乐观读 |
| 写频繁或逻辑复杂 | `ReadWriteLock` 或 `synchronized` |

# 4. Condition（Lock 上的多条件等待）

- 由 `lock.newCondition()` 创建；`await` / `signal` 对应 `wait` / `notify`。
- 可挂多个条件队列（典型：队列「非空」「非满」）。
- 同样必须在持锁时调用；条件用 **`while`** 判断。

```java
private final ReentrantLock lock = new ReentrantLock();
private final Condition notEmpty = lock.newCondition();
private final Condition notFull = lock.newCondition();

public void take() throws InterruptedException {
    lock.lock();
    try {
        while (queue.isEmpty()) notEmpty.await();
        // take
        notFull.signal();
    } finally {
        lock.unlock();
    }
}
```

```
wait/notify：synchronized → 唯一等待集
Condition：ReentrantLock → notEmpty / notFull → 各自 await/signal
```

`ArrayBlockingQueue` 等阻塞队列底层靠 `Condition`（容器篇）。监视器版见上一篇。

# 5. 死锁与排查

**四个必要条件**：互斥、占有且等待、不可抢占、循环等待。

```
线程 1 持有锁 A，等待锁 B
线程 2 持有锁 B，等待锁 A  → 循环等待 → 死锁
```

**避免**：固定加锁顺序、缩小锁粒度、避免持锁做 IO、`tryLock` 超时放弃。

**排查**：线程 dump 看 `BLOCKED` 与锁持有者（`jstack`）。CPU 100 / 卡死优先看线程栈，不是先调堆（JVM 排障见 Java 索引进阶篇）。

# 小结

- 需要超时 / 公平 / 多条件 → `ReentrantLock` + `Condition`。
- 读多写少 → `ReadWriteLock` 或 `StampedLock` 乐观读。
- 死锁靠固定顺序 + `tryLock`；简单互斥仍回上一篇。

下一篇：[[07-原子类与CAS]]
返回：[[01-多线程与并发]] · [[01-编程基础/JAVA/00-总览/00-索引]]
