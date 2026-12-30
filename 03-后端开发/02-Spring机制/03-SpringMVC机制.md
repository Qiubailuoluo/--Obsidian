> 上一篇：[[02-AOP与事务]]  
> 注解**写法**见 [[01-起步与配置|01-起步与配置]]（「Web 写法」篇）；**包规范**见 [[01-经典分层与按功能分包|01-经典分层与按功能分包]]。本篇只讲门内调度。

# 1. 定位

Spring MVC 是 Web 框架：把 HTTP 请求派到某个 Controller 方法，再写出响应。  
Boot 的 `starter-web` 已自动装配；你很少手写 `DispatcherServlet` 注册，但排障（404、参数绑不上、异常谁处理）需要知道这条链。

# 2. 核心链路

```text
HTTP
 → Filter 链（鉴权、traceId…）
 → DispatcherServlet（前端控制器）
 → HandlerMapping（URL + 方法 → Handler）
 → HandlerAdapter（调用 Controller 方法）
 → 参数解析（@PathVariable / @RequestBody…）→ 校验（@Valid）
 → Controller 方法
 → 返回值处理（@ResponseBody / ApiResponse → JSON）
 → 若抛错 → @ExceptionHandler / @ControllerAdvice
```

```mermaid
flowchart TB
  F[Filter] --> DS[DispatcherServlet]
  DS --> HM[HandlerMapping]
  HM --> HA[HandlerAdapter]
  HA --> CTL[Controller方法]
  CTL --> RR[返回值/异常处理]
```

一次 `POST /api/users` 的完整时序：

```mermaid
sequenceDiagram
  participant Cl as 客户端
  participant F as Filter 链
  participant DS as DispatcherServlet
  participant HM as HandlerMapping
  participant I as HandlerInterceptor
  participant HA as HandlerAdapter
  participant AR as 参数解析器
  participant Ctl as Controller
  participant MC as HttpMessageConverter
  participant ER as HandlerExceptionResolver
  Cl->>F: HTTP 请求
  F->>DS: 放行（未登录可在此直接 401）
  DS->>HM: 找 Handler
  HM-->>DS: HandlerMethod + 拦截器链
  DS->>I: preHandle（返回 false 则中止）
  DS->>HA: handle
  HA->>AR: @RequestBody / @PathVariable
  AR->>MC: JSON → DTO（Jackson）
  AR-->>HA: 参数（@Valid 在此校验）
  HA->>Ctl: 调方法
  Ctl-->>HA: 返回 ApiResponse
  HA->>MC: ApiResponse → JSON 写响应
  DS->>I: postHandle / afterCompletion
  alt 任一步抛异常
    DS->>ER: 交给 @ExceptionHandler / @ControllerAdvice
    ER-->>Cl: 统一错误响应
  end
  DS-->>Cl: HTTP 响应
```

Filter 属于 Servlet 容器，在 DispatcherServlet **之前**，它抛的异常 `@ControllerAdvice` 接不到；Interceptor 在 DispatcherServlet **之内**，能拿到具体 HandlerMethod。

| 组件 | 干什么 |
|------|--------|
| DispatcherServlet | 总调度 |
| HandlerMapping | 找到「哪个方法」 |
| HandlerAdapter | 「怎么调用」该方法 |
| 参数解析器 | 把请求变成方法参数 |
| 返回值处理器 | 把返回值变成 HTTP 响应 |
| `HandlerInterceptor` | 进出 Controller 前后的钩子（登录态、耗时） |
| `HttpMessageConverter` | JSON ↔ 对象（Jackson） |
| `@ControllerAdvice` | 全局异常等横切（写法在 Boot） |

# 3. 和 Boot 写法的对应

| 你在 Boot 里写的 | 链路上的位置 |
|------------------|--------------|
| `@GetMapping("/api/users/{id}")` | Mapping 登记 |
| `@RequestBody` + `@Valid` | 进方法前：解析 + 校验 |
| `ApiResponse` / `UserResponse` | 返回值处理成 JSON |
| `GlobalExceptionHandler` | 异常出口 |

内嵌 Tomcat：Boot 把容器和 DispatcherServlet 接好；进程模型细节可后读，主线不堵在这里。

# 4. 排障

| 现象 | 先查 |
|------|------|
| 404 | 路径、`context-path`、Controller 是否被扫描到 |
| 400 / 校验失败 | `@Valid` 是否触发；全局异常是否处理 `MethodArgumentNotValidException` |
| 500 | 是否被 Advice 接住；日志栈 |
| 有 Filter 但进不了 Controller | Filter 顺序、是否放行、是否提前 `sendError` |

# 5. 小结

- 本篇补「请求怎么进门」；不是第二条入门课。  
- 链路：Filter → DispatcherServlet → HandlerMapping → Interceptor → 参数解析/转换/校验 → Controller → 返回值转换 → 异常解析。  
- Filter 的异常 Advice 接不到；Interceptor 的可以。  
- 日常编码回 Boot 的「Web 写法」；吃透容器回 [[01-容器与Bean#容器与Bean|容器与Bean]]。  
- Spring 机制夹到此收束；多服务见 [[01-版本与BOM|01-版本与BOM]]。

返回：[[01-容器与Bean|01-容器与Bean]]
