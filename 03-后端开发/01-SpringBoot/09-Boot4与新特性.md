> 上一篇：[[08-可观测性|可观测性]]  
> 主线停在 Boot 3.5；这一篇讲升 Boot 4 要改什么，以及 3.x 就能用的几项新能力（虚拟线程、AOT、新 HTTP 客户端）。

# 1. 定位

先结论：**Spring Boot 4.0 / Spring Framework 7 于 2025-11 GA**，是一次平台级升级，不是补丁升级。存量项目先升到最新 3.5.x、清干净弃用告警，再整组切到 Boot 4 + Cloud 2025.1。

| 变化 | 影响面 | 一句话 |
|------|--------|--------|
| Jakarta EE 11 | 容器、Servlet | Servlet 6.1、Tomcat 11；Undertow 不再支持 |
| Jackson 3 | 所有 JSON | 包名与 `groupId` 改为 `tools.jackson`；`JsonMapper` 取代可变 `ObjectMapper` 用法 |
| JSpecify 空安全 | 编译期提示 | `@Nullable` / `@NullMarked` 取代 Spring 自带的 `org.springframework.lang` 注解 |
| API 版本化 | Controller | 映射注解直接支持 `version` 属性 |
| 内置韧性注解 | Service | `@Retryable`、`@ConcurrencyLimit` 进入 Framework 核心 |
| 模块化 starter | `pom.xml` | 自动配置按技术拆细，starter 改名（如 `starter-web` → `starter-webmvc`） |
| HTTP 接口客户端 | 服务间调用 | `@HttpExchange` 接口可用 `@ImportHttpServices` 批量注册 |

基线：Java **17** 起步，推荐 **21**（虚拟线程）或更新的 LTS。

```mermaid
flowchart LR
  A[当前 3.x] --> B[升到最新 3.5.x<br/>清弃用告警]
  B --> C[父 POM 换 4.0.x<br/>Cloud 换 2025.1]
  C --> D[starter 改名<br/>Jackson 3]
  D --> E[编译 + 测试]
  E --> F[按需启用新特性]
```

# 2. 要动哪

| 位置 | 改什么 |
|------|--------|
| 父 POM | `spring-boot-starter-parent` → 4.0.x；Cloud / Cloud Alibaba BOM 一起换线 |
| starter | `spring-boot-starter-web` → `spring-boot-starter-webmvc`；测试按模块引对应 `-test` starter |
| JSON 代码 | `com.fasterxml.jackson.databind.*` → `tools.jackson.databind.*`；自定义序列化器、`ObjectMapper` 定制 |
| 第三方库 | MyBatis-Plus、Knife4j / springdoc、Seata 等是否已发 Boot 4 兼容版 |
| 容器 | 用 Undertow 的改回 Tomcat 或 Jetty |

# 3. 步骤

## 3.1 先在 3.5 上清场

```bash
# 打开弃用告警编译，3.5 里标了 @Deprecated 的 API 在 4.0 多半已删
mvn -q clean compile -Dmaven.compiler.showDeprecation=true
```

可选：引 `spring-boot-properties-migrator`（runtime 范围）跑一次，启动日志会列出改名 / 删除的配置项，改完再移除。

## 3.2 换父 POM 与 starter

```xml
<parent>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-parent</artifactId>
  <version>4.0.x</version>
</parent>

<dependencies>
  <!-- 4.0 起 Web MVC 的 starter 名字 -->
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-webmvc</artifactId>
  </dependency>
  <dependency>
    <groupId>org.springframework.boot</groupId>
    <artifactId>spring-boot-starter-webmvc-test</artifactId>
    <scope>test</scope>
  </dependency>
</dependencies>
```

一时改不完时，官方提供 classic 形式的 starter 作为过渡（把模块化前的自动配置整包带上），跑通后再逐个换成细粒度 starter。

## 3.3 Jackson 3

```java
// Jackson 3：包名 tools.jackson；注解仍在 com.fasterxml.jackson.annotation
import tools.jackson.databind.json.JsonMapper;

JsonMapper mapper = JsonMapper.builder()
        .findAndAddModules()
        .build();
String json = mapper.writeValueAsString(userResponse);
```

| Jackson 2 | Jackson 3 |
|-----------|-----------|
| `com.fasterxml.jackson.core:jackson-databind` | `tools.jackson.core:jackson-databind` |
| `new ObjectMapper()` 后再改配置 | `JsonMapper.builder()…build()`，构建后不可变 |
| 受检 `JsonProcessingException` | 改为非受检异常 |
| Boot 定制：`Jackson2ObjectMapperBuilderCustomizer` | 改用 Jackson 3 对应的 `JsonMapperBuilderCustomizer` |

日期默认序列化等细节有调整，升级后对比一次接口 JSON 快照。Boot 4 对 Jackson 2 保留了弃用期的兼容模块，只当过渡用。

# 4. Framework 7 新能力（按需启用）

## 4.1 API 版本化

```yaml
spring:
  mvc:
    apiversion:
      # 从请求头读版本；也可用路径段、查询参数、媒体类型参数
      use:
        header: API-Version
```

```java
@RestController
@RequestMapping("/api/users")
public class UserController {

    @GetMapping(path = "/{id}", version = "1.0")
    public ApiResponse<UserResponse> getV1(@PathVariable Long id) { … }

    // "1.1+" 表示 1.1 及以后版本都走这个方法
    @GetMapping(path = "/{id}", version = "1.1+")
    public ApiResponse<UserDetailResponse> getV2(@PathVariable Long id) { … }
}
```

以前靠 `/v1/`、`/v2/` 前缀手工分 Controller，现在由框架解析版本并路由；不支持的版本返回 400。

## 4.2 空安全（JSpecify）

```java
// package-info.java：整个包默认非空，可空处显式标
@NullMarked
package com.example.demo.service;

import org.jspecify.annotations.NullMarked;
```

```java
public @Nullable UserResponse findByName(String name) { … }
```

Spring 自身 API 已全量标注；配合 IDE 或 NullAway，`null` 问题提前到编译期。业务代码可逐包启用，不强制。

## 4.3 内置重试与并发限制

```java
// 配置类上打开：@EnableResilientMethods
@Service
public class SmsService {

    // 失败后最多再重试 3 次，间隔 200ms 起按 2 倍退避
    @Retryable(maxRetries = 3, delay = 200, multiplier = 2)
    public void send(String phone, String text) { … }

    // 同时最多 10 个线程进入，适合保护慢下游
    @ConcurrencyLimit(10)
    public Report export(Long id) { … }
}
```

以前要额外引 `spring-retry`；现在在 Framework 核心（`org.springframework.resilience.annotation`）。同样基于代理，同类自调用不生效。跨服务熔断仍交给 Sentinel / Resilience4j，见 Cloud 章。

# 5. 3.x 就能用的能力

## 5.1 虚拟线程（JDK 21）

```yaml
spring:
  threads:
    virtual:
      enabled: true
```

Boot 3.2 起支持。打开后 Tomcat 请求线程、`@Async`、调度器等改用虚拟线程，阻塞 IO 多的接口吞吐明显上升，业务代码不用改。

| 注意 | 原因 |
|------|------|
| 连接池仍是瓶颈 | 线程多了，数据库连接数没变；压测时看 Hikari 等待 |
| 避免长时间 `synchronized` 里做 IO | JDK 21 上会把虚拟线程钉在载体线程（JDK 24 已大幅缓解） |
| `ThreadLocal` 放大对象 | 虚拟线程数量大，内存跟着涨 |

## 5.2 GraalVM 原生镜像 / AOT / CDS

| 方式 | 换来什么 | 代价 |
|------|----------|------|
| GraalVM native | 毫秒级启动、内存小 | 构建慢；反射 / 动态代理需提示；部分库不兼容 |
| AOT 处理（不编原生） | 启动前预计算部分 Bean 定义 | 运行时不能再按条件改 Bean |
| CDS（类数据共享） | 启动快一截，JVM 不变 | 要先训练一次生成归档 |

```bash
# 原生镜像（需本机装 GraalVM，或用 buildpacks 打镜像）
mvn -Pnative native:compile

# CDS：官方建议先解包 java -Djarmode=tools -jar app.jar extract，再训练生成归档、带归档启动
java -XX:ArchiveClassesAtExit=app.jsa -Dspring.context.exit=onRefresh -jar app.jar
java -XX:SharedArchiveFile=app.jsa -jar app.jar
```

学习期了解即可；Serverless、短生命周期任务再认真评估 native。

## 5.3 RestClient 与 @HttpExchange

`RestTemplate` 进入维护期，新代码用 **`RestClient`**（同步，Framework 6.1 起）或 `WebClient`（响应式）。

```java
// 声明式接口：和 Feign 写法相似，但属于 Spring Framework 本身
@HttpExchange("/api/users")
public interface UserApi {
    @GetExchange("/{id}")
    ApiResponse<UserResponse> getById(@PathVariable Long id);
}
```

```java
@Configuration
public class HttpClientConfig {
    @Bean
    UserApi userApi(RestClient.Builder builder) {
        // Builder 由 Boot 注入，已带观测埋点；按服务名调用需在 Builder Bean 上加 @LoadBalanced
        RestClient client = builder.baseUrl("http://user-service").build();
        return HttpServiceProxyFactory.builderFor(RestClientAdapter.create(client))
                .build().createClient(UserApi.class);
    }
}
```

Boot 4 可用 `@ImportHttpServices` 按包批量注册这类接口，省掉上面的工厂代码。与 OpenFeign 的取舍见 Cloud 章「OpenFeign」篇。

# 6. 验证

1. `mvn -q dependency:tree | grep -i jackson`：只剩 `tools.jackson`（及兼容注解包），没有两套 databind 混跑。  
2. 全量测试通过；关键接口 JSON 与升级前快照一致（重点看日期、空值、枚举）。  
3. `/actuator/health` 为 `UP`，启动日志无 `deprecated` 配置告警。  
4. 开虚拟线程后，线程 dump 或日志里能看到 `VirtualThread`；压测连接池无长时间等待。

# 常见坑

| 现象 | 先查 |
|------|------|
| 启动报 Cloud 版本不兼容 | Cloud 是否同步换到 2025.1；Alibaba 是否 2025.1.x |
| `ClassNotFoundException: com.fasterxml.jackson.databind…` | 自己或三方库还在用 Jackson 2 API |
| 某自动配置「消失」 | 模块化后对应 starter 没引；先用 classic starter 定位 |
| `@Retryable` 不生效 | 没加 `@EnableResilientMethods`，或引的还是 `spring-retry` 的同名注解 |

# 小结

- Boot 4 = Jakarta EE 11 + Jackson 3 + 模块化 starter，升级前先在 3.5 清弃用。  
- Framework 7 新增 API 版本化、JSpecify 空安全、内置 `@Retryable` / `@ConcurrencyLimit`。  
- 虚拟线程、AOT/CDS、`RestClient` / `@HttpExchange` 在 3.x 已可用，不必等 4.0。  
- Boot 章到此结束；机制回 [[01-容器与Bean|01-容器与Bean]]，多服务见 [[01-版本与BOM|01-版本与BOM]]。

返回：[[01-起步与配置|01-起步与配置]]
