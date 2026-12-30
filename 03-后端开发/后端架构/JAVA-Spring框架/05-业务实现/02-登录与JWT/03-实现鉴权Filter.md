# 实现鉴权 Filter

登录已能发 JWT 之后：每个受保护请求都要**验 Token，并让业务读到当前用户**。

# 1. 用户上下文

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

# 2. Filter

```java
public class JwtAuthFilter extends OncePerRequestFilter {
    private final JwtService jwtService;
    private static final List<String> WHITE = List.of(
            "/api/auth/login",
            "/api/auth/register",
            "/doc.html",
            "/v3/api-docs",
            "/swagger-ui"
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
            res.setStatus(401);
            return;
        }
        try {
            UserContext.set(jwtService.parseUserId(header.substring(7)));
            chain.doFilter(req, res);
        } catch (Exception e) {
            res.setStatus(401);
        } finally {
            UserContext.clear();
        }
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

# 3. 请求怎么带 Token

```http
GET /api/orders/mine
Authorization: Bearer eyJhbGciOiJIUzI1NiJ9...
```

文档调试时在 Authorize 填 `Bearer <token>`。

# 4. 自检与注意

| 检查 | 预期 |
|------|------|
| 无 Token 调业务接口 | 401 |
| 合法 Token | 进入 Controller，`UserContext` 有值 |
| 篡改 / 过期 | 401 |
| 白名单路径 | 无需 Token |

- JWT 泄露在过期前可被冒用 → 过期别太长。  
- 「立刻踢下线」要黑名单（如 Redis），纯 JWT 做不到。  
- 403（无角色）在业务或 Security 里另判，与「没 Token」的 401 分开。

# 5. 主流替代：Spring Security 6

上面手写 `OncePerRequestFilter` 便于看懂原理。生产项目更常见的是 **Spring Security 6**：用 `SecurityFilterChain` Bean 声明规则（`WebSecurityConfigurerAdapter` 已删除）。

```java
@Configuration
@EnableWebSecurity
public class SecurityConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http, JwtAuthFilter jwtFilter) throws Exception {
        http
            // 无状态 API：关 CSRF、不建 Session
            .csrf(csrf -> csrf.disable())
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(auth -> auth
                .requestMatchers("/api/auth/**", "/doc.html", "/v3/api-docs/**").permitAll()
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated())
            // 自己的 JWT 过滤器放在用户名密码过滤器之前
            .addFilterBefore(jwtFilter, UsernamePasswordAuthenticationFilter.class);
        return http.build();
    }
}
```

| 维度 | 手写 Filter | Spring Security |
|------|-------------|-----------------|
| 白名单 / 角色 | 自己写 `List` 和 if | `requestMatchers` + `hasRole` 声明 |
| 当前用户 | 自建 `UserContext` | `SecurityContextHolder`，Controller 可注入 `@AuthenticationPrincipal` |
| 401 / 403 | 自己 `setStatus` | `AuthenticationEntryPoint` / `AccessDeniedHandler` 统一处理 |
| 方法级权限 | 无 | `@EnableMethodSecurity` + `@PreAuthorize("hasRole('ADMIN')")` |

改用 Security 时，`JwtAuthFilter` 解析成功后应往 `SecurityContextHolder` 里放 `Authentication`，而不是只写 `UserContext`。签发 Token 交给独立认证中心（Keycloak 等）时，可直接用 `spring-boot-starter-oauth2-resource-server` 配 `jwt()` 校验，不再自写解析。

# 6. 小结

- Filter 验 Bearer Token，成功写 `UserContext`，`finally` 必须清理。  
- 白名单放登录、注册、文档路径。  
- 生产主流是 Spring Security 6 的 `SecurityFilterChain`，手写 Filter 用来理解原理。  

返回：[[00-总览]]
