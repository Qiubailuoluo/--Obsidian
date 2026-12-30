> 上一篇：[[01-MVC思想与经典分层]]  
> 工程写法仍在 [[../01-SpringBoot/00-总览]]；本篇只定**业务建模与包边界**。

# 1. 定位

**DDD（领域驱动设计）**是业务优先的建模思想，不是框架，不绑定 Spring。  
可落在 SpringBoot 工程里；简单 CRUD 继续用 [[01-MVC思想与经典分层]] 即可。

何时考虑：规则多、不变式要守、多个模型易互相踩、准备按业务边界拆服务。

# 2. 核心概念（够用集）

| 概念 | 一句话 |
|------|--------|
| 限界上下文 | 一块业务语言自洽的边界；同一个词在不同上下文含义可以不同 |
| 实体 Entity | 有唯一标识，生命周期内可变 |
| 值对象 Value Object | 无独立标识，由属性描述，通常不可变 |
| 聚合 / 聚合根 | 一组对象的一致性边界；**只通过聚合根**改内部 |
| 领域服务 | 不自然属于某个实体的领域行为 |
| 仓储 Repository | 用领域语言存取聚合（接口在领域侧，实现在基础设施） |
| 领域事件 | 业务上「已发生」的事实，用于解耦后续动作 |

微服务拆分常**参考**限界上下文，但「上了 DDD ≠ 必须拆服务」，见 [[05-范式对照与选型]]。

# 3. 四层经典落地（包结构）

```text
com.example.demo/
├─ interfaces/          ← 接口层：Controller、DTO 入出、鉴权适配
├─ application/         ← 应用层：用例编排、事务边界、调领域
├─ domain/              ← 领域层：实体、值对象、领域服务、仓储接口、事件
└─ infrastructure/      ← 基础设施：ORM、Redis、MQ、仓储实现、外部客户端
```

| 层 | 依赖方向 | 典型职责 |
|----|----------|----------|
| interfaces | → application | HTTP 进出，不写核心规则 |
| application | → domain | 一个用例一条应用服务；开事务 |
| domain | 不依赖外层 | 业务规则与不变式 |
| infrastructure | 实现 domain 接口 | 技术细节 |

与经典分层对照：Controller ≈ interfaces；「胖 Service」应拆成 application（编排）+ domain（规则）；Mapper 实现落到 infrastructure，**接口**可留在 domain（仓储）。

# 4. 和 SpringBoot 怎么配合（原则）

- 启动类、Starter、yml 仍按 Boot 习惯。  
- `@RestController` 放 interfaces；`@Transactional` 多在 application。  
- 领域实体尽量少贴框架注解；持久化映射可放 infrastructure 的 PO，再与领域对象转换（项目成熟度允许时再严格）。

# 5. 小结

- DDD 管**语言与边界**；Boot 管**工程运行**。  
- 四层包是常见落地，不是唯一教条。  
- 其它组织方式 → [[03-按功能分包]]、[[04-整洁与洋葱]]；选型见第 5 篇。

下一篇：[[03-按功能分包]]  
返回：[[00-总览]]
