> 上一篇：[[01-起步与配置#起步|起步]]  
> 包放哪：[[01-经典分层与按功能分包|01-经典分层与按功能分包]]。调度机制：[[03-SpringMVC机制|SpringMVC机制]]。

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
    public ApiResponse<UserResponse> get(@PathVariable Long id) {
        return ApiResponse.success(userService.getById(id));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<Long>> create(@Valid @RequestBody CreateUserRequest dto) {
        return ResponseEntity.status(HttpStatus.CREATED).body(ApiResponse.success(userService.create(dto)));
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

# 3. Request / Response / Entity

| 类型 | 方向 | 说明 |
|------|------|------|
| Request | 入参 | 创建/更新等请求体，带校验注解 |
| Response | 出参 | 给前端的视图模型，可裁剪字段 |
| Entity | 内 | 与数据库表结构对应，一般不直接当 API 契约 |

其他项目里常把入参叫 DTO、出参叫 VO，意思相同。不要把 Entity 直接暴露为 `@RequestBody` / 返回值（除非极简原型且你接受耦合）。

```java
public class CreateUserRequest {
    @NotBlank
    private String name;
    @Email
    private String email;
    // getter/setter 或 record
}
```

校验依赖：`spring-boot-starter-validation`（Boot 3 需显式引入时按 Initializr 勾选）。

# 4. 统一返回

包装为 `code` + `message` + `data`，`code` 用字符串，同时配合 HTTP 状态码。

```java
public record ApiResponse<T>(String code, String message, T data) {
    public static <T> ApiResponse<T> success(T data) { return new ApiResponse<>("SUCCESS", "ok", data); }
    public static ApiResponse<Void> fail(String code, String message) { return new ApiResponse<>(code, message, null); }
}
```

HTTP 状态表示结果类别（200 / 201 / 400 / 401 / 403 / 404 / 409 / 500），业务码表示具体失败原因。有的项目一律返回 200、只看数字 `code`，看到能认出来即可。

# 5. 全局异常（最小版）

```java
@RestControllerAdvice
public class GlobalExceptionHandler {

    // 不单独处理时，校验异常会落进下面的 Exception 兜底，变成 500
    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ApiResponse<Void>> onValid(MethodArgumentNotValidException ex) {
        String msg = ex.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(err -> err.getDefaultMessage())
                .orElse("参数错误");
        return ResponseEntity.badRequest().body(ApiResponse.fail("INVALID_ARGUMENT", msg));
    }

    // 请求体解析失败、参数类型不对也是客户端错误
    @ExceptionHandler({HttpMessageNotReadableException.class, MethodArgumentTypeMismatchException.class})
    public ResponseEntity<ApiResponse<Void>> onBadRequest(Exception ex) {
        return ResponseEntity.badRequest().body(ApiResponse.fail("INVALID_ARGUMENT", "请求格式或参数类型错误"));
    }

    @ExceptionHandler(BusinessException.class)
    public ResponseEntity<ApiResponse<Void>> onBusiness(BusinessException ex) {
        return ResponseEntity.status(ex.getStatus()).body(ApiResponse.fail(ex.getCode(), ex.getMessage()));
    }

    // 兜底：日志打完整栈，对外勿回显内部细节
    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiResponse<Void>> onOther(Exception ex) {
        return ResponseEntity.internalServerError().body(ApiResponse.fail("INTERNAL_ERROR", "服务异常"));
    }
}
```

405、415 等其他框架异常在这个写法里仍会落进兜底；正式项目可让处理器继承 `ResponseEntityExceptionHandler` 保留原状态码。

`BusinessException` 自建，带 `status` + `code` + `message`，在 Service 里抛出。完整落法见 [[02-全局异常处理]]。异常如何被 MVC 接住 → Spring 章「SpringMVC 机制」。

# 6. 验证

1. `POST /api/users`，body 缺 `name` → HTTP 400，`code=INVALID_ARGUMENT`。  
2. `GET /api/users/{id}` 不存在 → Service 抛 `BusinessException`，HTTP 404。  
3. 成功路径返回 `ApiResponse`：查询的 `data` 是 Response 对象，创建返回 201 和新 ID。

# 7. 小结

- 本篇只解决**怎么写接口**：映射、三种模型、校验、统一返回、全局异常（最小版）。  
- 登录 / 异常成品 / AOP 日志竖切 → 业务实现（入口见第 5 节）。  
- Service / 持久化调用 → [[03-分层调用与接MySQL#分层调用|分层调用]]。  
- 目录仍以架构夹为准，不在此重复包树。

下一篇：[[03-分层调用与接MySQL#分层调用|分层调用]]  
返回：[[01-起步与配置|01-起步与配置]]
