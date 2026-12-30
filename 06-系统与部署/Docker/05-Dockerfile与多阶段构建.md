> 上一篇：[[04-Compose入门]]  
> 前面几篇用的是别人做好的镜像。这一篇把自己的 Spring Boot jar 和 Vite 前端打成镜像：Dockerfile 写法、多阶段构建、健康检查、非 root 运行。

# 1. Dockerfile 是什么

一份「从基础镜像出发，一步步加东西」的脚本。每条指令产生一层，层可以被缓存复用。

| 指令 | 干什么 |
|------|--------|
| `FROM` | 基础镜像，多阶段时可写多次并 `AS` 命名 |
| `WORKDIR` | 后续命令的工作目录 |
| `COPY` | 把构建上下文里的文件拷进镜像 |
| `RUN` | 构建时执行命令（装依赖、编译） |
| `ENV` / `ARG` | 运行期环境变量 / 仅构建期参数 |
| `EXPOSE` | 声明端口（文档作用，真正映射靠 `-p`） |
| `USER` | 之后以哪个用户运行 |
| `HEALTHCHECK` | 容器自检命令 |
| `ENTRYPOINT` / `CMD` | 容器启动时跑什么 |

缓存规则：某一层的输入变了，它和之后的层全部重建。所以**先拷依赖清单、装依赖，再拷源码**，改代码时依赖层直接命中缓存。

# 2. 多阶段构建

编译需要 JDK、Maven、Node；运行只需要 JRE 或 Nginx。多阶段构建在前一阶段编译，最后一阶段只拷产物，镜像小、攻击面小、不带源码。

```mermaid
flowchart LR
  subgraph build[阶段 build：maven + JDK]
    pom[COPY pom.xml] --> dep[下载依赖 缓存层]
    dep --> src[COPY src]
    src --> pkg[mvn package]
  end
  subgraph run[阶段 runtime：仅 JRE]
    jar["COPY --from=build app.jar"]
    jar --> start[java -jar]
  end
  pkg -->|只拷 jar| jar
```

# 3. Spring Boot jar

```dockerfile
# syntax=docker/dockerfile:1
FROM maven:3.9-eclipse-temurin-21 AS build
WORKDIR /src
COPY pom.xml .
# 依赖单独一层；cache mount 让 ~/.m2 在多次构建间复用（需 BuildKit）
RUN --mount=type=cache,target=/root/.m2 mvn -B -q dependency:go-offline
COPY src ./src
RUN --mount=type=cache,target=/root/.m2 mvn -B -q -DskipTests package

FROM eclipse-temurin:21-jre
WORKDIR /app
# 建一个无特权用户，不用 root 跑应用
RUN groupadd -r app && useradd -r -g app app
COPY --from=build /src/target/*.jar app.jar
USER app
EXPOSE 8080
# 需要 actuator；镜像里没有 curl 时可改用 wget 或自带探针
HEALTHCHECK --interval=15s --timeout=3s --start-period=40s --retries=3 \
  CMD curl -fsS http://127.0.0.1:8080/actuator/health || exit 1
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "app.jar"]
```

- 基础镜像写明主版本（`21-jre`），不用 `latest`，构建才可复现。
- `ENTRYPOINT` 用 JSON 数组写法，Java 进程是 PID 1，能收到 `docker stop` 的 SIGTERM，优雅停机才生效。
- 运行期配置（数据库地址、口令）走 `-e` 或 Compose 的 `environment`，不写进镜像。
- `eclipse-temurin` 的 JRE 镜像是否自带 `curl` 随版本而变，构建后 `docker run --rm <镜像> which curl` 确认一下。

# 4. Vite 静态站点

```dockerfile
# syntax=docker/dockerfile:1
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
```

SPA 路由刷新 404 的问题，在 `nginx.conf` 里加 `try_files $uri $uri/ /index.html;`。`VITE_` 开头的变量在 `npm run build` 时就写死进了 js，换环境要重新构建，或改成运行时从接口取配置。

想让 Nginx 也不以 root 运行，可换 `nginxinc/nginx-unprivileged` 镜像（监听 8080）。

# 5. .dockerignore

构建上下文会整个发给构建器。不排除的话，`node_modules`、`target`、`.git` 都被上传，又慢又可能把密钥带进镜像。

```gitignore
.git
node_modules
target
dist
*.log
.env
.idea
.vscode
```

# 6. BuildKit 与 buildx

- Docker 23+ 默认用 BuildKit 构建：并行执行、`--mount=type=cache` 缓存挂载、`--mount=type=secret` 构建期密钥（不留在层里）。
- `docker buildx` 是它的命令行前端，能跨架构构建。Apple 芯片或 ARM 云主机要用：

```bash
docker build -t my-service:1.0.0 .
docker buildx build --platform linux/amd64,linux/arm64 -t registry.example.com/my-service:1.0.0 --push .
docker image ls my-service
docker history my-service:1.0.0      # 看每层大小，找大头
```

标签用版本号或 git 提交短 id，不要只靠 `latest`，回滚才找得到上一版。

# 7. 接进 Compose：等依赖真的就绪

```yaml
services:
  mysql:
    image: mysql:8.4
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "127.0.0.1", "-uroot", "-p${MYSQL_ROOT_PASSWORD}"]
      interval: 5s
      timeout: 3s
      retries: 20
  api:
    build: .
    ports:
      - "8080:8080"
    environment:
      SPRING_DATASOURCE_URL: jdbc:mysql://mysql:3306/app
    depends_on:
      mysql:
        condition: service_healthy
```

`condition: service_healthy` 让 api 等到 mysql 健康检查通过才启动，比短写法 `depends_on: [mysql]` 可靠。`docker compose ps` 里能看到 `healthy` / `unhealthy`。

# 8. 常见坑

- `COPY . .` 写在装依赖前面：每改一行代码都重新下载依赖。
- 镜像里跑 `mvn spring-boot:run`：带着整套 JDK 和源码上线，镜像大、启动慢。
- 容器内存被限，JVM 仍按宿主机内存算堆：用 `MaxRAMPercentage`，别写死很大的 `-Xmx`。
- 健康检查命令在镜像里不存在（没装 curl）：容器永远 `starting` / `unhealthy`。

# 小结

- 多阶段：编译阶段带工具链，运行阶段只放产物。
- 先拷依赖清单再拷源码；`.dockerignore` 排除无关文件。
- 非 root 运行、写 `HEALTHCHECK`、Compose 用 `service_healthy` 等依赖。
- 打好的镜像怎么在 CI 里构建和推送，见 [[06-系统与部署/00-索引|06-系统与部署]]。

返回：[[06-系统与部署/00-索引|06-系统与部署]]
