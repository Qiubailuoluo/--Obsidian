> 上一篇：[[02-Nacos]]

# 1. 定位

**Spring Cloud Gateway**：对外唯一 HTTP 入口。路由到 Nacos 上的服务；可挂鉴权、限流、日志等过滤器。  
基于 WebFlux，**不要**在同一应用里按传统 MVC 思路硬塞阻塞式过滤器而不查文档。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-cloud-starter-gateway-server-webflux`（2025.0 起的新名，旧名 `spring-cloud-starter-gateway` 已弃用）；发现：`…-nacos-discovery` |
| 注意 | Gateway 与 `spring-boot-starter-web`（MVC）不要混在同一模块抢服务器 |
| 配置 | `spring.cloud.gateway.routes` 或发现路由 |
| 进程 | 独立 `gateway` 模块 |

# 3. 步骤

按服务名转发（需已注册到 Nacos）：

```yaml
spring:
  application:
    name: gateway
  cloud:
    nacos:
      discovery:
        server-addr: ${NACOS_ADDR:127.0.0.1:8848}
    gateway:
      server:
        webflux:
          discovery:
            locator:
              # 学习期可用；生产常改手写路由
              enabled: true
              lower-case-service-id: true
```

手写路由示例：

```yaml
spring:
  cloud:
    gateway:
      server:
        webflux:
          routes:
            - id: user-service
              uri: lb://user-service
              predicates:
                - Path=/api/users/**
              filters:
                - StripPrefix=0
```

2025.0 起属性前缀为 `spring.cloud.gateway.server.webflux.*`；旧前缀 `spring.cloud.gateway.*` 已弃用，过渡期可引 `spring-boot-properties-migrator` 兼容并在启动日志里列出待改项。`lb://` 表示经负载均衡解析服务名。鉴权 Filter、统一 401 策略与 [[../05-业务实现/02-登录与JWT/00-总览]] 分工：Gateway 做入口校验，服务内仍可做资源级校验。

# 4. 流程

```
前端请求
    ↓
Gateway（网关，统一入口、鉴权、限流、路由）
    ↓（Gateway去Nacos查询服务地址，查询完断开和Nacos连接）
Nacos【注册中心】：返回order-service的实例IP端口（**不转发请求**）
    ↓（Gateway拿到地址，转发http包）
order-service微服务
    ↓
Controller → Service → Mapper
```
一次请求从入口到下游服务、再经 Feign 调第二个服务的完整时序：

```mermaid
sequenceDiagram
  participant C as 前端
  participant GW as Gateway
  participant LB as LoadBalancer
  participant N as Nacos
  participant O as order-service
  participant F as Feign 代理
  participant U as user-service
  C->>GW: GET /api/order/1
  GW->>GW: 路由匹配 + 全局 Filter（鉴权、限流）
  GW->>LB: 解析 lb://order-service
  LB->>N: 查实例列表（本地有缓存，不是每次都查）
  N-->>LB: [ip:port, …]
  LB-->>GW: 选中一台
  GW->>O: 转发 HTTP
  O->>F: userClient.getById(42)
  F->>LB: 解析 user-service
  LB-->>F: 选中一台（同样走 Nacos 实例缓存）
  F->>U: HTTP GET /api/users/42
  U-->>F: Result<UserVO>
  F-->>O: 反序列化结果
  O-->>GW: 响应
  GW-->>C: 响应
```

## 完整拆解每一步

1. **前端 / 客户端发起 HTTP 请求** 例如：`http://gateway的ip:9999/api/order/list` 请求**直接打到 Gateway**（Gateway 是整个微服务集群的入口，统一网关）


2. **Gateway 收到请求** Gateway 里面配置了路由规则：`/api/order/**` 转发到 `order-service` 这个服务名（Gateway 不知道 order-service 实例在哪，**它要去 Nacos 拉取服务实例列表）**


3. **Gateway 调用 Nacos（服务注册中心）查询** Gateway 问 Nacos：`order-service` 有哪些可用实例（IP + 端口） Nacos 返回实例清单，然后 Gateway 用**负载均衡（Spring Cloud LoadBalancer；Ribbon 已移除）**选其中一台实例。
	1. 重点：**请求数据包不会发给 Nacos！Nacos 只返回地址信息，请求继续转发给选中的微服务**


4. **Gateway 转发请求** Gateway 把 HTTP 请求，转发给选中的 `order-service` 微服务实例


5. **进入目标微服务** 请求到达 order 服务内部，走普通 SpringBoot 链路： Filter 过滤器 → Interceptor 拦截器 → AOP 切面 → **Controller → Service → Mapper → MySQL**


# 5. 验证

1. 只暴露 Gateway 端口；直连下游端口在生产应关闭或仅内网。  
2. `GET http://gateway:port/api/users/1` 能打到 `user-service`。  
3. 停掉某实例，请求落到剩余实例（多实例时）。  
4. 错误服务名 → 明确 503/404，而不是挂死。

# 6. 小结

- Gateway 管入口与路由；业务仍在各 Boot 服务。  
- 服务间互调 → [[04-OpenFeign]]。

下一篇：[[04-OpenFeign]]  
返回：[[00-总览]]
