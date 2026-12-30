# 概念与流程

## 1. 登录要解决什么

HTTP **无状态**：每个请求默认互不认识。业务却要知道「这是用户 42」。

| 方式 | 思路 | 特点 |
|------|------|------|
| Session | 服务端存会话，浏览器带 Cookie | 有状态；集群要分享 Session 或粘滞 |
| **JWT** | 服务端签发签名令牌，客户端每次请求带上 | 服务端可不存会话；适合前后端分离 API |

本主题采用：**登录成功 → 签发 JWT → 之后请求在 Header 携带 → Filter（或 Security）校验**。

## 2. JWT 是什么

**JWT（JSON Web Token）** 通常是三段、用 `.` 连接：

```text
xxxxx.yyyyy.zzzzz
│       │       └─ 签名（防篡改）
│       └─ Payload（用户 id、过期时间等；可被解码，勿放机密）
└─ Header（算法等）
```

- 签名用服务端密钥；改 Payload 后签名对不上 → 校验失败。  
- Payload 可被解开阅读 → 不要放密码。  
- 密钥只放环境变量，**禁止进仓库**。

分工：登录接口 **验身份并发令牌**；JWT **证明后续请求仍是同一人**。

## 3. 流程

```mermaid
sequenceDiagram
  participant C as 客户端
  participant L as 登录接口
  participant F as JwtAuthFilter
  participant API as 业务接口

  C->>L: POST 用户名密码
  L-->>C: accessToken
  C->>F: 业务请求 + Bearer token
  F->>F: 验签、查过期
  alt 无效
    F-->>C: 401
  else 有效
    F->>API: 写入用户上下文后放行
    API-->>C: 200
  end
```

```mermaid
flowchart TB
  req[HTTP请求] --> wl{白名单?}
  wl -->|登录/文档等| pass[放行]
  wl -->|否| has{有Bearer?}
  has -->|否| e401[401]
  has -->|是| ok{验签且未过期?}
  ok -->|否| e401
  ok -->|是| ctx[写入userId]
  ctx --> ctrl[Controller]
```

| 状态 | 含义 |
|------|------|
| 401 | 没登录 / Token 无效 |
| 403 | 已登录但无权限 |

## 4. 实现时有哪些零件

| 零件 | 作用 |
|------|------|
| 用户表 + BCrypt | 存密码哈希 |
| JwtService | 签发 / 解析 |
| 登录接口 | 验密并发 token |
| JwtAuthFilter | 每请求校验 |
| 白名单 | 登录、文档等跳过校验 |
| UserContext | 业务取当前用户 |

可选 Spring Security（更重）；本文件夹示例用 Filter + JWT。

## 5. 小结

- 登录负责验身份并发令牌，JWT 负责证明后续请求是同一人。  
- Payload 可被解码，不放机密；密钥只走环境变量。  
- 401 是没登录，403 是没权限。  

# 实现登录与签发

前置：用户表已能读写（可配合 Boot 接 MySQL）。本篇只做**登录接口 + JWT 签发**。

## 1. 配置

```yaml
app:
  jwt:
    secret: ${JWT_SECRET}
    expire-minutes: ${JWT_EXPIRE_MINUTES:120}
```

`JWT_SECRET` 足够长，仅环境变量注入。

## 2. JwtService

```java
@Service
public class JwtService {
    private final SecretKey key;
    private final long expireMs;

    public JwtService(
            @Value("${app.jwt.secret}") String secret,
            @Value("${app.jwt.expire-minutes}") long expireMinutes) {
        this.key = Keys.hmacShaKeyFor(secret.getBytes(StandardCharsets.UTF_8));
        this.expireMs = expireMinutes * 60_000L;
    }

    public String createToken(Long userId) {
        Date now = new Date();
        return Jwts.builder()
                .subject(String.valueOf(userId))
                .issuedAt(now)
                .expiration(new Date(now.getTime() + expireMs))
                .signWith(key)
                .compact();
    }

    public Long parseUserId(String token) {
        Claims claims = Jwts.parser()
                .verifyWith(key)
                .build()
                .parseSignedClaims(token)
                .getPayload();
        return Long.valueOf(claims.getSubject());
    }
}
```

（jjwt 0.12+ API；旧版以依赖文档为准。）

## 3. 登录接口

```java
@RestController
@RequestMapping("/api/auth")
public class AuthController {
    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @PostMapping("/login")
    public ApiResponse<LoginResponse> login(@Valid @RequestBody LoginRequest dto) {
        return ApiResponse.success(authService.login(dto.getUsername(), dto.getPassword()));
    }
}
```

```java
@Service
public class AuthService {
    private final UserMapper userMapper;
    private final JwtService jwtService;
    private final BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();

    public AuthService(UserMapper userMapper, JwtService jwtService) {
        this.userMapper = userMapper;
        this.jwtService = jwtService;
    }

    public LoginResponse login(String username, String rawPassword) {
        UserEntity user = userMapper.findByUsername(username);
        if (user == null || !encoder.matches(rawPassword, user.getPasswordHash())) {
            throw new BusinessException(HttpStatus.UNAUTHORIZED, "BAD_CREDENTIALS", "用户名或密码错误");
        }
        return new LoginResponse(jwtService.createToken(user.getId()), user.getId());
    }
}
```

注册时：`encoder.encode(rawPassword)` 再入库，**禁止明文**。

## 4. 客户端怎么拿 Token

```http
POST /api/auth/login
Content-Type: application/json

{"username":"u1","password":"***"}
```

响应 `data` 里的 token 留给后续请求（鉴权见下文「实现鉴权 Filter」）。

## 5. 自检

- 密码对 → 返回 token；错 → 业务错误且无 token  
- 仓库无 secret 明文  

## 6. 小结

- 密码 BCrypt 哈希入库，登录时 `matches` 校验。  
- JwtService 负责签发与解析，secret 足够长且不进仓库。  
- 登录成功返回 token 与用户 ID，失败不泄露是用户名错还是密码错。  

# 实现鉴权Filter

登录已能发 JWT 之后：每个受保护请求都要**验 Token，并让业务读到当前用户**。

## 1. 用户上下文

```java
public final class UserContext {
    private static final ThreadLocal<Long> HOLDER = new ThreadLocal<>();
    private UserContext() {}
    public static void set(Long userId) { HOLDER.set(userId); }
    public static Long get() { return HOLDER.get(); }
    public static void clear() { HOLDER.remove(); }
}
```

业务：`Long userId = UserContext.get();`  
`finally` 里必须 `clear()`，避免线程池复用脏数据。

## 2. Filter

```java
public class JwtAuthFilter extends OncePerRequestFilter {
    private final JwtService jwtService;
    private static final List<String> WHITE = List.of(
            "/api/auth/login",
            "/api/auth/register",
            "/doc.html",
            "/v3/api-docs",
            "/swagger-ui",
            "/webjars"
    );

    public JwtAuthFilter(JwtService jwtService) {
        this.jwtService = jwtService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String path = req.getRequestURI();
        if (WHITE.stream().anyMatch(path::startsWith)) {
            chain.doFilter(req, res);
            return;
        }
        String header = req.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            unauthorized(res);
            return;
        }
        Long userId;
        try {
            userId = jwtService.parseUserId(header.substring(7));
        } catch (Exception e) {
            unauthorized(res); // 只把“令牌无效”算作 401，下游业务异常照常抛出
            return;
        }
        try {
            UserContext.set(userId);
            chain.doFilter(req, res);
        } finally {
            UserContext.clear();
        }
    }

    // Filter 里抛的异常到不了 RestControllerAdvice，统一错误体要自己写
    private void unauthorized(HttpServletResponse res) throws IOException {
        res.setStatus(401);
        res.setContentType("application/json;charset=UTF-8");
        res.getWriter().write("{\"code\":\"UNAUTHENTICATED\",\"message\":\"未登录或登录已失效\",\"data\":null}");
    }
}
```

```java
@Configuration
public class FilterConfig {
    @Bean
    public FilterRegistrationBean<JwtAuthFilter> jwtFilter(JwtService jwtService) {
        FilterRegistrationBean<JwtAuthFilter> bean = new FilterRegistrationBean<>();
        bean.setFilter(new JwtAuthFilter(jwtService));
        bean.addUrlPatterns("/*");
        bean.setOrder(1);
        return bean;
    }
}
```

## 3. 请求怎么带 Token

```http
GET /api/orders/mine
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...
```

文档调试时在 Authorize 填 `Bearer <token>`。

## 4. 自检与注意

| 检查 | 预期 |
|------|------|
| 无 Token 调业务接口 | 401 |
| 合法 Token | 进入 Controller，`UserContext` 有值 |
| 篡改 / 过期 | 401 |
| 白名单路径 | 无需 Token |

- JWT 泄露在过期前可被冒用 → 过期别太长。  
- 「立刻踢下线」要黑名单（如 Redis），纯 JWT 做不到。  
- 403（无角色）在业务或 Security 里另判，与「没 Token」的 401 分开。

## 5. 主流替代：Spring Security 6

上面手写 `OncePerRequestFilter` 便于看懂原理。生产项目更常见的是 **Spring Security 6**：用 `SecurityFilterChain` Bean 声明规则（`WebSecurityConfigurerAdapter` 已删除）。

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http, JwtService jwtService) throws Exception {
        http
            // 无状态 API：关 CSRF、不建 Session
            .csrf(csrf -> csrf.disable())
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/auth/**", "/doc.html", "/v3/api-docs/**", "/swagger-ui/**", "/webjars/**").permitAll()
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated())
            // 未认证返回 401（示意，错误体同上面的 unauthorized）
            .exceptionHandling(e -> e.authenticationEntryPoint((req, res, ex) -> res.setStatus(401)))
            // 自己的 JWT 过滤器放在用户名密码过滤器之前
            .addFilterBefore(new JwtSecurityFilter(jwtService), UsernamePasswordAuthenticationFilter.class);
        // 用 Security 方案时删掉上面的 FilterConfig，避免过滤器注册两次
        return http.build();
    }
}
```

Security 版过滤器要把身份写进 `SecurityContextHolder`，只写 `UserContext` 的话 `authenticated()` 不会放行：

```java
public class JwtSecurityFilter extends OncePerRequestFilter {
    private final JwtService jwtService;

    public JwtSecurityFilter(JwtService jwtService) {
        this.jwtService = jwtService;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String header = req.getHeader("Authorization");
        if (header != null && header.startsWith("Bearer ")) {
            try {
                Long userId = jwtService.parseUserId(header.substring(7));
                // 第三个参数是权限列表；要用 hasRole("ADMIN")，这里需给出 ROLE_ADMIN
                SecurityContextHolder.getContext().setAuthentication(
                        new UsernamePasswordAuthenticationToken(userId, null, List.of()));
            } catch (Exception e) {
                SecurityContextHolder.clearContext();
            }
        }
        chain.doFilter(req, res);
    }
}
```

| 维度 | 手写 Filter | Spring Security |
|------|-------------|-----------------|
| 白名单 / 角色 | 自己写 `List` 和 if | `requestMatchers` + `hasRole` 声明 |
| 当前用户 | 自建 `UserContext` | `SecurityContextHolder`，Controller 可注入 `@AuthenticationPrincipal` |
| 401 / 403 | 自己 `setStatus` | `AuthenticationEntryPoint` / `AccessDeniedHandler` 统一处理 |
| 方法级权限 | 无 | `@EnableMethodSecurity` + `@PreAuthorize("hasRole('ADMIN')")` |

签发 Token 交给独立认证中心（Keycloak 等）时，可直接用 `spring-boot-starter-oauth2-resource-server` 配 `jwt()` 校验，不再自写解析。

## 6. 小结

- Filter 验 Bearer Token，成功写 `UserContext`，`finally` 必须清理。  
- 白名单放登录、注册、文档路径。  
- 生产主流是 Spring Security 6 的 `SecurityFilterChain`，手写 Filter 用来理解原理。  

返回：[[03-后端开发/00-索引|索引]]
