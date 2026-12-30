# 远程SSH

> 远程登录走的是 **SSH 协议**。Windows 上的 MobaXterm、FinalShell、Xshell、终端里的 `ssh` 都是客户端，用法见 [[06-系统与部署/00-索引|06-系统与部署]]。

## 1. SSH 在干什么

本机到云端 Linux 要一条加密通道：认证 + 之后的终端。默认端口 **22**。

```mermaid
flowchart LR
  win[Windows客户端] --> ssh[SSH_22]
  ssh --> linux[sshd]
```

认证优先**密钥**：本机私钥、服务器 `~/.ssh/authorized_keys` 放公钥。密码登录能开，但不要当生产唯一手段；禁止 root 密码对公网直连。

## 2. 连上之前：网络与安全组

- 云控制台**安全组**放行 22（来源尽量收紧到你的 IP）  
- 服务器本机防火墙也要放行（见 [[#防火墙与端口放行|防火墙与端口放行]]）  
- 填的是云主机**公网 IP**，不是 `127.0.0.1`（那是 Windows 自己）  

客户端里保存会话：地址、端口、用户、密钥路径；不要把口令明文写进会分享出去的会话文件。

跳板机：先 SSH 到跳板，再进内网机器；客户端「隧道 / 跳转」是同一件事的图形化。  
数据库端口也可用 SSH 隧道给本机 Navicat 用（见工具链「数据与 API 客户端」）。

## 3. 连上之后先核对

- `hostname`、`whoami`、是否 sudo  
- 磁盘 `df -h`  
- 时间 `date`（日志、证书、预签名都相关）  

之后的目录权限、进程端口、systemd 见本专栏前三篇，与用哪家客户端无关。

## 4. 常见坑

- 安全组拦 22 → 客户端显示超时，不像密码错误  
- 私钥权限过松 → 客户端拒用  
- 服务器已禁密码仍狂试密码 → 日志刷失败，应改密钥并收紧  
- 只开了客户端、没装/没起 `sshd` → 连不上  

## 小结

- SSH 是协议；MobaXterm / FinalShell 等是客户端  
- 密钥 + 安全组 + 本机防火墙一起看  
- 传文件、会话怎么点 → 工具链「远程连接」；发版剧本 → 工具链「发布流程」  

# 防火墙与端口放行

> 放行端口是在「谁可以从哪张网卡访问这个进程」。云安全组和本机 firewall 常常要开两层。

## 1. 三道门

```mermaid
flowchart LR
  client[外部客户端] --> sg{"① 云安全组<br/>放行了端口和来源 IP?"}
  sg -->|否| drop1[超时]
  sg -->|是| fw{"② 主机防火墙<br/>ufw / firewalld → nftables"}
  fw -->|否| drop2[超时或拒绝]
  fw -->|是| listen{"③ 进程监听<br/>0.0.0.0 还是 127.0.0.1?"}
  listen -->|127.0.0.1 / 没进程| refused[Connection refused]
  listen -->|0.0.0.0| ok[连上]
```

表现能帮你判断卡在哪：**超时**多半是前两道门把包丢了；**Connection refused** 说明包到了机器，但端口上没人听或只听本机。

只开了安全组、机器 firewall 仍 DROP，表现同样是超时。只监听 127.0.0.1，安全组开了也没用。

## 2. 中间件端口怎么想

| 端口 | 典型 | 对公网 |
|------|------|--------|
| 22 | SSH | 仅管理 IP，或走跳板 |
| 3306 / 6379 / 5672 | MySQL / Redis / RabbitMQ | 默认否，走内网或 SSH 隧道 |
| 9200 | ES | 默认否 |
| 80 / 443 | HTTP(S) | 才考虑对公网（前面还有 Nginx / 网关） |

开发图省事把 3306 映射到 `0.0.0.0` 并在安全组 `0.0.0.0/0` 放行，等于把数据库交给全网扫。本机 Docker 映射到 Windows 的 3306 只给自己用，不要照抄到云主机。

需要临时从家里连库：SSH 本地转发，而不是开公网 3306。

## 3. 本机防火墙

先认清层次：现在内核里真正干活的是 **nftables**。`ufw`（Ubuntu）、`firewalld`（RHEL 家族）都是前端；Ubuntu 22.04 起的 `iptables` 命令默认也是 `iptables-nft`，写进去的规则落在 nftables 里。所以 `nft list ruleset` 能看到所有前端写下的最终规则。

```bash
sudo ufw status verbose          # Ubuntu：先看开没开、默认策略
sudo ufw allow from 203.0.113.10 to any port 22 proto tcp
sudo ufw enable

sudo firewall-cmd --list-all     # Rocky / Alma
sudo nft list ruleset | less     # 最终规则，排障用
```

同一台机器只用一个前端。ufw 和 firewalld 同时开，或手写 iptables 规则又开 ufw，规则互相覆盖，很难排。

改完用[[02-进程端口与日志|进程端口与日志]]里的 `ss` 和另一台机器 `telnet IP PORT`（或 `Test-NetConnection`）验证，不要只看「规则添加成功」。

## 4. Docker 端口映射会绕过 ufw

这是云主机上最常见的「以为挡住了其实没挡」：

```bash
sudo ufw default deny incoming
docker run -d -p 6379:6379 redis:8   # ufw 里没放 6379
```

公网照样能连上 6379。原因：`-p` 发布端口时，Docker 自己往 nat 表写 DNAT 规则，把流量转发进容器。转发的包走 FORWARD 链，不经过 ufw 管的 INPUT 链，ufw 的规则对它不起作用。

处理办法，按推荐顺序：

- **只绑本机**：`-p 127.0.0.1:6379:6379`，Compose 里写 `"127.0.0.1:6379:6379"`。应用和中间件在同一台机器时这就够了；要远程，用 SSH 隧道。
- **不发布端口**：同一个 Compose 网络里的容器用服务名互访，根本不需要 `-p`。
- 一定要对外：在 Docker 预留的 `DOCKER-USER` 链里写过滤规则（Docker 不会覆盖它），或用 `ufw-docker` 一类工具把 ufw 和 Docker 接起来。
- 最后再靠云安全组兜底：它在机器外面，Docker 绕不过去。

## 5. 常见坑

- 安全组和 firewall 放了，进程没起来。  
- IPv6 监听了、规则只写了 IPv4，或反过来。  
- 放行了 9200 却没做 ES 认证：日志检索变成公开搜索引擎。  
- `ufw` 显示只开了 22，`docker run -p 3306:3306` 的数据库却在公网可达：见第 4 节。  
- 远程开 `ufw enable` 前没放行 22：当场把自己锁在门外，只能去云控制台的 VNC 救。

## 小结

- 安全组、本机防火墙、监听地址三道一起看；超时看前两道，refused 看第三道。  
- ufw / firewalld 都是 nftables 的前端，一台机器只用一个。  
- Docker `-p` 绕过 ufw：中间件端口绑 `127.0.0.1`，安全组兜底。  
- 数据类端口默认内网；SSH 收紧来源 IP。  
- 远程排障用隧道，不把数据库端口对公网打开当捷径。

本专栏正文到此。中间件见 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。  

返回：[[02-计算机基础/操作系统/Linux/00-索引|索引]]
