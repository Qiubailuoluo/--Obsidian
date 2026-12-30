> 上一篇：[[03-端口与数据卷]]  
> 多个容器要同一张网、同一份配置时，用 Compose 写一份文件，不要手敲五条 run。

# 1. 一份最小文件

在项目里放 `compose.yaml`（或 `docker-compose.yml`）：

```yaml
services:
  mysql:
    image: mysql:8.0
    ports:
      - "3306:3306"
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
    volumes:
      - mysql-data:/var/lib/mysql
  redis:
    image: redis:7
    ports:
      - "6379:6379"

volumes:
  mysql-data:
```

```bash
docker compose up -d
docker compose ps
docker compose logs -f mysql
docker compose down          # 停并移除容器，默认保留 named volume
```

口令放在同目录 `.env`（且 `.gitignore`），不要写进 yaml 提交。

# 2. 它解决什么

```mermaid
flowchart LR
  subgraph host[宿主机]
    app[本机 IDE 里的应用] -->|localhost:3306| p1((3306))
    app -->|localhost:6379| p2((6379))
  end
  subgraph net["Compose 默认网络（项目名_default）"]
    mysql[mysql 服务]
    redis[redis 服务]
    api["api 服务（可选）"] -->|mysql:3306| mysql
    api -->|redis:6379| redis
  end
  p1 --> mysql
  p2 --> redis
  mysql --- vol[(mysql-data 卷)]
```

- 服务名：同一 Compose 网络里，别的容器可以用 `mysql`、`redis` 当主机名连**容器内端口**。  
- 顺序：短写法 `depends_on: [mysql]` 只保证「进程起了」，不保证 MySQL 已经 ready。配合健康检查的 `condition: service_healthy` 写法见下一篇；应用自身仍应重试连接。
- 本机同时开两套：改项目名或 compose 项目名，避免容器重名。

# 3. 本目录停在哪

不写：生产编排、K8s 对照。健康检查与自建镜像在下一篇。能 `up` 起 MySQL + Redis、应用连得上，就够接中间件专栏。

Spring 工程里如何挂这套文件、profile 怎么切，见 [[03-后端开发/00-索引|03-后端开发]]。

# 4. 常见坑

- 旧命令 `docker-compose`（带横杠）和插件 `docker compose` 混用，版本不一致。新安装用后者。
- `down -v` 会删卷：数据没了。日常 `down` 即可。
- 应用仍连 `localhost`，却跑在另一容器里：容器内 localhost 是自己，应连服务名 `mysql`。

# 小结

- Compose 是多容器的声明文件，不是另一套虚拟机。
- 同文件内用服务名互联；对宿主机仍看 `ports`。
- `down` 默认保留卷；密钥走 `.env`。

下一篇：[[05-Dockerfile与多阶段构建]]  
返回：[[06-系统与部署/00-索引|06-系统与部署]]
