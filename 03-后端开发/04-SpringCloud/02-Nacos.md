> 上一篇：[[01-版本与BOM#版本与BOM|版本与BOM]]  
> 原理回 [[05-数据库与中间件/00-索引|05-数据库与中间件]]（Nacos 目录）。本篇只写接到 Boot 服务。

# 1. 定位

Nacos 同时承担：**服务注册发现** + **配置中心**。服务启动后向 Nacos 登记；
其它服务与 Gateway 按服务名发现实例；配置可从 Nacos 拉取并覆盖本地。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-cloud-starter-alibaba-nacos-discovery`；配置再用 `…-nacos-config` |
| 配置 | `spring.application.name`、`spring.cloud.nacos.discovery.server-addr` |
| 代码 | 启动类 `@SpringBootApplication`；发现侧常加 `@EnableDiscoveryClient`（Boot/Cloud 版本下有时可不显式） |
| 进程 | 本机或 Docker 起 Nacos；地址走环境变量 |

# 3. 步骤

**注册（discovery）**

```yaml
spring:
  application:
    name: user-service
  cloud:
    nacos:
      discovery:
        server-addr: ${NACOS_ADDR:127.0.0.1:8848}
```

**配置（config，可选）**

```yaml
spring:
  cloud:
    nacos:
      config:
        server-addr: ${NACOS_ADDR:127.0.0.1:8848}
        file-extension: yaml
  config:
    import: optional:nacos:${spring.application.name}.yaml
```

敏感项仍用环境变量 / Nacos 加密方案，**不要把生产密钥写进仓库里的 dataId 示例**。

# 4. 流程

```text
服务启动 → 连 Nacos → 注册实例（ip:port + 服务名）
消费者 / Gateway → 按服务名向 Nacos 查询实例列表 → 负载均衡调用
配置：启动/刷新 → 拉取 dataId → 覆盖 Environment
```

本地 `application.yml` 与 Nacos 配置的覆盖顺序：以当前 Boot/Cloud 文档为准；排障时打印生效配置或临时端点确认。

# 5. 验证

1. Nacos 控制台「服务管理」能看到 `user-service` 健康实例。  
2. 停掉实例，列表变为不健康或消失。  
3. 改 Nacos 中某非敏感配置并刷新（若开启动态刷新），应用行为变化符合预期。  
4. `server-addr` 错误时启动失败日志明确，而非静默用错环境。

# 6. 小结

- 服务名 = 发现与 Feign / Gateway 路由的关键。  
- 下一篇：统一入口 [[03-Gateway与调用链#Gateway|Gateway]]。

下一篇：[[03-Gateway与调用链#Gateway|Gateway]]  
返回：[[01-版本与BOM|01-版本与BOM]]
