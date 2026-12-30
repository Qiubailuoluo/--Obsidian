# Gateway

## 1. 定位

**Spring Cloud Gateway**：对外唯一 HTTP 入口。路由到 Nacos 上的服务；可挂鉴权、限流、日志等过滤器。  
基于 WebFlux，**不要**在同一应用里按传统 MVC 思路硬塞阻塞式过滤器而不查文档。

## 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-cloud-starter-gateway-server-webflux`（2025.0 起的新名，旧名 `spring-cloud-starter-gateway` 已弃用）；发现：`…-nacos-discovery` |
| 注意 | Gateway 与 `spring-boot-starter-web`（MVC）不要混在同一模块抢服务器 |
| 配置 | `spring.cloud.gateway.server.webflux.routes` 或发现路由 |
| 进程 | 独立 `gateway` 模块 |

## 3. 步骤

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
            - id: order-service
              uri: lb://order-service
              predicates:
                - Path=/api/order/**
```

2025.0 起属性前缀为 `spring.cloud.gateway.server.webflux.*`；旧前缀 `spring.cloud.gateway.*` 已弃用，过渡期可引 `spring-boot-properties-migrator` 兼容并在启动日志里列出待改项。`lb://` 表示经负载均衡解析服务名。鉴权 Filter、统一 401 策略与 [[01-登录与JWT|01-登录与JWT]] 分工：Gateway 做入口校验，服务内仍可做资源级校验。

## 4. 流程

```
前端请求
    ↓
Gateway（网关，统一入口、鉴权、限流、路由）
    ↓（Gateway 订阅 Nacos 并在本地缓存实例列表，请求时从缓存里选实例）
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
  U-->>F: ApiResponse<UserResponse>
  F-->>O: 反序列化结果
  O-->>GW: 响应
  GW-->>C: 响应
```

### 完整拆解每一步

1. **前端 / 客户端发起 HTTP 请求** 例如：`http://gateway的ip:9999/api/order/list` 请求**直接打到 Gateway**（Gateway 是整个微服务集群的入口，统一网关）


2. **Gateway 收到请求** Gateway 里面配置了路由规则：`/api/order/**` 转发到 `order-service` 这个服务名（Gateway 不知道 order-service 实例在哪，实例列表来自 Nacos）**


3. **Gateway 从本地缓存选实例** Gateway 事先订阅 Nacos，`order-service` 的可用实例（IP + 端口）缓存在本地，变化时更新；请求到达时用**负载均衡（Spring Cloud LoadBalancer；Ribbon 已移除）**选其中一台。
	1. 重点：**请求数据包不会发给 Nacos！Nacos 只提供地址信息，请求由 Gateway 转发给选中的微服务**


4. **Gateway 转发请求** Gateway 把 HTTP 请求，转发给选中的 `order-service` 微服务实例


5. **进入目标微服务** 请求到达 order 服务内部，走普通 SpringBoot 链路： Filter 过滤器 → Interceptor 拦截器 → AOP 切面 → **Controller → Service → Mapper → MySQL**


## 5. 验证

1. 只暴露 Gateway 端口；直连下游端口在生产应关闭或仅内网。  
2. `GET http://gateway:port/api/users/1` 能打到 `user-service`。  
3. 停掉某实例，请求落到剩余实例（多实例时）。  
4. 错误服务名 → 明确 503/404，而不是挂死。

## 6. 小结

- Gateway 管入口与路由；业务仍在各 Boot 服务。  
- 服务间互调 → [[04-OpenFeign]]。

# 业务调用链

## 1. 定位

把前面组件串成**一条可演示、可验证**的调用链。不引入新概念；只确认「都接上了」。

## 2. 目标拓扑

```text
浏览器 / Apifox
    → Gateway
        → order-service
            → Feign → user-service
Nacos：注册 gateway / order-service / user-service
Sentinel：至少在 Feign 或 order 入口挂一条限流/降级（可选但建议）
```

```mermaid
flowchart LR
  Client[客户端] --> GW[Gateway]
  GW --> Order[order-service]
  Order --> Feign[OpenFeign]
  Feign --> User[user-service]
  GW -.注册.-> Nacos
  Order -.注册.-> Nacos
  User -.注册.-> Nacos
```

## 3. 要动哪（检查清单）

| 模块 | 必备 |
|------|------|
| 父 POM | 版本线已锁（[[01-版本与BOM#版本与BOM\|版本与BOM]]） |
| Nacos | 进程可达；三服务能注册（[[02-Nacos]]） |
| Gateway | 路由到 order（[[#Gateway\|Gateway]]） |
| order | Feign 调 user（[[04-OpenFeign]]） |
| user | 普通 Boot 接口（[[01-起步与配置\|01-起步与配置]]） |
| Sentinel | 至少一处规则可观察（[[05-Sentinel]]） |

## 4. 步骤

1. 起 Nacos → 起 `user-service` → 起 `order-service` → 起 `gateway`。  
2. 控制台确认三个服务名与健康实例。  
3. 只打 Gateway：`POST/GET` 一条「下单查用户」类接口。  
4. 看 order 日志是否 Feign 成功；user 日志是否进了 Controller。  
5. （可选）触发限流，确认 Gateway 或 order 返回降级信息。

## 5. 验证表

| 步骤 | 预期 |
|------|------|
| 正常调用 | 200 + 业务 data；三服务日志贯通 |
| 停 user | order 快速失败/fallback，不无限堵塞 |
| 停 order | Gateway 对该路由 503 或等价 |
| 错 Token/未登录 | 按你在 Gateway 或服务内的安全策略返回 401（见 [[01-登录与JWT]]） |
| 配置 | 无密钥进 Git |

## 6. 小结

- 主线以本篇为 Cloud 收束。  
- 跨库强一致需求再看选修 [[06-Seata-选修|Seata-选修]]；多数链路用本地事务 + 可靠消息即可。

返回：[[03-后端开发/00-索引|索引]]
