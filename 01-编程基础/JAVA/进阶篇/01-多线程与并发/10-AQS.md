> 上一篇：[[09-协作工具]]  
> **选修**：本篇只回答 AQS 长什么样，方便读 `ReentrantLock` / `Semaphore` 源码。  
> CAS / 原子类用法见章首地图中的原子类篇；不挡主线。

# 1. AQS 框架（AbstractQueuedSynchronizer）

`ReentrantLock`、`Semaphore`、`CountDownLatch`、`ReentrantReadWriteLock` 等内部都依赖 AQS。

## 1.1 核心模型

```mermaid
flowchart LR
  subgraph aqs [AQS]
    S[state变量]
    Q[CLH等待队列]
  end
  T[线程] -->|tryAcquire CAS| S
  S -->|失败| Q
  Q -->|park/unpark| T
```

| 组件 | 作用 |
|------|------|
| `state` | 资源状态（重入次数、剩余 permit、倒计时等，子类定义语义） |
| 队列 | 获取失败则入队阻塞，释放时唤醒后继 |
| CAS | 修改 `state`、入队出队 |

## 1.2 与悲观锁、原子类的关系

- AQS 实现的 `ReentrantLock` 是**悲观锁**（先抢 `state` 成功才算拿到锁）。
- 原子类的 CAS 是**乐观**路径，层次不同；常配合（锁内保护多变量，锁外用 `LongAdder` 做指标）。

# 2. 公平锁 vs 非公平锁（ReentrantLock）

```java
ReentrantLock fair = new ReentrantLock(true);   // 按队列顺序，吞吐略低
ReentrantLock unfair = new ReentrantLock(false); // 默认，允许插队，吞吐高
```

用法侧只需记默认非公平；实现细节才落到本篇。

# 小结

| 问题 | 结论 |
|------|------|
| AQS 是什么 | `state + 等待队列 + CAS` |
| 何时读本篇 | 要跟源码或弄清公平/非公平时 |
| 日常选型 | 仍看章首选型速查 |

下一篇（JVM）：见 [[01-编程基础/JAVA/00-总览/00-索引]]
返回：[[01-多线程与并发]] · [[01-编程基础/JAVA/00-总览/00-索引]]
