> 上一篇：[[01-定位与选型]]  
> Topic 是日志的名字；分区是并行与顺序的边界；Offset 是组内「读到哪了」。

# 1. Topic 与分区

一个 Topic 分成一个或多个 **Partition**。每条消息只进一个分区。**同一个分区内有序**；跨分区不保证全局顺序。

分区数决定消费并行上限（一个分区同一时间只能被组内一个消费者占用）。生产上按吞吐估，事后加分区容易，**减分区和保证按某个业务键的全局顺序**都很难。需要「同一用户的事件有序」就把该用户的键作为分区键，让他们进同一分区。

# 2. Offset

分区里每条记录一个偏移量 0,1,2,…。消费者组为每个分区记一个「下一个要读」的位置（提交的 offset）。

- 组 A 和组 B 互不影响，各自有一份进度。  
- 组内重平衡时分区会换消费者，靠已提交 offset 接上，而不是从头或从最新之间瞎猜（策略可配，但要知道默认可能从 latest 开始，**新组会看不到旧日志**）。

Broker 保留日志，即使所有组都读过。这是和队列「消费完就没了」最大的体感差别。

# 3. 副本与 ISR

每个分区有一个 leader 和若干 follower，分散在不同 Broker 上。生产者和消费者默认都只和 leader 打交道，follower 从 leader 拉数据。

```mermaid
flowchart TB
  subgraph ctl[KRaft controller 仲裁：3 节点]
    k1[controller 1<br/>active]
    k2[controller 2]
    k3[controller 3]
  end
  subgraph b1[Broker 1]
    p0L[orders-0 leader]
    p1F1[orders-1 follower]
  end
  subgraph b2[Broker 2]
    p1L[orders-1 leader]
    p2F1[orders-2 follower]
  end
  subgraph b3[Broker 3]
    p2L[orders-2 leader]
    p0F1[orders-0 follower]
  end
  p0L -.复制.-> p0F1
  p1L -.复制.-> p1F1
  p2L -.复制.-> p2F1
  k1 -->|元数据：谁是 leader、ISR 是谁| b1
  k1 --> b2
  k1 --> b3
```

**ISR**（in-sync replicas）是「跟得上 leader 的副本集合」，包括 leader 自己。follower 落后太久会被踢出 ISR，追上了再加回来。leader 挂了，只从 ISR 里选新 leader，于是已确认的数据不丢。

和「写成功」相关的三个旋钮（下一篇细讲生产者）：

| 配置 | 作用 |
|------|------|
| `replication.factor=3` | 每个分区 3 份 |
| `min.insync.replicas=2` | ISR 少于 2 时，`acks=all` 的写入直接失败 |
| 生产者 `acks=all` | 等 ISR 里所有副本写入才算成功 |

三者组合起来：允许挂一台 Broker 不丢已确认数据，也不停写。单节点 Demo 没有真正的副本语义。

# 4. KRaft：元数据不再放 ZooKeeper

**Kafka 4.0 删除了 ZooKeeper 模式，只剩 KRaft。** 集群元数据（Topic、分区、leader、ISR、配置）由一组 controller 节点用 Raft 协议维护，存成一个内部元数据日志，Broker 订阅这份日志。

- 生产常见：3 或 5 个专用 controller，与 Broker 分开部署；开发可以一个进程兼任两种角色。
- 少一套 ZooKeeper 集群要运维，分区数上限和故障切换速度也比 ZooKeeper 时代好。
- 从 3.x 的 ZooKeeper 集群升级，要先在 3.x 上完成迁移到 KRaft，再升 4.x。不能跨过去。

# 5. 消费协议的新变化

只需知道存在，客户端版本对上再启用：

- **新一代消费者组协议（KIP-848）**：4.0 起正式可用。分区分配由 Broker 端协调，成员增减时只调整受影响的分区，不再「全组停下来重新分」。旧协议仍是默认，客户端设 `group.protocol=consumer` 启用。对重平衡频繁的组收益最大。
- **共享组（KIP-932，Queues for Kafka）**：让同一分区的消息可以被组内多个消费者并行处理、逐条确认，更像传统队列。4.x 中仍在逐步成熟，生产使用前查当前版本的发布说明。

# 6. 常见坑

- 分区键用随机：相关事件打散，业务上要的顺序没了。  
- `replication.factor=3` 却 `min.insync.replicas=1`：ISR 缩到只剩 leader 也照样写，leader 一挂就丢。  
- 某几台 Broker 上 leader 扎堆：负载不均，用 `kafka-leader-election.sh` 做优先 leader 选举。  
- 照旧教程写 `--zookeeper` 参数：4.x 的命令行只认 `--bootstrap-server`。  
- 分区过少：加消费者也不变快。  
- 把 offset 当主键去 MySQL 对账却不记 Topic+分区：三个数字才定位一条。

# 小结

- 有序范围是分区，不是整个 Topic。  
- Offset 是消费者组在分区上的书签；多组可同时读同一日志。  
- 日志在 Broker 上按保留策略过期，与是否被消费无关。
- 副本分 leader / follower，ISR 决定 `acks=all` 的含义；配 `min.insync.replicas`。
- 4.x 只有 KRaft；新消费者组协议与共享组按版本逐步启用。

下一篇：[[03-生产者与消费者组]]  
返回：[[05-数据库与中间件/00-索引|05-数据库与中间件]]
