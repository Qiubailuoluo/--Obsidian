> 上一篇：[[03-Gateway与调用链#业务调用链|业务调用链]]  
> **选修**（主线可跳过）。未确认「必须跨库原子提交」前不要上。

# 1. 定位

**Seata**：分布式事务方案（常见 AT / TCC 等模式）。解决「多个服务、多个库，要成功都成功、失败都回滚」的一类问题。

它解决不了：业务上本就不该强一致的场景；也替代不了清晰的限界上下文与幂等设计。

# 2. 何时才考虑

| 更合适 | 优先考虑 Seata |
|--------|----------------|
| 本地 `@Transactional` + 消息最终一致 | 监管/资金等强一致，且已评估复杂度 |
| 单库单体 | 多服务多数据源必须同进同退 |
| 能改成同步编排 + 补偿 | 团队已有 Seata 运维经验 |

# 3. 要动哪（口径级）

| 项 | 说明 |
|----|------|
| 依赖 | Seata Spring Boot Starter（版本跟 Cloud Alibaba 线） |
| 服务端 | 独立 Seata Server；事务存储与锁存储需规划 |
| 配置 | `tx-service-group`、注册到 Nacos 等 |
| 代码 | 入口加全局事务注解；各服务数据源需按模式代理 |

具体坐标与注解以当前 Alibaba / Seata 文档为准；本篇不贴易过期的全文配置。

# 4. 与本地事务的边界

```text
单服务单库 → Spring @Transactional（Boot / Spring 机制篇）
多服务多库强一致 → Seata（本篇）
多服务最终一致 → MQ + 本地表 / 补偿（往往更简单）
```

# 5. AT 模式两阶段

AT 是 Seata 默认模式：业务照常写本地 SQL，Seata 代理数据源自动记录前后镜像（`undo_log`）。

```mermaid
sequenceDiagram
  participant TM as order-service（TM，发起方）
  participant TC as Seata Server（TC）
  participant RM1 as order 库（RM）
  participant RM2 as stock-service 库（RM）
  TM->>TC: 开启全局事务，拿 XID
  Note over TM,RM2: 一阶段：各分支本地提交
  TM->>RM1: 本地 SQL（带 XID）
  RM1->>RM1: 执行 SQL、记 undo_log（未提交）
  RM1->>TC: 注册分支、申请全局锁
  RM1->>RM1: 本地提交
  TM->>RM2: Feign 调用，XID 随请求头传递
  RM2->>RM2: 执行 SQL、记 undo_log（未提交）
  RM2->>TC: 注册分支、申请全局锁
  RM2->>RM2: 本地提交
  alt 全部成功
    TM->>TC: 全局提交
    TC-->>RM1: 二阶段提交：异步删 undo_log
    TC-->>RM2: 二阶段提交：异步删 undo_log
  else 任一失败
    TM->>TC: 全局回滚
    TC-->>RM1: 二阶段回滚：按 undo_log 还原
    TC-->>RM2: 二阶段回滚：按 undo_log 还原
  end
```

| 角色 | 是谁 |
|------|------|
| TC（事务协调者） | 独立部署的 Seata Server |
| TM（事务管理器） | 加全局事务注解的发起方 |
| RM（资源管理器） | 各服务被代理的数据源 |

要点：一阶段就已本地提交，靠**全局锁**防止别的全局事务改同一行；每个库都要建 `undo_log` 表。TCC 模式则由业务自己写 Try / Confirm / Cancel 三个方法，侵入大但不依赖 undo 日志。

# 6. 验证（若启用）

1. 全局成功：两库数据都在。  
2. 第二库失败：第一库回滚或按模式补偿完成。  
3. Seata Server 宕机时的行为符合预期（失败可见，不静默脏写）。

# 7. 小结

- AT = 一阶段本地提交 + undo_log，二阶段提交删日志、回滚按日志还原。  
- Cloud 主线到 [[03-Gateway与调用链#业务调用链|业务调用链]] 即可交付学习目标。  
- Seata 是选修重器；上之前先问「能否最终一致」。  
- 返回 Cloud 总览：[[01-版本与BOM|01-版本与BOM]]。

返回：[[01-版本与BOM|01-版本与BOM]]
