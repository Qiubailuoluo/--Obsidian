> 上一篇：[[03-消息可靠性与死信#幂等与死信|幂等与死信]]  
> 4.x 里声明队列先选类型：要高可用用 Quorum，要回放用 Stream，经典队列只剩单节点场景。

# 1. 4.x 改了什么

先结论：**经典镜像队列（mirrored queue）在 4.0 被移除**。以前靠 `ha-mode` 策略把经典队列复制到多节点的做法不再生效，高可用改用 Quorum 队列。

| 队列类型 | 声明参数 | 复制 | 适合 |
|----------|----------|------|------|
| Classic | 默认（或 `x-queue-type=classic`） | 不复制，只在一个节点 | 临时队列、exclusive 队列、可丢的场景 |
| Quorum | `x-queue-type=quorum` | Raft，多数派 | 业务事件的默认选择 |
| Stream | `x-queue-type=stream` | Raft 复制的追加日志 | 回放、大扇出、长保留 |

同时要知道的几项 4.x 变化：

- **原生 AMQP 1.0**：4.0 起 AMQP 1.0 成为核心协议，不再走插件转换。0.9.1 客户端照常可用，两种协议可以连同一个 Broker。
- 元数据存储从 Mnesia 逐步换成基于 Raft 的 Khepri，集群分区后的恢复行为更可预期。具体哪个小版本默认启用，以官方发布说明为准。
- 升级前先确认没有依赖镜像队列的策略；3.x 集群通常要先把镜像队列迁成 Quorum，再升到 4.x。

# 2. Quorum 队列

Quorum 队列用 Raft 在多个节点上各存一份。写入要多数副本确认，leader 挂了，剩下的多数派选出新 leader 继续服务。

```mermaid
flowchart LR
  P[生产者] --> L
  subgraph Q[Quorum 队列 order.created：3 副本]
    L[leader<br/>节点 1]
    F1[follower<br/>节点 2]
    F2[follower<br/>节点 3]
  end
  L -->|复制日志| F1
  L -->|复制日志| F2
  L --> C[消费者]
```

3 副本容忍 1 个节点故障，5 副本容忍 2 个。副本数是奇数，偶数不多容错。

和经典队列相比，行为差异：

| | Quorum | 说明 |
|--|--------|------|
| 持久化 | 必须 durable | 不能声明成非持久或 exclusive |
| 毒消息 | 内置投递次数上限 | 4.0 起默认 `delivery-limit` 为 20，超过就丢弃或进死信（配了 DLX 时） |
| 死信 | 支持 at-least-once 死信 | 比经典队列的「尽力转发」可靠 |
| 优先级 | 支持，但只有高 / 普通两档 | 别指望 0～255 级 |
| 内存 | 消息体落盘，内存里只留索引 | 积压时比经典队列稳 |
| 吞吐 | 单队列写入比经典队列低 | 换来的是复制与一致 |

`delivery-limit` 直接回应了上一篇的「毒消息转圈」：消费者反复 Nack requeue，到上限就会离开队列。所以 Quorum 队列一定要配死信，否则超过次数的消息就静默丢了。

本机单节点也能声明 Quorum 队列（1 个副本），开发和生产保持同一种队列类型，避免上线才发现参数不兼容。

# 3. Stream

Stream 是 RabbitMQ 里的追加日志，思路接近 Kafka：消息写进去不因消费而删除，按保留策略过期；每个消费者自己指定从哪开始读。

```mermaid
flowchart LR
  P[生产者] --> S["Stream：0 1 2 3 4 5 6 ..."]
  S -->|offset=first| A[补数任务]
  S -->|offset=next| B[实时消费]
  S -->|timestamp=昨天 0 点| C[重放]
```

| 要点 | 做法 |
|------|------|
| 读的位置 | 消费时带 `x-stream-offset`：`first`、`last`、`next`、具体 offset、时间戳 |
| 保留 | 队列参数 `x-max-age`（如 `7D`）、`x-max-length-bytes` |
| 用 AMQP 0.9.1 读 | 必须设 prefetch、手动 Ack（Ack 只用于流控，不会删消息） |
| 高吞吐 | 启用 `rabbitmq_stream` 插件，客户端走 Stream 协议（端口 5552） |
| 水平扩展 | Super Stream：按分区键拆成多个 Stream，类似 Kafka 的分区 |

什么时候用 Stream 而不是直接上 Kafka：已经有 RabbitMQ 集群，只是少数场景要回放或大量消费者读同一份数据，量级不到需要独立日志集群。全公司级别的数据管道、几十个下游、要和流处理生态（Flink、Connect）对接，仍然是 Kafka。

# 4. 怎么选

```text
要不要回放 / 多个消费者各读一份？
  ├─ 要 → Stream（量级很大、生态要求高 → Kafka）
  └─ 不要 → 消息丢了能接受吗？
        ├─ 能（临时、exclusive、单节点开发）→ Classic
        └─ 不能 → Quorum（默认）
```

可以用策略或 vhost 的默认队列类型，让应用不写 `x-queue-type` 也落到 Quorum。注意：**队列类型声明后不能改**，同名队列用不同参数重复声明会报 `PRECONDITION_FAILED`。

# 5. 常见坑

- 从 3.x 搬来的 `ha-mode` 策略还在，以为仍是镜像队列：4.x 里它不生效，队列其实只在一个节点。
- Quorum 队列没配死信：超过 `delivery-limit` 的消息被丢弃，日志里只有一行。
- 用 Stream 当工作队列：消息不会因 Ack 消失，多个消费者都会读到同一条，变成「每条处理 N 遍」。
- 两节点集群跑 Quorum：挂一个就失去多数派，队列不可用。至少 3 节点。
- 代码里声明 classic，运维侧预建 quorum：启动时 `PRECONDITION_FAILED`，应用起不来。

# 小结

- 4.x 没有镜像队列了；业务事件默认 Quorum 队列，至少 3 节点。
- Quorum 自带投递次数上限，必须配死信。
- Stream 是可回放的追加日志，读位置由消费者指定；大规模数据管道仍用 Kafka。
- 4.0 起 AMQP 1.0 是原生协议；队列类型声明后不可改，开发与生产保持一致。

下一篇：[[05-数据库与中间件/00-索引|05-数据库与中间件]]  
返回：[[05-数据库与中间件/00-索引|05-数据库与中间件]]
