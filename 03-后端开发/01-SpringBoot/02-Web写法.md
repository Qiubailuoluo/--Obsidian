> 上一篇：[[01-起步与配置#起步|起步]]  
> 包放哪：[[01-经典分层与按功能分包|01-经典分层与按功能分包]]。调度机制：[[01-容器与Bean|01-容器与Bean]]。

# 1. 定位

在 Boot 工程里把 HTTP 接口写完整：映射、入参、出参、校验、统一返回与全局异常。  
能力来自 Spring MVC；`starter-web` 已自动装配。

# 2. 映射与 Controller

```java
@RestController
@RequestMapping("/api/users")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @GetMapping("/{id}")
    public Result<UserVO> get(@PathVariable Long id) {
        return Result.ok(userService.getById(id));
    }

    @PostMapping
    public Result<Long> create(@Valid @RequestBody CreateUserDTO dto) {
        return Result.ok(userService.create(dto));
    }
}
```

| 注解 | 用途 |
|------|------|
| `@RestController` | `@Controller` + `@ResponseBody` |
| `@RequestMapping` | 类级前缀 |
| `@GetMapping` / `@PostMapping` 等 | 方法级 HTTP 方法 + 路径 |
| `@PathVariable` | 路径变量 |
| `@RequestParam` | 查询参数 |
| `@RequestBody` | JSON 体 → 对象 |
| `@Valid` / `@Validated` | 触发校验 |

构造器注入优先（与 Spring 章「容器与 Bean」一致）；本篇示例已用构造器。

# 3. DTO / VO / Entity

| 类型     | 方向  | 说明                      |
| ------ | --- | ----------------------- |
| DTO    | 入参  | 创建/更新等请求体，带校验注解         |
| VO     | 出参  | 给前端的视图模型，可裁剪字段          |
| Entity | 内   | 与数据库表结构对应，一般不直接当 API 契约 |

不要把 Entity 直接暴露为 `@RequestBody` / 返回值（除非极简原型且你接受耦合）。

```java
public class CreateUserDTO {
    @NotBlank
    private String name;
    @Email
    private String email;
    // getter/setter 或 record
}
```

校验依赖：`spring-boot-starter-validation`（Boot 3 需显式引入时按 Initializr 勾选）。

# 4. 统一返回

团队内定一种包装即可：`code` + `message` + `data`。

```java
// 字段与静态工厂；成功 code=0，失败带业务码
public record Result<T>(int code, String message, T data) {
    public static <T> Result<T> ok(T data) { return new Result<>(0, "ok", data); }
    public static Result<Void> fail(int code, String message) { return new Result<>(code, message, null); }
}
```

本专栏示例采用「业务码在 body，成功 HTTP 200」；4xx/5xx 是否并用需在项目内统一。

# 5. 全局异常（最小版）

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    // 不单独处理时，校验异常会落进下面的 Exception 兜底，变成 500
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> onValid(MethodArgumentNotValidException ex) {
        return Result.fail(400, ex.getBindingResult().getFieldErrors().get(0).getDefaultMessage());
    }

    @ExceptionHandler(BizException.class)
    public Result<Void> onBiz(BizException ex) {
        return Result.fail(ex.getCode(), ex.getMessage());
    }

    // 兜底：日志打完整栈，对外勿回显内部细节
    @ExceptionHandler(Exception.class)
    public Result<Void> onOther(Exception ex) {
        return Result.fail(500, "internal error");
    }
}
```

`BizException` 自建：带 `code` + `message`，在 Service 里抛出。错误码枚举、日志、`ProblemDetail` 等完整落法 → [[03-后端开发/00-索引|03-后端开发]]（「全局异常处理」主题）。异常如何被 MVC 接住 → Spring 章「SpringMVC 机制」。

# 6. 验证

1. `POST /api/users`，body 缺 `name` → 走进校验异常处理，返回 `code=400`。  
2. `GET /api/users/{id}` 存在/不存在 → Service 抛 `BizException` 或返回空的策略与前端约定一致。  
3. 成功路径返回 `Result` 且 `data` 为 VO。

# 7. 小结

- 本篇只解决**怎么写接口**：映射、三种模型、校验、统一返回、全局异常（最小版）。  
- 登录 / 异常成品 / AOP 日志竖切 → 业务实现（入口见第 5 节）。  
- Service / 持久化调用 → [[03-分层调用与接MySQL#分层调用|分层调用]]。  
- 目录仍以架构夹为准，不在此重复包树。

下一篇：[[03-分层调用与接MySQL#分层调用|分层调用]]  
返回：[[01-起步与配置|01-起步与配置]]
