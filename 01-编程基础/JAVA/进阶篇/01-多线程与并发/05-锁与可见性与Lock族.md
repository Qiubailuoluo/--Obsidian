# 锁与可见性

> 本篇属**保护层**：共享数据怎么**互斥**、怎么保证**看见**、怎么在监视器上**等通知**。  
> 整章三层与选型见 [[01-多线程与并发]]。

## 1. 悲观 / 乐观（本层入口）

| 类型 | 思想 | Java 中的体现 | 适用 |
|------|------|---------------|------|
| **悲观锁** | 默认会抢，先加锁再操作 | `synchronized`、`ReentrantLock`、`ReadWriteLock` | 写多、冲突多、临界区复杂 |
| **乐观锁** | 默认不冲突，提交时检测 | `Atomic*`、CAS、`StampedLock.tryOptimisticRead` | 读多写少、简单计数 |

```
悲观：尝试获锁 → 拿不到则阻塞 → 访问 → 释放
乐观：直接读/算 → CAS 或 validate 成功？→ 否则重试或升级悲观读
```

本篇写悲观路径的 JVM 内置手段；乐观计数见章首地图中的原子类篇。

## 2. synchronized（悲观 · JVM 内置）

- 互斥：同一时刻只有一个线程进入同步块。
- 可标在**实例方法**（锁是 `this`）、**静态方法**（类对象）、**任意对象**。

```java
private final Object lock = new Object();
private int counter;

public void incr() {
    synchronized (lock) {
        counter++;
    }
}
```

| 优点 | 缺点 |
|------|------|
| 语法简单，JVM 优化成熟（锁升级） | 不可中断等待、不可尝试超时、只有一个等待集合（`wait`） |

**锁升级（了解）**：无竞争 → 偏向锁 → 轻量级锁（CAS 自旋）→ 重量级锁（OS Mutex）。偏向锁在 JDK 15 起默认关闭并废弃，JDK 17 及以后按“无锁 → 轻量级 → 重量级”理解即可。

简单互斥优先 `synchronized`。要超时 / 中断 / 多条件 → 下一篇 Lock 族。

## 3. volatile（可见性 · 非互斥）

先看问题从哪来。Java 内存模型（JMM）把内存抽象成两层：所有共享变量在**主内存**；每个线程有自己的**工作内存**（对应 CPU 缓存、寄存器），读写先在工作内存里做，什么时候同步回主内存不确定。

```mermaid
flowchart TB
    subgraph T1["线程 A"]
        W1["工作内存<br/>running = false（刚改）"]
    end
    subgraph T2["线程 B"]
        W2["工作内存<br/>running = true（旧副本）"]
    end
    M["主内存<br/>running"]
    W1 -- "写回（store / write）" --> M
    M -- "读入（read / load）" --> W2
    W2 -. "没有 volatile：可能一直读自己的旧副本" .-> W2
```

`volatile` 的作用：写操作立刻刷回主内存，读操作每次都从主内存取，并且在它前后插入内存屏障，禁止相关的指令重排序。用 JMM 的话说，对一个 volatile 变量的写 **happens-before** 之后对它的读。`synchronized` 的解锁 / 加锁也建立同样的 happens-before 关系，所以锁同时保证了可见性。

- 保证**写后对其它线程可见**（禁止部分重排序）。
- **不保证** `i++` 这类读-改-写的原子性。

```java
private volatile boolean running = true;

public void stop() {
    running = false;
}

public void loop() {
    while (running) { /* work */ }
}
```

| 适合 | 不适合 |
|------|--------|
| 状态标志、单次写后多次读 | 依赖旧值做更新的计数器（用原子类或锁） |

双重检查锁里的 `volatile` 也是这个原因（设计模式章会碰到，此处不展开）。

## 4. wait / notify（监视器上的等通知）

- 必须在对应对象的 `synchronized` 块内调用。
- `wait` 会**释放锁**并进入 WAITING；被 `notify` / `notifyAll` 唤醒后要**重新抢锁**。
- 条件判断务必写在 **`while`** 里（防虚假唤醒）。

```java
synchronized (lock) {
    while (!ready) {
        lock.wait();
    }
}

synchronized (lock) {
    ready = true;
    lock.notifyAll();
}
```

| | `wait/notify` | `Condition`（下一篇） |
|--|---------------|------------------------|
| 配合 | `synchronized` | `Lock` |
| 等待集 | 每个监视器**一个** | 可多个（如非空 / 非满） |

生产里多条件队列优先 `Condition`；阻塞队列底层也靠它（容器篇）。

## 5. 同步 vs 异步（调用是否阻塞）

这里说的是**调用方是否阻塞等结果**，不是锁的类型名。不要和悲观 / 乐观混谈。

| 模型 | 调用方行为 | 典型 API |
|------|------------|----------|
| **同步** | 一直等到结果 | `lock()`、`Future.get()`、`CountDownLatch.await()` |
| **异步** | 提交后立即返回 | `CompletableFuture.supplyAsync`、`submit` 不立刻 `get` |

```java
Integer x = executor.submit(() -> 1 + 1).get(); // 同步：main 阻塞到 2

CompletableFuture.supplyAsync(() -> 1 + 1, executor)
    .thenAccept(v -> System.out.println(v)); // 异步
```

异步编排主场在协作工具篇。

## 小结

- 简单互斥默认 `synchronized`；只要标志可见用 `volatile`。
- `wait` 必须配 `synchronized`，条件用 `while`；多条件队列换 `Condition`。
- 要超时 / 公平 / 死锁规避 → 下一篇；单变量乐观更新 → 原子类篇。

# Lock族

> 本篇属**保护层**：显式 **Lock** 比 `synchronized` **多什么**、读写锁、`Condition`、死锁怎么避。  
> 选型总表见 [[01-多线程与并发]]。

## 1. ReentrantLock（悲观 · 显式可重入）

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

## 2. ReadWriteLock（读共享、写独占）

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

## 3. StampedLock（乐观读）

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

## 4. Condition（Lock 上的多条件等待）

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

## 5. 死锁与排查

**四个必要条件**：互斥、占有且等待、不可抢占、循环等待。

```
线程 1 持有锁 A，等待锁 B
线程 2 持有锁 B，等待锁 A  → 循环等待 → 死锁
```

**避免**：固定加锁顺序、缩小锁粒度、避免持锁做 IO、`tryLock` 超时放弃。

**排查**：线程 dump 看 `BLOCKED` 与锁持有者（`jstack`）。CPU 100 / 卡死优先看线程栈，不是先调堆（JVM 排障见 Java 索引进阶篇）。

## 小结

- 需要超时 / 公平 / 多条件 → `ReentrantLock` + `Condition`。
- 读多写少 → `ReadWriteLock` 或 `StampedLock` 乐观读。
- 死锁靠固定顺序 + `tryLock`；简单互斥仍回上一篇。
