> 上一篇：[[05-数据库与中间件/00-索引|05-数据库与中间件]]  
> 消息为什么不直接丢进队列；Producer、Exchange、Queue、Binding 各干什么。

# 1. 什么时候需要 MQ

应用同步做完所有事：下单、扣库存、发短信、写审计，链路又长又脆。有些事**可以稍后、可以失败重试、可以对着另一条进程说**，就拆出去。RabbitMQ 在本专栏里承担这件事。

先问目的，再决定上不上：

| 目的 | 合适吗 |
|------|--------|
| 解耦：下单成功后通知积分、邮件 | 合适 |
| 削峰：短时写入超过下游处理能力 | 合适 |
| 最终一致：先写订单，库存异步对上 | 合适，但要幂等 |
| 「想用消息显得分布式」 | 不合适 |

Kafka 更偏日志、高吞吐、可回放长历史，对照本专栏 `08-Kafka`。业务事件默认仍用 RabbitMQ。

# 2. AMQP 里的角色

生产者**不把消息写进队列**。它发给交换机；交换机按绑定把副本送到队列；消费者从队列取。

```mermaid
flowchart LR
  P[Producer] --> EX[Exchange]
  EX -->|binding + routing key| Q1[Queue A]
  EX --> Q2[Queue B]
  Q1 --> C1[Consumer A]
  Q2 --> C2[Consumer B]
```

| 角色 | 职责 |
|------|------|
| Producer | 发到指定 Exchange，带 routing key |
| Exchange | 按类型和绑定做路由，自己不存业务消息 |
| Queue | 存消息，直到被消费或过期 |
| Binding | Exchange 到 Queue 的规则 |
| Consumer | 从队列取，处理完再确认（确认篇） |

vhost 是权限与命名空间。连错 vhost 会表现为「发了但谁也收不到」，先核对这个再查代码。

# 3. 命名

交换机、队列、routing key 是契约。建议带业务域：`order.exchange`、`order.created.queue`、`order.created`。临时名、环境混用，联调会把别人的队列洗掉。

持久化：交换机、队列、消息都可以标 durable。进程重启后还在不在，取决于这三处都声明对。只把队列标持久、消息是 transient，重启仍丢。

# 4. 本机起起来

锚点 **RabbitMQ 4.x**，用带管理界面的镜像。默认的 `guest` 只允许本机回环登录，直接设一个自己的账号：

```bash
docker run -d --name rabbitmq \
  -p 5672:5672 -p 15672:15672 \
  -e RABBITMQ_DEFAULT_USER=app \
  -e RABBITMQ_DEFAULT_PASS="${RABBITMQ_PASSWORD}" \
  rabbitmq:4-management
```

```bash
docker exec rabbitmq rabbitmq-diagnostics -q ping
docker exec rabbitmq rabbitmqctl list_vhosts
```

`ping` 回 `Ping succeeded`，浏览器能打开 `http://127.0.0.1:15672` 并用上面的账号登录，就算通。5672 给应用，15672 给人；云主机上两者都不对公网。

# 5. 常见坑

- 直连队列名发送，跳过 Exchange：AMQP 允许 default exchange，但团队契约会乱，本专栏按「必经交换机」来想。
- 队列不存在、交换机不存在：默认可能把消息丢掉（视 mandatory / 确认配置）。下一篇路由，再下一篇确认。
- 用 Redis List 冒充 MQ：没有路由、没有确认模型、没有死信。
- 用 `guest` 从别的机器连：默认被拒，报认证失败。

# 小结

- MQ 用来解耦、削峰、最终一致，不是标配装饰。
- 消息路径是 Producer → Exchange → Binding → Queue → Consumer。
- 名字和 vhost 是契约；持久化要交换机、队列、消息一起声明。

下一篇：[[02-交换机类型]]  
返回：[[05-数据库与中间件/00-索引|05-数据库与中间件]]
