> 上一篇：[[00-总览]]  
> 原理 → 中间件 `01-MySQL`。分层边界 → [[../03-分层调用]]。

# 1. 定位

以 **MyBatis-Plus**（Boot 3）为例把 MySQL 接到工程。JPA 同理：换 Starter 与 Repository。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `mysql-connector-j`、`mybatis-plus-spring-boot3-starter` |
| 配置 | `spring.datasource.*`（密码用环境变量） |
| 代码 | Entity、Mapper、`@MapperScan`、Service 调用 |
| 库表 | 本地库如 `demo` |

# 3. 步骤

## 3.1 依赖（示意）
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

## 3.2 配置
-->yaml 配置中间件属性

```yaml
spring:
  datasource:
    driver-class-name: com.mysql.cj.jdbc.Driver
    url: jdbc:mysql://127.0.0.1:3306/demo?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=Asia/Shanghai
    username: ${DB_USER:root}
    password: ${DB_PASSWORD}
```

## 3.3 扫描与实体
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
    public Long create(CreateUserDTO dto) {
        UserEntity e = new UserEntity();
        e.setName(dto.getName());
        e.setEmail(dto.getEmail());
        userMapper.insert(e);
        return e.getId();
    }
}
```

# 4. 流程

```text
请求 → Controller → Service（@Transactional）→ Mapper → 连接池 → MySQL
```

# 5. 验证

1. 启动无 `Communications link failure`。  
2. 插入后再查，与库中一致。  
3. Service 抛错时写入回滚（对照 [[../../03-Spring/00-总览]] 中「AOP 与事务」）。  
4. 仓库中无明文密码。

# 6. 排障

| 现象 | 先查 |
|------|------|
| 时区 / SSL 报错 | URL 参数、`serverTimezone` |
| 找不到 Mapper | `@MapperScan` 包路径 |
| 连得上插不进 | 表名/字段与 `@TableName`、列映射 |

# 7. 小结

- 依赖 + 数据源 yaml + `@MapperScan` 三件齐了才算接通。  
- 写操作事务放 Service；回滚验证一次再往下走。  
- 密码只走环境变量。  

下一篇：[[02-接Redis]]  
返回：[[00-总览]]
