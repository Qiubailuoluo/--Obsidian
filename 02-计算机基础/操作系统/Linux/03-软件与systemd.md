> 上一篇：[[02-进程端口与日志]]  
> 包管理器装系统级软件；中间件更常见的是容器。systemd 管「开机起不起、挂了拉不拉」。

# 1. 两种安装方式

| 方式 | 适合 |
|------|------|
| `apt` / `dnf` / `yum` | sshd、nginx、日常工具 |
| Docker 镜像 | MySQL、Redis、ES、Nacos（版本好钉死） |
| 官方 tar 解压到 `/opt` | 偶发，要自己写服务文件 |

本机 Windows 用 Docker Desktop 起中间件；Linux 服务器同样可以用 Docker。不是「上了 Linux 就必须 yum 装 MySQL 8」。

# 2. systemd 直觉

```bash
systemctl status ssh
systemctl start ssh
systemctl enable ssh    # 开机自启
journalctl -u ssh -f
```

一个服务（unit）在 systemd 眼里有两套状态：**会不会开机自启**（enabled / disabled），和**现在在不在跑**（active / inactive / failed）。两者互不影响，`enable` 不等于已经启动。

```mermaid
stateDiagram-v2
  [*] --> inactive
  inactive --> activating: systemctl start
  activating --> active: ExecStart 成功
  activating --> failed: 启动失败
  active --> deactivating: systemctl stop
  deactivating --> inactive
  active --> failed: 进程异常退出
  failed --> activating: Restart=on-failure 自动重启
  failed --> inactive: systemctl reset-failed
```

`systemctl status` 第三行 `Active:` 就是这张图里的当前状态。`failed` 时往下看最后几行日志，或 `journalctl -u 服务名 -n 50`。

自己编译的二进制要写一个 `.service`：User、ExecStart、Restart=on-failure。写错 WorkingDirectory 或权限，status 会告诉你。

```ini
# /etc/systemd/system/myapp.service
[Unit]
Description=My App
After=network-online.target

[Service]
User=app
WorkingDirectory=/opt/myapp
ExecStart=/opt/myapp/bin/myapp
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

改完 unit 文件要 `systemctl daemon-reload`，再 `systemctl enable --now myapp`（启用并立即启动）。

容器方案里，重启策略在 Docker / Compose 的 `restart:` 上，不一定再包一层 systemd（也可以 systemd 去 `docker compose up -d`）。选一种主路径，避免双重拉起。

# 3. 常见坑

- `enable` 了但 `start` 失败：先 status，不要反复 enable。  
- 发行版包里的 MySQL 和容器 MySQL 抢 3306。  
- 时区、语言包没装，日志时间对不上。  
- 改了 `.service` 没 `daemon-reload`：systemd 还在用旧配置。  
- 进程反复崩溃被 `Restart` 拉起，短时间超过次数上限后停在 `failed`：先修原因，再 `reset-failed`。

# 小结

- 系统工具用包管理器；中间件优先容器钉版本。  
- `systemctl` / `journalctl` 管服务生命周期；enabled 管开机，active 管现在。  
- 不要两套监督同时拉同一个端口。

下一篇：[[04-远程SSH与防火墙#远程SSH|远程SSH]]  
返回：[[02-计算机基础/操作系统/Linux/00-索引|Linux]]
