> 上一篇：[[03-分层调用与接MySQL#接MySQL|接MySQL]]  
> 原理（类型、TTL、穿透等）→ 中间件 `02-Redis`。本篇只写接到 Boot。

# 1. 定位

接入 Redis：缓存、旁路会话、简单锁等。  
Boot 引入 Starter 后会**自动**配好连接工厂和 `StringRedisTemplate`；
但业务里存对象时，通常还要自己配 **`RedisTemplate` + JSON 序列化**（默认 JDK 序列化键值难看、难联调）。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-boot-starter-data-redis`；对象序列化常用 `jackson-databind`（Boot Web 一般已有） |
| 配置 | `spring.data.redis.*`；可选 Lettuce 池 |
| 配置类 | `RedisConfig`：定制 `RedisTemplate` /（可选）`CacheManager` |
| 业务代码 | 注入 Template 做读写；或 `@EnableCaching` + `@Cacheable` |

# 3. 依赖

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-data-redis</artifactId>
</dependency>
<!-- 若工程没有 Web/Jackson，再显式加 jackson-databind 和 jackson-datatype-jsr310 -->
```

starter 只是 Spring 封装的操作 API（`RedisTemplate` 等），底层还要一个**客户端驱动**负责建连接、发命令、解析返回。默认驱动是 **Lettuce**（Boot 2.0 起就是默认，基于 Netty、线程安全可共享连接）；Jedis 需要显式排除 Lettuce 再引入，除非团队有既定选择，不必换。


# 4. yaml

```yaml
spring:
  data:
    redis:
      host: ${REDIS_HOST:127.0.0.1}
      port: ${REDIS_PORT:6379}
      password: ${REDIS_PASSWORD:}
      database: 0
      timeout: 3s
      lettuce:
        pool:
          max-active: 8
          max-idle: 8
          min-idle: 0
```

密码、主机走环境变量（见 [[01-起步与配置|01-起步与配置]]）。无密码可留空，但生产务必设密。

# 5. 配置类（关键：序列化）

`StringRedisTemplate`：键值都是 String，Boot **开箱即用**，适合自己 `ObjectMapper` 转 JSON。  
`RedisTemplate<String, Object>`：要存 Java 对象时，**建议显式配置**，避免默认 JDK 序列化：

```java
package com.example.demo.config;

import com.fasterxml.jackson.annotation.JsonTypeInfo;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.jsontype.BasicPolymorphicTypeValidator;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.data.redis.connection.RedisConnectionFactory;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.serializer.GenericJackson2JsonRedisSerializer;
import org.springframework.data.redis.serializer.StringRedisSerializer;

@Configuration
public class RedisConfig {

    @Bean
    public RedisTemplate<String, Object> redisTemplate(RedisConnectionFactory factory) {
        RedisTemplate<String, Object> template = new RedisTemplate<>();
        template.setConnectionFactory(factory);

        StringRedisSerializer keySer = new StringRedisSerializer();
        // 值用 JSON；也可用 Jackson2JsonRedisSerializer<>(YourClass.class) 绑死类型
        ObjectMapper mapper = new ObjectMapper();
        mapper.registerModule(new JavaTimeModule());
        // 写入类型信息，读回来才是原来的类而不是 Map；只放行自己的包和 JDK 类型
        mapper.activateDefaultTyping(
                BasicPolymorphicTypeValidator.builder()
                        .allowIfSubType("com.example.demo")
                        .allowIfSubType("java.")
                        .build(),
                ObjectMapper.DefaultTyping.NON_FINAL,
                JsonTypeInfo.As.PROPERTY);
        // 注意：NON_FINAL 不给 final 类（含 record）写类型信息，这类值请改用指定类型的 Serializer
        // 若值类型多样，Generic 序列化可能写 @class；单类型项目可改用具体 Class 的 Serializer
        GenericJackson2JsonRedisSerializer valSer = new GenericJackson2JsonRedisSerializer(mapper);

        template.setKeySerializer(keySer);
        template.setHashKeySerializer(keySer);
        template.setValueSerializer(valSer);
        template.setHashValueSerializer(valSer);
        template.afterPropertiesSet();
        return template;
    }
}
```

说明：

| 点 | 为什么 |
|----|--------|
| key 用 String 序列化 | Redis 里 key 可读（`user:1`），便于 `redis-cli` 排查 |
| value 用 JSON | 避免 `\xac\xed\x00\x05…` 这类 JDK 二进制 |
| `RedisConnectionFactory` | Boot 已按 yaml 自动创建，注入即可，不必手写 Lettuce 客户端 |

只做字符串缓存时，可以**不写**上述 Bean，直接注入 `StringRedisTemplate`。

# 6. Service 用法

## 6.1 StringRedisTemplate（字符串 / 自管 JSON）

```java
@Service
public class UserCacheService {

    private final StringRedisTemplate stringRedis;
    private final UserMapper userMapper;
    private final ObjectMapper objectMapper;

    public UserCacheService(StringRedisTemplate stringRedis,
                            UserMapper userMapper,
                            ObjectMapper objectMapper) {
        this.stringRedis = stringRedis;
        this.userMapper = userMapper;
        this.objectMapper = objectMapper;
    }

    public UserEntity getById(Long id) {
        String key = "user:" + id;
        String json = stringRedis.opsForValue().get(key);
        if (json != null) {
            try {
                return objectMapper.readValue(json, UserEntity.class);
            } catch (Exception e) {
                stringRedis.delete(key); // 坏缓存丢掉，回源
            }
        }
        UserEntity entity = userMapper.selectById(id);
        if (entity != null) {
            try {
                stringRedis.opsForValue().set(
                        key,
                        objectMapper.writeValueAsString(entity),
                        Duration.ofMinutes(10));
            } catch (Exception ignored) {
                // 缓存失败不挡主流程，按项目决定是否打日志
            }
        }
        return entity;
    }

    public void evict(Long id) {
        stringRedis.delete("user:" + id);
    }
}
```

## 6.2 RedisTemplate（配置类已 JSON 序列化）

```java
@Service
public class UserRedisService {

    private final RedisTemplate<String, Object> redisTemplate;

    public UserRedisService(RedisTemplate<String, Object> redisTemplate) {
        this.redisTemplate = redisTemplate;
    }

    public void put(UserEntity user) {
        redisTemplate.opsForValue().set("user:typed:" + user.getId(), user, Duration.ofMinutes(10));
    }

    public UserEntity get(Long id) {
        Object v = redisTemplate.opsForValue().get("user:typed:" + id);
        return v == null ? null : (UserEntity) v; // Generic 序列化时注意类型；或统一 DTO
    }
}
```

两种写法的存储格式不同，所以用了不同的键前缀，不要混读同一个键。

更新 DB 后记得 **删缓存或短 TTL**（模式见中间件缓存篇），避免脏读。

# 7. 可选：`@Cacheable`

适合「方法级缓存」、不想手写 get/set 时：

```java
@Configuration
@EnableCaching
public class CacheConfig {
    // 如需统一 TTL / 序列化，再声明 RedisCacheManager Bean；
    // 否则可用 Boot 默认（务必确认序列化是否可接受）
}
```

```java
@Cacheable(cacheNames = "user", key = "#id")
public UserEntity getById(Long id) { … }

@CacheEvict(cacheNames = "user", key = "#id")
public void update(Long id, …) { … }
```

注意：缓存切面也是 **AOP 代理**，同类自调用不生效（见 [[02-AOP与事务|AOP与事务]]）。

# 8. 流程

```text
yaml → 自动 RedisConnectionFactory
     → StringRedisTemplate（自动） / RedisTemplate（RedisConfig）
     → Service opsForValue / Hash / …
     →（可选）@Cacheable → CacheManager → Redis
```

# 9. 验证

1. 起 Redis 后启动应用，无连接超时。  
2. `redis-cli KEYS 'user:*'`（或 `GET`）能看到**可读**的 key；值为 JSON 而非乱码。  
3. 走一遍：查库回源 → 再查命中缓存；更新后 `evict` 再查回源。  
4. 停 Redis：调用失败或降级日志明确，不静默 NPE。  
5. 密码仅环境变量，不进仓库。

# 10. 排障

| 现象 | 先查 |
|------|------|
| `Unable to connect to Redis` | host/port、本机 Redis 是否起、防火墙 |
| key 像二进制乱码 | 仍在用默认 JDK 序列化 → 配 String/JSON Serializer |
| 有 `RedisTemplate` Bean 冲突 | 是否重复 `@Bean`；注入时类型是否匹配 |
| `@Cacheable` 不生效 | 是否 `@EnableCaching`；是否自调用绕过代理 |
| 本地可以 CI 不行 | CI 是否注入 `REDIS_*`、是否连错库号 |

# 11. 小结

- 默认驱动 Lettuce，不必换；关键是给 `RedisTemplate` 配 String / JSON 序列化。  
- `@Cacheable` 要 `@EnableCaching`，同样受自调用影响。  
- Redis 挂掉时要有明确失败或降级。  

下一篇：[[05-接RabbitMQ|接RabbitMQ]]  
返回：[[01-起步与配置|01-起步与配置]]
