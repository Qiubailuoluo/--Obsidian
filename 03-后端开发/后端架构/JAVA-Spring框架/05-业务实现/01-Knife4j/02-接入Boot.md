# 接入 Boot

# 1. 依赖

Boot 3 选 **knife4j 的 boot3 / Jakarta 线**（勿混 Boot 2 包），坐标以官方发布为准：

```xml
<dependency>
  <groupId>com.github.xiaoymin</groupId>
  <artifactId>knife4j-openapi3-jakarta-spring-boot-starter</artifactId>
  <version>锁定版本</version>
</dependency>
```

# 2. 配置

```yaml
springdoc:
  swagger-ui:
    path: /swagger-ui.html
  api-docs:
    path: /v3/api-docs

knife4j:
  enable: true
  setting:
    language: zh_cn
```

开发期常见入口：`/doc.html`。生产建议 `knife4j.enable=false` 或网关禁外网。

# 3. 让文档更可读

```java
@Tag(name = "用户")
@RestController
@RequestMapping("/api/users")
public class UserController {

    @Operation(summary = "按 id 查询")
    @GetMapping("/{id}")
    public Result<UserVO> get(@PathVariable Long id) { … }
}
```

DTO 上可用 `@Schema(description = "…", example = "…")`。

# 4. 和登录同时开时

文档路径（`/doc.html`、`/v3/api-docs` 等）要进鉴权**白名单**，否则文档页 401——不是 Knife4j 坏了。白名单写法见「登录与 JWT」主题。

# 5. 常见问题

| 现象 | 处理 |
|------|------|
| 404 | 是否 Boot3 依赖；`context-path`；路径是否 `/doc.html` |
| 文档空 | Controller 是否被扫描；是否全被拦 |
| 调试 401 | 白名单或未 Authorize |
| 参数说明空 | 补 `@Operation` / `@Schema` |

# 6. 小结

- Boot 3 选 Jakarta 线 starter，版本锁定。  
- 文档路径进鉴权白名单，否则 401。  
- 用 `@Operation` / `@Schema` 补说明。  

返回：[[00-总览]]
