> 上一篇：[[01-容器与Bean#容器与Bean|容器与Bean]]  
> `@Transactional` **写在哪**见 [[03-分层调用与接MySQL|分层调用与接MySQL]]（「分层调用」篇）；本篇讲代理机制与不生效排障。

# 1. 定位

**AOP**：在不改原方法源码的前提下，把日志、鉴权、事务等**横切**逻辑织入。  
Spring 里声明式事务 = 基于代理的 AOP：调用走代理时开启/提交/回滚事务。

```mermaid
flowchart LR
  Caller[调用方] --> Proxy[代理]
  Proxy --> Advice[通知: 事务/日志]
  Advice --> Target[目标 Service 方法]
```

# 2. 术语（够用）

| 词 | 含义 |
|----|------|
| 连接点 | 可插入的点（如方法执行） |
| 切点 | 锁定哪些连接点 |
| 通知 | 插入的代码：`@Before` / `@After` / `@Around` 等 |
| 切面 | 切点 + 通知的模块 |

自定义耗时切面放 `common/aop`（包结构见 [[01-经典分层与按功能分包|01-经典分层与按功能分包]]），包住 Controller 或 Service 即可。

# 3. 事务要点

| 项 | 实践 |
|----|------|
| 落点 | 写操作加在 **Service 实现 public 方法** |
| `rollbackFor` | 检查异常默认不回滚；业务异常若继承 Exception 需显式 `rollbackFor` |
| 传播 / 隔离 | 先会用 `REQUIRED`；特殊场景再查表，勿起步死记 |

# 4. 为何「注了解却不生效」（高频）

本质：**没走代理，就没有切面/事务。**

容器注入给 Controller 的是代理对象；代理先跑通知（开事务），再调目标对象。目标对象内部 `this.inner()` 里的 `this` 是**原始对象**，不再经过代理：

```mermaid
sequenceDiagram
  participant C as Controller
  participant P as OrderService 代理
  participant TX as 事务通知
  participant T as OrderService 原始对象
  C->>P: create()
  P->>TX: 开启事务
  TX->>T: create()
  Note over T: this.inner() 直接调原始对象<br/>inner 上的 @Transactional(REQUIRES_NEW) 不生效
  T->>T: inner()
  T-->>TX: 返回 / 抛异常
  TX->>TX: 提交 / 回滚
  TX-->>C: 结果
```

对照：把 `inner()` 挪到另一个 Bean `OrderInnerService`，由 `create()` 注入后调用，这次调用会先进 `OrderInnerService` 的代理，`REQUIRES_NEW` 才生效。

代理怎么来：Boot 默认用 **CGLIB**（`spring.aop.proxy-target-class=true`）生成子类代理，所以 `final` 类 / `final` 方法也切不到。

| 场景 | 结果 |
|------|------|
| 同类 `this.xxx()` 自调用 | 绕过代理 → 事务/自定义切面不生效 |
| 非 public 方法 | 事务注解默认只认 public（6.0 起 protected / 包级在 CGLIB 下也可，但别依赖） |
| `final` 方法 / 类 | CGLIB 子类覆盖不了 |
| 异常被 catch 吃掉 | 代理看不到回滚信号 |
| 对象自己 `new` 出来 | 根本不是 Bean |

处理：拆到另一个 Bean 再注入；或注入自身代理（了解即可）；不要在 private 方法上指望 `@Transactional`。

# 5. 验证

1. 写一个会抛错的 Service 写操作，确认 DB 回滚。  
2. 再写一个 `this.inner()` 自调用对比，理解失效。  
3. 自定义 `@Around` 打耗时，确认日志出现在目标方法前后。

# 6. 小结

- AOP / 事务是机制；业务仍按 Boot 分层写。  
- 排障先问：调用有没有经过代理？自调用、`final`、自己 `new`、异常被吞是四大元凶。  
- HTTP 如何进到 Controller → [[03-SpringMVC机制]]。

下一篇：[[03-SpringMVC机制]]  
返回：[[01-容器与Bean|01-容器与Bean]]
