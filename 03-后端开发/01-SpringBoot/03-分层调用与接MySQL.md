# 分层调用

> 包树与层职责：[[01-经典分层与按功能分包|01-经典分层与按功能分包]]（本篇只写调用与事务落点）。

## 1. 定位

把 Controller 接到 Service，再接到持久化。MVC默认经典分层；
其他分层结构：DDD 包结构见架构章「DDD 概念与四层」。

## 2. 调用链

```text
Controller  →  UserService  →  UserMapper / UserRepository  →  DB
     DTO/VO         事务边界              SQL / ORM
```

```java
@Service
public class UserServiceImpl implements UserService {

    private final UserMapper userMapper;

    public UserServiceImpl(UserMapper userMapper) {
        this.userMapper = userMapper;
    }

    @Override
    public UserResponse getById(Long id) {
        UserEntity entity = userMapper.selectById(id);
        if (entity == null) {
            throw new BusinessException(HttpStatus.NOT_FOUND, "USER_NOT_FOUND", "用户不存在");
        }
        return toVO(entity);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(CreateUserRequest dto) {
        UserEntity entity = toEntity(dto);
        userMapper.insert(entity);
        return entity.getId();
    }
}
```

| 点 | 约定 |
|----|------|
| 注入 | 构造器注入 |
| 事务 | 写操作加在 **Service 实现** 上，不要加在 Controller，也不要加在 private 自调用方法上指望生效 |
| 转换 | DTO↔Entity↔VO 可用手工方法或 MapStruct；保持边界清晰 |

事务为何有时不回滚 → [[01-容器与Bean|01-容器与Bean]]（「AOP 与事务」篇）。

## 3. 持久化落点（写法级）

本篇不绑定唯一 ORM。接入步骤与验证清单见 [[01-起步与配置|01-起步与配置]]；此处只定边界：

| 方式 | 接口形态 | 注意 |
|------|----------|------|
| MyBatis / MyBatis-Plus | `mapper` + XML 或注解 SQL | Mapper 不写业务分支 |
| Spring Data JPA | `repository` 接口 | 复杂查询勿全堆进 Controller |

```java
@Mapper
public interface UserMapper {
    UserEntity selectById(Long id);
    int insert(UserEntity entity);
}
```

启动类或配置上按所选框架打开 `@MapperScan` / 使用 Spring Data 即可（具体依赖放对接篇）。

## 4. 横切（薄提一句）

耗时日志、审计等用 AOP 时，切面类放 `common/aop`，包住 Controller 或 Service，不要夹在「业务与 SQL」之间当一层业务。机制同上，见 Spring 章「AOP 与事务」。

## 5. 验证

1. `create` 插入成功，库中有行；抛业务异常时回滚（开事务的前提下）。  
2. Controller 单测或接口测试只 mock Service；Service 测可 mock Mapper。  
3. 确认没有 Controller 直接调 Mapper。

## 6. 小结

- 写法：Service 承担事务与业务，持久化只负责存取。  
- 目录宪法仍在架构夹；下一步把 MySQL / Redis 等接到工程 → [[01-起步与配置|01-起步与配置]]。

# 接MySQL

> 原理 → 中间件 `01-MySQL`。分层边界 → [[#分层调用|分层调用]]。

## 1. 定位

以 **MyBatis-Plus**（Boot 3）为例把 MySQL 接到工程。JPA 同理：换 Starter 与 Repository。

## 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `mysql-connector-j`、`mybatis-plus-spring-boot3-starter` |
| 配置 | `spring.datasource.*`（密码用环境变量） |
| 代码 | Entity、Mapper、`@MapperScan`、Service 调用 |
| 库表 | 本地库如 `demo` |

## 3. 步骤

### 3.1 依赖（示意）
-->Maven 配置依赖
```xml
<dependency>
  <groupId>com.baomidou</groupId>
  <artifactId>mybatis-plus-spring-boot3-starter</artifactId>
  <version>用你们 BOM/文档锁定的版本</version>
</dependency>
<dependency>
  <groupId>com.mysql</groupId>
  <artifactId>mysql-connector-j</artifactId>
  <scope>runtime</scope>
</dependency>
```

### 3.2 配置
-->yaml 配置中间件属性

```yaml
spring:
  datasource:
    driver-class-name: com.mysql.cj.jdbc.Driver
    url: jdbc:mysql://127.0.0.1:3306/demo?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=Asia/Shanghai
    username: ${DB_USER:root}
    password: ${DB_PASSWORD}
```

### 3.3 扫描与实体
启动类：
```java
@SpringBootApplication
@MapperScan("com.example.demo.mapper")
public class DemoApplication { … }
```

Entity 对应数据库表的实体：
```java
@Data
@TableName("user")
public class UserEntity {
    @TableId(type = IdType.AUTO)
    private Long id;
    private String name;
    private String email;
}
```

Mapper层:
```java
@Mapper
public interface UserMapper extends BaseMapper<UserEntity> {
}
```

Service/Serviceimpl：
```java
@Service
public class UserServiceImpl implements UserService {
    private final UserMapper userMapper;

    public UserServiceImpl(UserMapper userMapper) {
        this.userMapper = userMapper;
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public Long create(CreateUserRequest dto) {
        UserEntity e = new UserEntity();
        e.setName(dto.getName());
        e.setEmail(dto.getEmail());
        userMapper.insert(e);
        return e.getId();
    }
}
```

## 4. 流程

```text
请求 → Controller → Service（@Transactional）→ Mapper → 连接池 → MySQL
```

## 5. 验证

1. 启动无 `Communications link failure`。  
2. 插入后再查，与库中一致。  
3. Service 抛错时写入回滚（对照 [[01-容器与Bean|01-容器与Bean]] 中「AOP 与事务」）。  
4. 仓库中无明文密码。

## 6. 排障

| 现象 | 先查 |
|------|------|
| 时区 / SSL 报错 | URL 参数、`serverTimezone` |
| 找不到 Mapper | `@MapperScan` 包路径 |
| 连得上插不进 | 表名/字段与 `@TableName`、列映射 |

## 7. 小结

- 依赖 + 数据源 yaml + `@MapperScan` 三件齐了才算接通。  
- 写操作事务放 Service；回滚验证一次再往下走。  
- 密码只走环境变量。  

返回：[[03-后端开发/00-索引|索引]]
