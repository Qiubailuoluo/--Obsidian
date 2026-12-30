# 思路

下单、改密、删数据等需要留痕：谁、何时、做了什么。

到处手写 `log.info(...)` 会格式不一、难统一入库。更好的做法：

**自定义注解声明「要记」+ 切面统一执行。**

```mermaid
flowchart LR
  ann["@OpLog"] --> method[业务方法]
  call[调用方] --> proxy[代理]
  proxy --> aspect[切面]
  aspect --> method
  aspect --> store[日志或表]
```

| 概念 | 在本需求里 |
|------|------------|
| 注解 | 声明模块、动作 |
| 切面 | 取用户、参数、耗时，写日志 |
| 当前用户 | 登录鉴权写入的上下文（若已接 JWT） |

同类自调用可能不进切面（AOP 代理），调用应从其它 Bean 进来。

## 小结

- 注解声明「要记什么」，切面统一执行记录。  
- 当前用户从登录上下文取。  
- 自调用不进切面，调用要从别的 Bean 进来。  

# 实现

## 1. 注解

```java
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
public @interface OpLog {
    String module();
    String action();
}
```

## 2. 切面

```java
@Aspect
@Component
public class OpLogAspect {
    private static final Logger log = LoggerFactory.getLogger(OpLogAspect.class);

    @Around("@annotation(opLog)")
    public Object around(ProceedingJoinPoint pjp, OpLog opLog) throws Throwable {
        long start = System.currentTimeMillis();
        Long userId = UserContext.get(); // 未接登录可为 null
        try {
            Object ret = pjp.proceed();
            log.info("oplog ok module={} action={} userId={} costMs={}",
                    opLog.module(), opLog.action(), userId,
                    System.currentTimeMillis() - start);
            return ret;
        } catch (Throwable ex) {
            log.warn("oplog fail module={} action={} userId={} ex={}",
                    opLog.module(), opLog.action(), userId, ex.toString());
            throw ex;
        }
    }
}
```

切面放 `aspect/` 或 `common/aop/`。密码、Token 不要原样打进参数日志。

## 3. 用在业务上

```java
@OpLog(module = "order", action = "create")
@Transactional(rollbackFor = Exception.class)
public Long create(CreateOrderRequest dto) { … }
```

## 4. 自检

- 标注方法有 oplog；未标注没有  
- 业务异常仍抛出，不被切面吞掉  

## 5. 小结

- `@OpLog` + `@Around` 切面记录模块、动作、用户、耗时。  
- 成功失败都要记，失败后异常继续抛出。  
- 密码、Token 等敏感参数不进日志。  

返回：[[03-后端开发/00-索引|索引]]
