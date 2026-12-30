# 本章地图

Spring 框架内核：IoC / AOP / Bean，以及 Spring MVC 的请求调度机制。

**建议先走完 [[01-起步与配置|01-起步与配置]] 主线再读本章。** 工程写法不在这里；
包目录见 [[01-经典分层与按功能分包|01-经典分层与按功能分包]]。

| 顺序 | 笔记 | 解决什么 |
|------|------|----------|
| 1 | [[#容器与Bean\|容器与Bean]] | IoC/DI、作用域、装配 |
| 2 | [[02-AOP与事务]] | 切面、`@Transactional`、失效场景 |
| 3 | [[03-SpringMVC机制]] | DispatcherServlet 链路（不教包规范） |

# 容器与Bean

> 建议先具备 [[01-起步与配置|01-起步与配置]]。写法示例中的 `@Service` 注入见 Boot；本篇讲**容器为什么能注入**。

## 1. 定位

**IoC**（思想）：对象创建与依赖关系的控制权交给容器（Bean）。  
**DI**（实现手段）：容器把依赖塞进对象（构造器注入优先）。  
**Bean**：由容器管理的对象。

```mermaid
flowchart TB
  subgraph ioc [IoC容器]
    DI[DI]
    Bean[Bean]
  end
  Boot[Boot自动配置] --> ioc
  ioc --> CTL[controller]
  ioc --> SVC[service]
  ioc --> MAP[mapper]
```

## 2. 注册进容器

| 方式 | 典型注解 / API |
|------|----------------|
| 组件扫描 | `@Component` / `@Service` / `@Repository` / `@Controller` |
| 配置类 | `@Configuration` + `@Bean` |
| Boot 自动配置 | 类路径 + 条件注解批量注册（排障时想到「谁注册的」） |

`@SpringBootApplication` 默认扫描**启动类所在包及子包**。Bean 找不到时先查：是否在扫描范围、是否漏注解、是否被 `@Conditional*` 排除。

## 3. 注入

```java
@Service
public class UserServiceImpl implements UserService {
    private final UserMapper userMapper;

    public UserServiceImpl(UserMapper userMapper) {
        this.userMapper = userMapper;
    }
}
```

| 方式 | 说明 |
|------|------|
| 构造器注入 | 推荐；依赖必填、易测、可 `final` |
| Setter / 字段 `@Autowired` | 可选依赖或遗留代码；字段注入不利于测试 |

多实现冲突：`@Primary` 或 `@Qualifier("beanName")`。

## 4. 作用域与生命周期（常用）

| 作用域 | 含义 |
|--------|------|
| singleton | 默认；容器内一份 |
| prototype | 每次获取新建 |
| request / session | Web 环境下按请求/会话 |

单例 Bean 从「被登记」到「被销毁」的完整顺序：

```mermaid
flowchart TB
  BD[BeanDefinition 登记<br/>扫描 / @Bean / 自动配置] --> BFPP[BeanFactoryPostProcessor<br/>可改定义，如解析占位符]
  BFPP --> NEW[实例化<br/>调构造器，构造器注入在此完成]
  NEW --> POP[属性填充<br/>字段 / Setter 注入]
  POP --> AW[Aware 回调<br/>BeanNameAware / ApplicationContextAware]
  AW --> BPP1[BPP 前置<br/>postProcessBeforeInitialization]
  BPP1 --> INIT[初始化<br/>@PostConstruct → afterPropertiesSet → initMethod]
  INIT --> BPP2[BPP 后置<br/>postProcessAfterInitialization<br/>AOP 代理在这里生成]
  BPP2 --> USE[放入单例池，供注入与使用]
  USE --> DES[容器关闭：@PreDestroy → destroy → destroyMethod]
```

| 扩展点 | 什么时候用 |
|--------|------------|
| `@PostConstruct` | Bean 自己的初始化（预热缓存、校验配置） |
| `BeanPostProcessor` | 批量加工所有 Bean；Spring 的 AOP、`@Async` 都靠它 |
| `BeanFactoryPostProcessor` | 改 Bean 定义本身，业务代码很少写 |
| `@PreDestroy` | 关连接、刷缓冲 |

两点直觉：

- 注入到别处的往往是 **BPP 后置返回的代理**，不是原始对象；这就是 AOP 篇「自调用失效」的根源。  
- `@PostConstruct` 里依赖已注入，但代理还没包上，此时调自己带 `@Transactional` 的方法不会开事务。

第三方客户端（如 MinIO Client）宜在 `config` 里 `@Bean` 提供，避免业务里 `new` 且脱离容器。

## 5. 排障

| 现象 | 先查 |
|------|------|
| `NoSuchBeanDefinitionException` | 扫描包、注解、Starter 是否引入 |
| `NoUniqueBeanDefinitionException` | 多实现，加 `@Primary` / `@Qualifier` |
| `@PostConstruct` 不跑 | 对象是否由容器创建（不是自己 `new` 的） |
| 循环依赖 | 构造器互依难解；拆边界或改设计 |

## 6. 小结

- Boot 工程能跑，底层仍是这套容器。  
- 生命周期：定义 → 实例化 → 填充 → Aware → BPP 前 → 初始化 → BPP 后（代理）→ 使用 → 销毁。  
- 注入与扫描问题优先查本篇；代理与事务 → [[02-AOP与事务]]。

返回：[[03-后端开发/00-索引|索引]]
