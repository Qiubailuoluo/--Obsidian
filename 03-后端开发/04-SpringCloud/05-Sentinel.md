> 上一篇：[[04-OpenFeign]]

# 1. 定位

**Sentinel**（Spring Cloud Alibaba）：限流、熔断、降级、系统保护。保护自己不被下游拖垮，也保护下游不被自己打爆。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-cloud-starter-alibaba-sentinel`；对接 Feign/Gateway 按文档加适配依赖 |
| 配置 | `spring.cloud.sentinel.transport.dashboard`（可选控制台） |
| 规则 | 流控 / 降级规则（控制台或文件/Nacos 持久化） |
| 代码 | `@SentinelResource` 或网关/Feign 自动埋点 |

# 3. 步骤（口径）

1. 引入 Starter，能连上 Dashboard（学习期）或仅本地规则。  
2. 对 Feign 客户端或 Controller 资源名配置 QPS 限流。  
3. 对慢调用 / 异常比例配置熔断，给出 fallback。  
4. 生产规则建议持久化（Nacos 等），避免控制台重启丢规则。

```java
@SentinelResource(value = "getUser", fallback = "getUserFallback")
public UserResponse getUser(Long id) { … }

public UserResponse getUserFallback(Long id, Throwable ex) {
    // 返回兜底，勿再调同一下游形成环
    return UserResponse.degraded();
}
```

# 4. 流程

```text
请求进入资源 → Sentinel 槽位链（限流/熔断判断）→ 通过则调业务 / Feign
                                    └→ 阻断则 fallback 或快速失败
```

熔断器的三态（Sentinel 与 Resilience4j 思路一致）：

```mermaid
stateDiagram-v2
  [*] --> Closed
  Closed --> Open: 统计窗口内慢调用比例 / 异常比例 / 异常数超阈值
  Open --> HalfOpen: 熔断时长到期
  HalfOpen --> Closed: 探测请求成功
  HalfOpen --> Open: 探测请求仍失败
  note right of Open: 直接走 fallback，不再调下游
  note right of HalfOpen: 放少量请求试探下游是否恢复
```

# 5. 验证

1. 把 QPS 调到极低，压测出现限流（默认或自定义异常/返回）。  
2. 下游人为延迟或错误，触发熔断后一段时间内走 fallback。  
3. 恢复下游后，半开/恢复策略符合规则配置。

# 6. 和 Resilience4j 对比

| 维度 | Sentinel | Resilience4j |
|------|----------|--------------|
| 出身 | 阿里，Spring Cloud Alibaba 一员 | 社区库，Spring Cloud CircuitBreaker 的默认实现之一 |
| 规则管理 | Dashboard 动态改，可持久化到 Nacos | 主要靠 yaml / 代码，改了要重启或自建刷新 |
| 能力 | 流控（QPS / 线程数 / 热点参数）、熔断、系统自适应保护 | 熔断、重试、限流、舱壁、超时，按装饰器组合 |
| 接入 | `@SentinelResource`；Gateway / Feign 自动适配 | 注解或函数式装饰；配合 Micrometer 出指标 |
| 运维 | 需部署 Dashboard（学习期可选） | 无额外进程 |

选型：已用 Nacos + Alibaba 全家桶、要控制台动态调规则 → Sentinel；不想多一个进程、团队偏 Spring 官方栈 → Resilience4j（经 `spring-cloud-starter-circuitbreaker-resilience4j`）。单机方法级的简单重试与并发限制，Framework 7 已内置 `@Retryable` / `@ConcurrencyLimit`，见 Boot 章「Boot 4 与新特性」。

# 7. 小结

- 限流保护系统；熔断隔离故障，状态在 Closed / Open / HalfOpen 间切换。  
- Sentinel 胜在动态规则与控制台；Resilience4j 胜在轻量无进程。  
- 串完整链路验证 → [[03-Gateway与调用链#业务调用链|业务调用链]]。

下一篇：[[03-Gateway与调用链#业务调用链|业务调用链]]  
返回：[[01-版本与BOM|01-版本与BOM]]
