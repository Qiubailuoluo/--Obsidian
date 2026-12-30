# 是什么与怎么用

## 1. Knife4j 是什么

基于 OpenAPI / Swagger 的 **API 文档 UI**：
浏览器里看有哪些接口、参数、示例，并能点「调试」发请求。

| 名字 | 角色 |
|------|------|
| OpenAPI | 描述接口形状的规范 |
| springdoc-openapi | Boot 3 上根据代码生成文档的常见实现 |
| Knife4j | 增强版文档界面（常包一层 springdoc） |

它不是网关，也不是鉴权。生产通常关闭或仅内网。

## 2. 能干什么

- 少写手写 Markdown 接口说明  
- 联调时快速试请求  
- 新人打开 `/doc.html` 比翻 Controller 快  

## 3. 怎么用（接好之后）

1. 启动应用  
2. 打开 `http://主机:端口/doc.html`（路径因版本可能略有差异）  
3. 选接口 → 填参 → 调试  
4. 若接口要登录：先调登录拿 Token，再在 Authorize 填 `Bearer <token>`  

```mermaid
flowchart LR
  A[打开文档页] --> B[找接口]
  B --> C{要登录?}
  C -->|是| D[先登录拿Token]
  D --> E[Authorize]
  E --> F[调试]
  C -->|否| F
```

接入步骤见同文件夹「接入 Boot」。

## 4. 小结

- Knife4j 是 OpenAPI 文档的增强 UI，不是网关也不是鉴权。  
- 联调时 `/doc.html` 找接口、填参、调试；要登录先 Authorize。  
- 生产关闭或只放内网。  

# 接入Boot

## 接入 Boot

## 1. 依赖

Boot 3 选 **knife4j 的 boot3 / Jakarta 线**（勿混 Boot 2 包），坐标以官方发布为准：

```xml
<dependency>
  <groupId>com.github.xiaoymin</groupId>
  <artifactId>knife4j-openapi3-jakarta-spring-boot-starter</artifactId>
  <version>锁定版本</version>
</dependency>
```

## 2. 配置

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

## 3. 让文档更可读

```java
@Tag(name = "用户")
@RestController
@RequestMapping("/api/users")
public class UserController {

    @Operation(summary = "按 id 查询")
    @GetMapping("/{id}")
    public ApiResponse<UserResponse> get(@PathVariable Long id) { … }
}
```

DTO 上可用 `@Schema(description = "…", example = "…")`。

## 4. 和登录同时开时

文档路径（`/doc.html`、`/v3/api-docs` 等）要进鉴权**白名单**，否则文档页 401——不是 Knife4j 坏了。白名单写法见「登录与 JWT」主题。

## 5. 常见问题

| 现象 | 处理 |
|------|------|
| 404 | 是否 Boot3 依赖；`context-path`；路径是否 `/doc.html` |
| 文档空 | Controller 是否被扫描；是否全被拦 |
| 调试 401 | 白名单或未 Authorize |
| 参数说明空 | 补 `@Operation` / `@Schema` |

## 6. 小结

- Boot 3 选 Jakarta 线 starter，版本锁定。  
- 文档路径进鉴权白名单，否则 401。  
- 用 `@Operation` / `@Schema` 补说明。  

返回：[[03-后端开发/00-索引|索引]]
