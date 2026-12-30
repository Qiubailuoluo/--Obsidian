# 本章地图

基于 Spring Boot 的微服务套件，解决注册发现、配置、网关、调用、限流等**多进程协作**问题。

**先具备 [[01-起步与配置|01-起步与配置]]。** 单个服务内部仍是 Boot，这一章不重讲 `@RestController`。国内常用组合：Spring Cloud + **Spring Cloud Alibaba**（Nacos / Sentinel / Seata）。

版本锚点（2026-10）：Spring Boot **3.5** + Spring Cloud **2025.0（Northfields）** + Spring Cloud Alibaba **2025.0.x** + JDK **21**；升 Boot 4 须整组换到 Cloud 2025.1。

## 章节地图

| 顺序 | 笔记 | 解决什么 |
|------|------|----------|
| 1 | [[#版本与BOM\|版本与BOM]] | 版本线与依赖对齐（先读） |
| 2 | [[02-Nacos]] | 注册中心 + 配置中心 |
| 3 | [[03-Gateway与调用链#Gateway\|Gateway]] | 统一入口、路由、入口鉴权 |
| 4 | [[04-OpenFeign]] | 服务间声明式 HTTP 调用 |
| 5 | [[05-Sentinel]] | 限流、熔断、降级 |
| 6 | [[03-Gateway与调用链#业务调用链\|业务调用链]] | 串一条可验证链路（主线收束） |
| 7 | [[06-Seata-选修\|07-Seata-选修]] | 分布式事务（选修） |

## 主线

```mermaid
flowchart LR
  C[客户端] --> GW[Gateway]
  GW --> A[服务 A]
  A -->|Feign| B[服务 B]
  GW -.查实例.-> N[(Nacos)]
  A -.查实例/拉配置.-> N
  S[Sentinel] -.保护.-> A
```

组件职责与调用细节各篇展开；链路追踪与指标见 Boot 章「可观测性」。

## 边界

- **不混** Release Train：Boot、Cloud、Cloud Alibaba 同一条版本线。  
- 密钥不进仓库（与 Boot 对接篇相同）。  
- 中间件原理回 [[05-数据库与中间件/00-索引|05-数据库与中间件]]；这一章只写「怎么接到 Cloud 工程」。  
- 登录、异常等业务向实现在 [[03-后端开发/00-索引|03-后端开发]]。

# 版本与BOM

## 1. 定位

多模块工程用 **BOM + dependencyManagement** 锁版本。版本不对齐是 Cloud 最常见的启动失败原因。

## 2. 本专栏默认版本线

只锁一条线做示例（换线须整组一起换）：

| 组件 | 示例版本 |
|------|----------|
| JDK | **21**（LTS；虚拟线程可用） |
| Spring Boot | **3.5.x**（3.x 最后一条线；补丁号以 Initializr 当前为准） |
| Spring Cloud | **2025.0.x**（代号 Northfields） |
| Spring Cloud Alibaba | **2025.0.x**（如 2025.0.0.0；Nacos Server 建议 3.x） |

Release Train 与 Boot 的对齐关系（勿跨行混用）：

| Spring Cloud | Spring Boot | Cloud Alibaba |
|--------------|-------------|---------------|
| 2023.0.x（Leyton） | 3.2 / 3.3 | 2023.0.x |
| 2024.0.x（Moorgate） | 3.4 | 先确认有匹配发行版再切 |
| **2025.0.x（Northfields）** | **3.5** | **2025.0.x** |
| 2025.1.x（Oakwood） | 4.0 | 2025.1.x |

Boot 3.x 的开源支持期到 2026 年中结束（以 spring.io 支持表为准）。存量项目先稳在 3.5；新项目或要升 Boot 4 时，**整组**换到 2025.1 线，迁移要点见 Boot 章「Boot 4 与新特性」。

## 3. 要动哪

| 位置 | 作用 |
|------|------|
| 父 `pom.xml` | `dependencyManagement` 导入三个 BOM |
| 子模块 `pom.xml` | 只声明依赖坐标，**不写零散 version** |
| 模块划分 | 如 `gateway`、`user-service`、`order-service`、`common` |

导入顺序建议：

1. `spring-boot-dependencies`（常由 `spring-boot-starter-parent` 带来）  
2. `spring-cloud-dependencies`  
3. `spring-cloud-alibaba-dependencies`

## 4. 步骤（父 POM 示意）

```xml
<properties>
  <java.version>21</java.version>
  <spring-cloud.version>2025.0.0</spring-cloud.version>
  <spring-cloud-alibaba.version>2025.0.0.0</spring-cloud-alibaba.version>
</properties>

<dependencyManagement>
  <dependencies>
  
    <dependency>
      <groupId>org.springframework.cloud</groupId>
      <artifactId>spring-cloud-dependencies</artifactId>
      <version>${spring-cloud.version}</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
    
    <dependency>
      <groupId>com.alibaba.cloud</groupId>
      <artifactId>spring-cloud-alibaba-dependencies</artifactId>
      <version>${spring-cloud-alibaba.version}</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
    
  </dependencies>
</dependencyManagement>
```

子模块按需引入：`spring-cloud-starter-gateway-server-webflux`、`spring-cloud-starter-alibaba-nacos-discovery` 等，均不写 version。

## 5. 验证

1. `mvn -q dependency:tree` 无同组件多版本打架。  
2. 各模块能独立编译；Gateway 与业务服务 JDK / Boot 大版本一致。  
3. 文档与仓库 README 只写这一条线，避免口头「再加点最新的」。

## 6. 常见坑

| 现象 | 原因 |
|------|------|
| 启动报 `Spring Boot [x] is not compatible with this Spring Cloud release train` | Boot 与 Cloud 不在同一行；按上表对齐 |
| Gateway 依赖或属性提示 deprecated | 2025.0 起 Gateway 改名为 `…-gateway-server-webflux`，属性前缀为 `spring.cloud.gateway.server.webflux.*` |
| Nacos 读不到 public 命名空间配置 | 2025.0 线建议 Nacos Server 升到 3.x |

## 7. 小结

- 先 BOM，再写业务模块；默认线 Boot 3.5 + Cloud 2025.0 + JDK 21。  
- 下一篇把服务注册进 Nacos → [[02-Nacos]]。

返回：[[03-后端开发/00-索引|索引]]
