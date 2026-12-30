> 上一篇：[[03-Gateway与调用链#Gateway|Gateway]]

# 1. 定位

**OpenFeign**：用接口 + 注解描述 HTTP 调用，运行时按服务名发现实例并发请求。替代手写 `RestTemplate`/`WebClient` 样板（后两者仍可用）。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-cloud-starter-openfeign`；负载均衡（按版本引入 `spring-cloud-starter-loadbalancer`） |
| 代码 | `@EnableFeignClients`；`@FeignClient(name = "user-service")` 接口 |
| 配置 | 超时、压缩、日志级别；密码勿写进 Feign URL |

# 3. 步骤

```java
@EnableFeignClients
@SpringBootApplication
public class OrderApplication { … }
```

```java
@FeignClient(name = "user-service")
public interface UserClient {

    @GetMapping("/api/users/{id}")
    ApiResponse<UserResponse> getById(@PathVariable("id") Long id);
}
```

在 Order 的 Service 中注入 `UserClient` 调用。路径应与对方 Controller 一致（契约可后续用 API 模块对齐）。

超时示例：

```yaml
spring:
  cloud:
    openfeign:
      client:
        config:
          default:
            connectTimeout: 2000
            readTimeout: 5000
```

降级 / 熔断与 [[05-Sentinel]] 配合，避免对方挂了拖死自己。

# 4. 流程

```mermaid
sequenceDiagram
  participant S as OrderService
  participant P as UserClient 代理
  participant LB as LoadBalancer
  participant U as user-service
  S->>P: getById(42)
  P->>P: 按注解拼 URL、编码参数
  P->>LB: 选 user-service 实例（Nacos 实例缓存）
  LB-->>P: ip:port
  P->>U: HTTP GET /api/users/42（超时按配置）
  U-->>P: JSON
  P-->>S: 解码成 ApiResponse<UserResponse>
```

入口侧（Gateway → order）的完整链路图见 [[03-Gateway与调用链#Gateway|Gateway]]。

# 5. 验证

1. 两服务均注册 Nacos；Order 调用返回与直连 User 一致。  
2. 关掉 User：应快速失败或走降级，而不是线程堆满。  
3. 故意改错 path → 404，确认打到了正确实例。

# 6. 现状与替代：@HttpExchange

Spring Cloud OpenFeign 官方已宣布**功能冻结**（feature-complete）：只修 bug、合入小的社区 PR，不再加新特性。官方建议新项目考虑 Spring Framework 自带的 **HTTP 接口客户端**（`@HttpExchange` + `RestClient`）。

| 维度 | OpenFeign | `@HttpExchange` |
|------|-----------|-----------------|
| 归属 | Spring Cloud 项目 | Spring Framework 6+ 核心 |
| 写法 | `@FeignClient` + MVC 注解 | `@HttpExchange` / `@GetExchange` 等 |
| 底层 | Feign 自有编解码 | `RestClient` / `WebClient` |
| 服务发现 | 开箱按服务名 | `RestClient.Builder` 加 `@LoadBalanced` |
| 生态 | Sentinel / 老项目适配成熟 | 观测埋点、Boot 4 `@ImportHttpServices` 批量注册 |

```java
@HttpExchange("/api/users")
public interface UserApi {
    @GetExchange("/{id}")
    ApiResponse<UserResponse> getById(@PathVariable Long id);
}
```

选型：存量 Feign 项目继续用即可；新服务、或准备升 Boot 4 的，优先 `@HttpExchange`。注册写法见 Boot 章「Boot 4 与新特性」。

# 7. 小结

- Feign 是「服务间 HTTP 的声明式客户端」，已功能冻结，新代码可选 `@HttpExchange`。  
- 保护调用方 → [[05-Sentinel]]。

下一篇：[[05-Sentinel]]  
返回：[[01-版本与BOM|01-版本与BOM]]
