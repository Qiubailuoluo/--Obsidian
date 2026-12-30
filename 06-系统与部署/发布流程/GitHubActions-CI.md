> 上一篇：[[手工发布与回滚#改完打包上传启动|改完打包上传启动]]  
> 上一篇是手工剧本：本机构建 → 上传 → 启动。这一篇把同样的步骤交给 GitHub Actions：push 后自动构建、测试、打镜像、部署。手工剧本仍然有用，CI 挂了或第一次上线时照它做。

# 1. 整体流程

```mermaid
flowchart LR
  push[push / PR] --> build[构建<br/>mvn package]
  build --> test[测试<br/>mvn verify]
  test -->|PR 到此为止| report[结果回写到 PR]
  test -->|main 分支| image[打镜像<br/>docker build + push]
  image --> deploy[部署<br/>SSH 到服务器 compose pull + up]
  deploy --> check[健康检查<br/>curl /actuator/health]
  check -->|失败| rollback[手动回滚到上一镜像标签]
```

- PR：只跑构建和测试，结果显示在 PR 页面，作为合并门槛（配合分支保护）。
- 合并到 main：再打镜像、部署。
- 部署目标和手工剧本一致：同一台服务器、同一份 `compose.yaml`，只是镜像换成 CI 推送的版本。

# 2. 几个概念

| 名词 | 是什么 |
|------|--------|
| workflow | `.github/workflows/*.yml` 一个文件一条流水线 |
| `on` | 触发条件：push、pull_request、手动 `workflow_dispatch`、定时 |
| job | 一组步骤，跑在一台 runner（GitHub 提供的虚拟机）上；job 之间默认并行，用 `needs` 串起来 |
| step | 一条命令（`run`）或一个现成动作（`uses`） |
| secrets | 仓库设置里存的密钥，运行时以 `${{ secrets.NAME }}` 注入，日志里自动打码 |
| environment | 部署环境（如 production），可单独放 secrets、要求人工审批 |

# 3. 最小 workflow：Maven 项目

放在仓库 `.github/workflows/ci.yml`：

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

# 默认只给读权限；推镜像到 GHCR 的 job 再单独放开
permissions:
  contents: read

jobs:
  build-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: "21"
          cache: maven            # 缓存 ~/.m2，第二次起快很多
      - name: Build and test
        run: mvn -B verify
      - uses: actions/upload-artifact@v4
        with:
          name: app-jar
          path: target/*.jar

  image:
    needs: build-test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v4
      - uses: docker/setup-buildx-action@v3
      - uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}
      - uses: docker/build-push-action@v6
        with:
          context: .
          push: true
          # 用提交 id 打标签，回滚时能精确找到上一版
          tags: ghcr.io/${{ github.repository }}:${{ github.sha }}
          cache-from: type=gha
          cache-to: type=gha,mode=max

  deploy:
    needs: image
    runs-on: ubuntu-latest
    environment: production
    steps:
      - name: Deploy over SSH
        env:
          SSH_KEY: ${{ secrets.DEPLOY_SSH_KEY }}
          HOST: ${{ secrets.DEPLOY_HOST }}
          TAG: ${{ github.sha }}
        run: |
          install -m 600 /dev/null key && printf '%s\n' "$SSH_KEY" > key
          ssh -i key -o StrictHostKeyChecking=accept-new deploy@"$HOST" \
            "cd /opt/apps/my-service && IMAGE_TAG=$TAG docker compose pull && IMAGE_TAG=$TAG docker compose up -d"
          rm -f key
      - name: Health check
        run: curl -fsS --retry 10 --retry-delay 5 "https://${{ secrets.DEPLOY_HOST }}/actuator/health"
```

镜像用的 Dockerfile 见 [[06-系统与部署/00-索引|06-系统与部署]] 的多阶段构建篇。服务器上的 `compose.yaml` 里写 `image: ghcr.io/<owner>/<repo>:${IMAGE_TAG}`。

action 的主版本（`@v4`、`@v6`）会升级，抄之前到各 action 的仓库页确认最新主版本。

# 4. secrets 怎么管

- 放哪：仓库 Settings → Secrets and variables → Actions。生产相关的放进 `production` environment，并开启 required reviewers，部署前要人点批准。
- 放什么：部署用 SSH 私钥（专用账号、只授权必要目录）、服务器地址、镜像仓库口令。推 GHCR 用自带的 `GITHUB_TOKEN`，不用另建。
- 不放什么：应用自己的数据库口令最好留在服务器的 `.env` 或密钥管理里，CI 只负责「换镜像」。
- 不要 `echo` secret 到日志；不要在 `pull_request` 触发的 job 里用生产 secrets（来自 fork 的 PR 默认拿不到 secrets，这是有意的）。
- 用 `permissions` 把 `GITHUB_TOKEN` 权限收到最小。
- 更进一步：云厂商支持 OIDC 时，用短期令牌代替长期密钥。

# 5. 和手工剧本的对应

| 手工剧本步骤 | CI 里对应 |
|--------------|-----------|
| 本机 `mvn package` | `build-test` job |
| 本机跑测试 | `mvn verify`，失败即停 |
| SFTP 上传 jar | 推镜像到 GHCR，服务器 `compose pull` |
| 切换 current 并重启 | `compose up -d` 换成新标签 |
| 端口与日志核对 | Health check 步骤 |
| 回滚：拷回上一版 | 用上一个提交 id 的标签重新 `up -d` |

上面的示例工作流没有自动回滚步骤，健康检查失败后要按上表手动处理。

前端同理：Vue 用 `npm ci && npm run build`，Flutter Web 用 `flutter build web`，产物打进 Nginx 镜像或上传到静态托管。

# 6. 常见坑

- runner 时区、语言环境和本机不同，依赖本地时间的测试在 CI 上失败。
- 测试要连 MySQL / Redis：在 job 里用 `services:` 起容器，或用 Testcontainers。
- 每次都全量下载依赖：忘了 `cache: maven` 或 `cache-from`。
- 部署 job 失败要看停在哪一步：`up -d` 之前失败，线上还是旧版，修好后重跑即可；之后健康检查失败，线上可能已经换成新版，需按上表手动回滚。

# 小结

- PR 跑构建 + 测试作为合并门槛；main 再打镜像、部署、健康检查。
- 镜像标签用提交 id，回滚就是换回上一个标签。
- secrets 放 environment，权限最小化，日志不打印。

返回：[[06-系统与部署/00-索引|06-系统与部署]]
