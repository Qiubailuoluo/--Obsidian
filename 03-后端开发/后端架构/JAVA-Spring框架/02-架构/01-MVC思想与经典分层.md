> 上一篇：[[00-总览]]  
> Spring MVC **框架机制**见 [[../03-Spring/00-总览]]；
> 接口**注解写法**见 [[../01-SpringBoot/00-总览]]。  
> Filter / 拦截器 / AOP **原理**归 Spring 夹；本篇只定**类放哪个包**。

# 1. 定位

**MVC** 是关注点分离的设计思想，不绑定 Spring。  
后端 API 里最常见落地是**按技术层分包**（常被叫「MVC 分层 / 三层架构」）：

```text
接入层（Controller / Filter…）→ 业务层（Service）→ 持久层（Mapper/Repository）→ DB
```

这与 **Spring MVC 框架**不是同一件事：框架解决「HTTP 如何派到方法」；本篇解决「包怎么摆、每类干什么」。

# 2. MVC 三个词（通用）

| 角色 | 含义 | 前后端分离 API 里 |
|------|------|-------------------|
| Model | 数据与业务含义载体 | Entity / DTO / VO / 领域对象等 |
| View | 展示 | 多直接返回 JSON |
| Controller | 接收输入、协调后续 | `@RestController` |

局限：规则变复杂时易变成「胖 Service」。可迁 [[02-DDD概念与四层]] 或先试 [[03-按功能分包]]。

# 3. 完整包树（经典分层 · 尽量列全）

与 Boot 示例同一根包。**不是每个项目都要建齐**；按需出现，表里标了常见程度。

```text
com.example.demo/
├─ DemoApplication.java                 # 启动类（根包，保证组件扫描）
│
├─ controller/                          # 对外 HTTP API
│  └─ advice/                           # 可选：单独放 @RestControllerAdvice（也可放 common）
├─ service/
│  ├─ XxxService.java                   # 接口（可选）
│  └─ impl/XxxServiceImpl.java
├─ mapper/                              # MyBatis / MP
│  └─ （resources/mapper/*.xml）
├─ repository/                          # 若用 Spring Data JPA，与 mapper 二选一或并存时分包清晰
│
├─ entity/ 或 model/po/                 # 与表对应的持久化对象
├─ dto/                                 # 入参（有的项目放 common/dto）
├─ vo/ 或 response/                     # 出参
├─ converter/ 或 mapstruct/             # DTO↔Entity↔VO 转换（可选）
│
├─ config/                              # @Configuration、第三方 Client @Bean
│  ├─ RedisConfig / AmqpConfig / …
│  └─ WebMvcConfig                      # 注册拦截器、CORS、消息转换等
├─ filter/                              # Servlet Filter / OncePerRequestFilter（Token、CORS、防刷）
├─ interceptor/                         # HandlerInterceptor（登录校验、权限、耗时）
├─ aspect/ 或 common/aop/               # @Aspect 切面（日志、审计；事务多用注解不单建包）
├─ security/                            # 可选：Security 配置、UserDetails、权限相关（也有人并进 config/filter）
│
├─ common/                              # 跨业务复用、无单一业务语义
│  ├─ constants/ 或 constant/           # 常量
│  ├─ enums/                            # 枚举（状态码、类型码）
│  ├─ exception/                        # 业务异常、错误码
│  ├─ result/ 或 response/              # 统一返回包装 Result
│  ├─ util/ 或 utils/                   # 纯工具（无 Spring 依赖优先）
│  └─ props/                            # @ConfigurationProperties 属性类（也可放 config）
│
├─ task/ 或 job/                        # @Scheduled、定时任务
├─ mq/ 或 listener/ 或 consumer/        # @RabbitListener 等消息监听（也可按业务放 service 旁）
├─ handler/                             # 可选：策略/状态机处理器等
├─ event/                               # 可选：Spring ApplicationEvent 或领域事件载体
├─ client/ 或 feign/                    # 可选：调用外部 HTTP / OpenFeign 接口
└─ validation/                          # 可选：自定义校验注解与校验器
```

`resources` 侧常见（不算 Java 包，但同属工程结构）：

```text
src/main/resources/
├─ application.yml / application-*.yml
├─ mapper/**/*.xml
├─ static/ 或 templates/                # 若仍有服务端页面
└─ db/migration/                        # Flyway / Liquibase（可选）
```

# 4. 包职责速查

| 包 / 位置 | 典型内容 | 常见程度 |
|-----------|----------|----------|
| `controller` | `@RestController`、入参校验入口 | 必有 |
| `service` / `impl` | 业务编排、`@Transactional` | 必有 |
| `mapper` / `repository` | SQL / ORM 访问 | 必有其一 |
| `entity` / `po` | 表映射对象 | 必有 |
| `dto` / `vo` | 入参 / 出参 | 强烈建议 |
| `config` | 数据源外的 Bean、WebMvc、跨域 | 有中间件就有 |
| `filter` | 最外层 HTTP 横切（Token、wrapper） | 有登录/网关前常见 |
| `interceptor` | 进 Controller 前后（权限、租户） | 常见 |
| `aspect` | 方法级横切（操作日志） | 常见 |
| `common/enums` | 状态、类型枚举 | 常见 |
| `common/exception` + `result` | 统一异常与返回体 | 强烈建议 |
| `common/constants` / `util` | 常量、工具 | 常见 |
| `task` / `job` | 定时任务 | 按需 |
| `mq` / `listener` | 消息消费者 | 按需 |
| `security` | Security 专用配置与组件 | 用 Security 时 |
| `client` / `feign` | 出站调用 | Cloud / 对接外系统时 |
| `converter` | MapStruct 等 | 中大型常见 |
| `event` / `handler` | 事件与策略 | 按需 |
| `validation` | 自定义校验 | 按需 |

# 5. 横切放哪（和机制夹的边界）

| 组件 | 包建议 | 原理看哪 |
|------|--------|----------|
| Filter | `filter/` | 03-Spring MVC 机制（DispatcherServlet 之前） |
| HandlerInterceptor | `interceptor/` + `config/WebMvcConfig` 注册 | 同上 |
| `@Aspect` | `aspect/` 或 `common/aop/` | Spring 章「AOP 与事务」 |
| `@Scheduled` | `task/` | Boot 用法即可 |
| `@RabbitListener` | `mq/` 或 `listener/` | [[../01-SpringBoot/04-对接中间件/00-总览]]（接 RabbitMQ） |

同一请求上可能：**Filter → 拦截器 → Controller →（Service 上 AOP）**。本篇不讲顺序细节，只要求别把 Filter 塞进 `service`。

# 6. 层职责（核心三层）

| 层 | 可以做 | 不要做 |
|----|--------|--------|
| controller | 收参、调 Service、返回 VO | 拼 SQL、开复杂事务细节 |
| service | 业务规则、事务边界、调 mapper/mq | 解析 HttpServletRequest（除非极特殊） |
| mapper/repository | 持久化 | 堆业务分支 |

# 7. 和 Boot / Spring 的分工

```text
架构/本篇     规定：类放哪个包
     ↓
SpringBoot    在该包里写注解与业务
     ↓
Spring        解释 Filter/MVC/AOP 为何这样跑
```

# 8. 小结

- 思想：MVC；落地：按技术层分包 + 上表按需裁剪。  
- Boot 示例默认本树；功能变多时再看按功能分包 / DDD（见上文第 2 节）。

下一篇：[[02-DDD概念与四层]]  
返回：[[00-总览]]
