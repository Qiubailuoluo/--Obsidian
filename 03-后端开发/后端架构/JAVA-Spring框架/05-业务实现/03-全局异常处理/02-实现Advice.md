# 实现 Advice

在「异常体系」约定好形状之后，用代码落地。

# 1. 业务异常与错误码

```java
public class BizException extends RuntimeException {
    private final int code;
    public BizException(int code, String message) {
        super(message);
        this.code = code;
    }
    public int getCode() { return code; }
}
```

```java
public enum ErrorCode {
    BAD_REQUEST(40000, "请求参数错误"),
    UNAUTHORIZED(40100, "未登录或登录已失效"),
    FORBIDDEN(40300, "无权限"),
    NOT_FOUND(40400, "资源不存在"),
    INTERNAL(50000, "内部错误");

    private final int code;
    private final String message;
    // 构造与 getter
}
```

Service：`throw new BizException(ErrorCode.NOT_FOUND.getCode(), "订单不存在");`

# 2. RestControllerAdvice

```java
@RestControllerAdvice
public class GlobalExceptionHandler {
    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public Result<Void> onValid(MethodArgumentNotValidException ex) {
        String msg = ex.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(err -> err.getField() + " " + err.getDefaultMessage())
                .orElse("参数错误");
        return Result.fail(ErrorCode.BAD_REQUEST.getCode(), msg);
    }

    @ExceptionHandler(BizException.class)
    public Result<Void> onBiz(BizException ex) {
        return Result.fail(ex.getCode(), ex.getMessage());
    }

    @ExceptionHandler(Exception.class)
    public Result<Void> onOther(Exception ex) {
        log.error("unhandled", ex);
        return Result.fail(ErrorCode.INTERNAL.getCode(), ErrorCode.INTERNAL.getMessage());
    }
}
```

`Result` 放 `common/result`，与 Boot Web 写法同一套即可。

# 3. 标准错误体：ProblemDetail（RFC 9457）

Spring 6 / Boot 3 起内置 `ProblemDetail`，按 RFC 9457（取代 RFC 7807）输出 `application/problem+json`：

```json
{
  "type": "https://example.com/errors/order-not-found",
  "title": "订单不存在",
  "status": 404,
  "detail": "订单 1001 不存在",
  "instance": "/api/orders/1001",
  "code": 40400
}
```

```java
@RestControllerAdvice
public class ProblemExceptionHandler {

    @ExceptionHandler(BizException.class)
    public ProblemDetail onBiz(BizException ex) {
        // HTTP 状态按业务码前三位映射，如 40400 → 404
        HttpStatus status = HttpStatus.resolve(ex.getCode() / 100);
        ProblemDetail pd = ProblemDetail.forStatusAndDetail(
                status != null ? status : HttpStatus.BAD_REQUEST, ex.getMessage());
        pd.setTitle("业务错误");
        // 扩展字段：前端仍可按业务码分支
        pd.setProperty("code", ex.getCode());
        return pd;
    }
}
```

```yaml
spring:
  mvc:
    problemdetails:
      # 让 Spring MVC 自带异常（404、405、参数校验等）也输出 ProblemDetail
      enabled: true
```

| 方案 | 适合 |
|------|------|
| `Result` 包装（上一节） | 前端已按 `code` 统一处理、成功失败都 200 |
| `ProblemDetail` | 对外开放 API、多语言客户端、网关按 HTTP 状态统计错误率 |

二选一，项目内统一；不要同一个服务两种错误体混着返回。

# 4. 自检

1. 缺必填 → 参数错误文案  
2. 业务不存在 → 业务码 + 文案  
3. 故意 RuntimeException → 通用内部错误，日志有栈  
4. 无 Token → 仍是 Filter 的 401  
5. 若启用 ProblemDetail：响应头 `Content-Type: application/problem+json`，`status` 与 HTTP 状态一致  

# 5. 小结

- `BizException` + 错误码枚举 + `@RestControllerAdvice` 三件套。  
- 兜底异常打完整日志，对外只给通用文案。  
- 对外 API 可改用 `ProblemDetail`（RFC 9457），与 `Result` 二选一。  

返回：[[00-总览]]
