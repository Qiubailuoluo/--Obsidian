# 1. 定位

发 HTTP 请求，验登录、CRUD、带 Token 的接口。前端页面之外的「接口探针」：后端写完先在这里调通，再交给前端联调。

三个核心概念：

| 概念 | 是什么 |
|------|--------|
| Collection | 一组请求，按模块分文件夹（用户、订单…），可整体运行 |
| Environment | 一组变量（`local` / `cloud`），切换环境不用改请求 |
| Variable | `{{name}}` 占位，作用域从大到小：Global → Collection → Environment → 请求内 |

# 2. 环境变量

建 Environment（如 `local` / `cloud`）：

| 变量 | 示例 | 说明 |
|------|------|------|
| `baseUrl` | `http://127.0.0.1:8080` | cloud 环境填域名 |
| `token` | 登录后自动写入 | 不要手抄 |
| `userId` | 测试账号 id | 方便拼路径 |

URL：`{{baseUrl}}/api/orders/mine`  
Header：`Authorization: Bearer {{token}}`

变量有 Initial value 和 Current value 两栏：Initial 会随导出、同步到团队工作区；Current 只在本机。口令、Token 只填 Current。

# 3. 登录后自动存 Token

在登录请求的 Scripts → Post-response 里写：

```javascript
// 登录接口返回 { "data": { "token": "..." } } 时
const body = pm.response.json();
pm.environment.set("token", body.data.token);

pm.test("登录成功", () => pm.response.to.have.status(200));
```

之后同一环境下的请求直接用 `{{token}}`。也可以在 Collection 的 Authorization 里统一设 Bearer `{{token}}`，子请求选 Inherit from parent，不用每个请求都写 Header。

# 4. 最小联调

1. 健康检查：`GET {{baseUrl}}/actuator/health` 通网
2. `POST {{baseUrl}}/api/auth/login` → 脚本写入 token
3. 带 Bearer 调业务接口
4. 不带 Token → 期望 401；换无权限账号 → 期望 403

整个 Collection 可以用 Runner 顺序跑一遍，当作冒烟测试。命令行跑用 Postman CLI 或 newman，能接进 CI（见 [[06-系统与部署/00-索引|06-系统与部署]]）。

也可对照 Knife4j / FastAPI `/docs`：它们从代码生成，适合查参数；Postman 适合存「调用顺序 + 测试断言」。OpenAPI 文档可直接 Import 成 Collection。

# 5. 替代品

| 工具 | 特点 | 适合 |
|------|------|------|
| Postman | 生态最全，团队工作区、Mock、监控；新版强调登录与云同步 | 团队已在用 |
| Bruno | 开源、离线，Collection 是纯文本文件，直接放进 Git 仓库 | 想把接口用例跟代码一起版本管理 |
| Apifox | 国产，文档 + 调试 + Mock + 自动化测试一体，中文界面 | 国内团队、要接口文档协作 |

概念是通用的：集合、环境、变量、前后置脚本，换工具只是换界面。

# 6. 注意

- Token、密码勿导出到会进 Git 的 Collection；导出前检查 Initial value。
- Postman 不跑浏览器 CORS；Postman 通了、前端仍可能跨域失败，要看后端 CORS 配置。
- 调云端接口走 HTTPS；自签证书在 Settings 里关 SSL 校验只限测试环境。

# 小结

- Collection 存请求，Environment 管 `baseUrl` / `token`，变量用 `{{}}`。
- 登录请求用脚本自动写 token，Collection 统一继承鉴权。
- 想把用例放进 Git，可考虑 Bruno；国内文档协作可看 Apifox。

返回：[[06-系统与部署/00-索引|06-系统与部署]]
