# 安装与和 Docker 关系

# 1. WSL 解决什么

Windows 要跑 Linux 容器镜像，需要 Linux 内核环境。  
**WSL2** 提供轻量虚拟机式的 Linux；Docker Desktop 在 Windows 上通常就架在它上面。

```text
Windows → WSL2（Linux）→ Docker Engine → mysql/redis 等容器
```

# 2. 安装（概要）

管理员 PowerShell：

```powershell
wsl --install
```

重启后按提示装发行版（常见 Ubuntu）。检查：

```powershell
wsl -l -v
```

`VERSION` 应为 **2**。若是 1：

```powershell
wsl --set-default-version 2
wsl --set-version Ubuntu 2
```

进发行版：开始菜单点 Ubuntu，或 `wsl`。

# 3. 和 Docker Desktop

1. 安装 [Docker Desktop](https://www.docker.com/products/docker-desktop/)  
2. Settings → 确认使用 **WSL2** 引擎  
3. Resources → WSL integration：勾选要用的发行版  
4. 本机 PowerShell：`docker run hello-world` 能通  

中间件 `docker run` 用法见 [[06-系统与部署/00-索引|06-系统与部署]]；原理回 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。

# 4. 和 VMware 的对照

| | WSL2 | VMware Workstation |
|--|------|---------------------|
| 用途 | 开发、Docker、轻量 Linux 命令 | 完整虚拟机（另装桌面、另做实验机） |
| 资源 | 相对轻 | 更重、更「整台电脑」 |
| 注意 | 与部分虚拟化功能可能冲突 | 与 WSL2/Hyper-V 同时开时可能要调虚拟化设置 |

日常开发优先 **WSL2 + Docker**；需要完整客户机桌面或隔离实验再用 VMware。两者抢 CPU 虚拟化时，以当前任务只开一套为主。

# 5. 常见坑

- `wsl -l -v` 仍是 1：未切到 WSL2，Docker 会怪  
- BIOS 未开虚拟化：安装失败或极慢  
- 磁盘占满：WSL 虚拟盘会涨，定期在发行版里清理  
- 路径：Windows 的 `C:\` 在 WSL 里是 `/mnt/c/...`，权限与换行和 Linux 原生盘不同，项目尽量放 WSL 家目录  

# 6. 小结

- 本机 Linux 环境用 WSL2；云服务器仍是另一台机器  
- Docker Desktop 依赖 WSL2；先 `wsl -l -v` 再排 Docker 故障  
- VMware 作整机虚拟化对照，不替代 WSL 开发流  

返回：[[06-系统与部署/00-索引|06-系统与部署]]
