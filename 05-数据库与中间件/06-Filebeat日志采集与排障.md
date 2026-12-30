# 本章地图

日志管道：Filebeat → Elasticsearch → Kibana（只管 Logs）。

| 顺序 | 笔记 |
|------|------|
| 1 | [[#三件套分工\|三件套分工]] |
| 2 | [[#Filebeat采集\|Filebeat采集]] |
| 3 | [[#Kibana看日志\|Kibana看日志]] |

# 三件套分工

> 你装的是 Elasticsearch + Filebeat + Kibana，这是 EFK，不是 ELK，也没有叫 EFL 的栈。

## 1. 名字先定死

| 缩写      | 组件                                    | 本专栏                |
| ------- | ------------------------------------- | ------------------ |
| **EFK** | Elasticsearch + **Filebeat** + Kibana | 采用。你本机 9.1.2 就是这一套 |
| **ELK** | Elasticsearch + **Logstash** + Kibana | 未装 Logstash 就不要这么叫 |


Filebeat 是轻量采集器：盯日志文件，把行发给 ES。Logstash 更重，做复杂解析、多路转换。多数应用日志 **Filebeat 直写 ES 够用**。解析实在复杂再加 Logstash，不必一上来三件套再塞第四件。

Kibana 是看和管：Discover 查日志、管 index pattern / Data View，不是采集器。

```mermaid
flowchart LR
  app[应用写日志文件] --> fb[Filebeat]
  fb --> es[Elasticsearch]
  es --> kb[Kibana]
```

指标（Prometheus）和链路（SkyWalking）不是 EFK。本栈只管 **Logs**。

## 2. 和「业务检索」共用 ES

同一套 ES 进程可以既有 `product` 索引，也有 `app-logs-*`。必须：

- 日志索引单独命名、单独 mapping（时间、level、traceId、message）。
- 日志要有保留期限，不能按商品索引那种「长期真相」来留。
- 开发环境可关安全；生产必须认证，日志里还有用户与令牌。

版本三件套对齐，当前锚点 **9.1.2**。不要 ES 9、Kibana 7 混装。

## 3. Elastic Agent、Fleet 与 OpenTelemetry

Filebeat 不是唯一的采集方式。Elastic 官方现在主推的是 **Elastic Agent**：一个代理进程统一采日志、指标、安全数据，由 Kibana 里的 **Fleet** 集中下发配置、升级版本，不用每台机器手改 `filebeat.yml`。机器多、要统一管理时值得换；本机一两个应用，Filebeat 一个配置文件更直观，本专栏仍以它为主。

另一条线是 **OpenTelemetry（OTel）**：厂商中立的日志 / 指标 / 链路标准。应用用 OTel SDK 或 OTel Collector 采集，可以发给 ES，也可以发给别的后端，换存储不用改应用。Elastic 自己也发布了基于 OTel Collector 的发行版（EDOT）。新项目如果日志、指标、链路都要做，优先考虑 OTel 统一出口；只做日志，Filebeat 足够。

```text
只采日志、机器少           → Filebeat（本专栏）
机器多、要集中管理           → Elastic Agent + Fleet
日志 + 指标 + 链路、不想绑厂商 → OpenTelemetry Collector
```

## 4. 本专栏写什么、本机路径写在哪

这里写分工与机制。某台机器的安装目录、某个项目的 `logs/*.log` 路径只在本机记，换电脑就改，不进本专栏正文。

## 5. 常见坑

- 口头 ELK、手里 Filebeat：别人按 Logstash 端口帮你排障，对不上。
- Filebeat 和 ES 大版本不一致：协议或索引模板失败。
- 只起了 Kibana 没起 ES：5601 打不开或一直连不上 9200。

## 小结

- EFK = ES + Filebeat + Kibana；ELK 的中间是 Logstash。
- Filebeat 采文件，ES 存，Kibana 看；机器多换 Elastic Agent + Fleet，全观测考虑 OTel。
- 日志索引与业务检索索引分开；具体磁盘路径不写进专栏。

# Filebeat采集

> Filebeat 只做一件事：把日志文件里的新行可靠地送到 Elasticsearch。

## 1. 它采的是文件，不是控制台

应用把日志打到 stdout，Filebeat 默认看不见。必须落盘（按日切割的 `*.log`），Filebeat 用 prospector / input 去跟文件、记 offset，进程重启不会从第一行再灌一遍。

采集单元是**行**（或多行合并后的一条，例如 Java 堆栈）。一行过长、或堆栈没配多行，Kibana 里会碎成很多条，trace 对不上。

```mermaid
flowchart LR
  f[app.log 新增行] --> h[harvester 逐行读]
  h --> m[多行合并 / JSON 解析]
  m --> q[内存队列]
  q --> out[发往 ES]
  out -->|ES 确认| reg[registry 记下偏移]
```

偏移只在 ES 确认收到后才前进。所以 ES 挂了，Filebeat 会停在原处重试，ES 恢复后接着补；代价是可能有少量重复，不会静默丢。

## 2. 最小配置

9.x 用 `filestream` 输入（旧的 `log` 输入已弃用）：

```yaml
filebeat.inputs:
  - type: filestream
    id: order-service          # 每个 filestream 必须有唯一 id，偏移按它记
    paths:
      - /var/log/order-service/*.log
    parsers:
      # 应用直接打 JSON 日志时用这一段，字段自动展开
      - ndjson:
          target: ""
          add_error_key: true
      # 纯文本日志 + Java 堆栈：以日期开头的才是新一条
      # - multiline:
      #     type: pattern
      #     pattern: '^\d{4}-\d{2}-\d{2}'
      #     negate: true
      #     match: after
    fields:
      service: order-service
    fields_under_root: true

output.elasticsearch:
  hosts: ["https://127.0.0.1:9200"]
  username: "${ES_USER}"
  password: "${ES_PASSWORD}"
  # 自签证书：指定 CA，不要关校验
  ssl.certificate_authorities: ["/etc/filebeat/certs/ca.crt"]
```

口令通过环境变量或 Filebeat keystore 注入，不写进配置文件。应用侧能输出 JSON（例如 ECS 格式的 logback / log4j2 编码器）就优先 JSON：level、traceId 天然是字段，不用在 Filebeat 里写正则拆。

## 3. 送到哪

最小路径：Filebeat → Elasticsearch。默认写入名为 `filebeat-<版本>` 的 **data stream**，背后由 ILM 按大小 / 时间滚动出新的隐藏索引，并按策略删旧的。自己指定名字时也建议用 data stream，而不是手工按日建索引。

本专栏不走 Kafka 中转。量大到 ES 写入跟不上、或要同一份日志喂多个系统时，才在中间加 Kafka 缓冲。

启动顺序：先 ES，再应用（确保在写文件），再 Filebeat。Kibana 可在 ES 起来之后任何时候开。

## 4. 要带上的字段

除了原文 `message`，尽量有：

- `@timestamp`
- `level`
- `service` / 应用名
- `traceId`（和网关、业务日志约定同一字段）

没有 traceId，EFK 只能全文搜，跨请求对不上。这是日志格式的问题，不是 Kibana 的问题。

## 5. 验证与排障

```bash
filebeat test config -c /etc/filebeat/filebeat.yml   # 配置语法
filebeat test output -c /etc/filebeat/filebeat.yml   # 能不能连上 ES、证书对不对
journalctl -u filebeat -n 100 --no-pager             # 运行日志
```

```text
Kibana 里没数据
  → test output 通吗（连接、证书、口令）
  → Filebeat 日志里有没有 harvester started，路径匹配到文件了吗
  → 文件有新行吗（新文件从头读；采过的文件按 registry 偏移续读，没新行就没新数据）
  → ES 里 data stream 存在吗：GET _data_stream/filebeat-*
  → Kibana Data View 和时间范围对吗（下一篇）
```

想让某个文件从头重新采：停 Filebeat，删掉 registry 目录里对应记录（或整个 registry，会全部重采），再启动。生产慎用，会产生重复文档。

## 6. 常见坑

- 路径写死成某台电脑的项目目录，换环境就静默无数据。
- 权限：进程读不了日志目录。
- 同一文件被两个 Filebeat 采：重复文档。
- 只看控制台有日志、磁盘上没有 file appender。
- 两个 `filestream` 用了同一个 `id`，或 `id` 改过：偏移对不上，整份文件被重采。
- ES 证书校验失败就设 `ssl.verification_mode: none`：先这样能通，但等于把口令明文交给中间人。
- 多行规则写反（`negate` / `match`）：每行堆栈各自成一条，或整份文件粘成一条。

## 小结

- Filebeat 跟文件、记偏移，不跟控制台。
- 先 ES 后采集；默认写 data stream，由 ILM 滚动和删除。
- `filestream` 必须有唯一 id；JSON 日志优先，文本日志配多行。
- `test config` / `test output` 两条命令先跑通。
- 日志里要有 level 与 traceId，后面才查得动。

# Kibana看日志

> Kibana 用来确认日志进了 ES，并按时间、服务、traceId 把一条请求捞出来。

## 1. Discover

Data View（或 Index Pattern）对准日志索引，例如 `app-logs*`。时间字段用 `@timestamp`。时间范围选错是「没数据」的第一原因。

先过滤 `service` 和 `level`，再全文搜 `message` 或 `traceId`。不要一上来对所有字段 `*`。

搜索栏默认是 **KQL**，几种够用的写法：

```text
service : "order-service" and level : "ERROR"
traceId : "a1b2c3d4"
message : "timeout" and not service : "gateway"
http.response.status_code >= 500
```

KQL 对 `keyword` 字段是精确匹配，对 `text` 字段是分词匹配，和 ES 章 `term` / `match` 的区别同一回事。

几个提高效率的操作：

- 左侧字段列表点「+」把 `service`、`level`、`traceId`、`message` 加成列，表格就是一行一条日志。
- 某条日志展开后，点「查看周围文档」（surrounding documents）看它前后的日志，排查异常上下文最常用。
- 查询存成 Saved Search，同事打开链接看到的是同一条件、同一时间范围。

新版本 Kibana 还提供 Logs Explorer / ES|QL 查询，ES|QL 用管道写法做过滤和聚合（`FROM logs-* | WHERE level == "ERROR" | STATS count() BY service`），适合临时统计；日常翻日志 Discover + KQL 足够。

## 2. 先确认数据进来了

「Kibana 里看不到日志」不一定是 Kibana 的事。按顺序排：

| 检查 | 方法 | 不对时 |
|------|------|--------|
| ES 里有没有数据 | Dev Tools：`GET _cat/indices/*filebeat*?v` 或 `GET _data_stream` | 回上一篇查 Filebeat |
| Data View 对不对 | Stack Management → Data Views，模式能匹配到索引 | 改模式，例如 `filebeat-*` |
| 时间字段 | Data View 里时间字段是 `@timestamp` | 重建 Data View |
| 时间范围 | 右上角改成「最近 24 小时」再看 | 时区或时间解析错位 |
| 权限 | 当前用户有没有该索引的 `read` | 给角色加索引权限 |

ES 里有数据、Kibana 里没有，十有八九是 Data View 或时间范围。

## 3. 排障顺序

```text
告警或用户报错
  → 拿 traceId
  → Kibana 滤该 id
  → 看这条请求经过的服务与错误行
  → 需要时再回 MySQL / 代码
```

EFK 替代不了指标和链路：QPS、堆、跨服务跨度仍是 Prometheus / SkyWalking。Kibana 只回答「当时打了什么字」。

## 4. 别当运营报表

日志索引很大，在 Discover 里做复杂可视化会拖 ES。看板用采样或专门的指标栈。保留期限要设，否则磁盘先于功能爆掉。

在 Stack Management → Index Lifecycle Policies 里改 data stream 用的策略。日志常见设法：

```text
hot：写入中，单个后备索引到 50GB 或 30 天就滚动
delete：滚动后 14～30 天删除（按合规要求定）
```

磁盘涨到 85% / 90% / 95% 的后果（不再分配、迁移分片、索引只读）在 ES 章讲过，日志集群最常撞上的就是这个。

## 5. 常见坑

- Data View 的时间字段不是 `@timestamp`：图是空的或时间轴乱。
- 浏览器时区与文档时区拧着：以为日志在「未来」被滤掉。
- 生产 Kibana 对公网裸放：日志里有 token 和手机号。
- 时间范围选「最近 7 天」再全文搜：扫遍所有索引，查询超时。先缩时间，再加条件。
- 在 KQL 里对 `text` 字段写精确值、对 `keyword` 字段写半截词：一边搜不到。
- 日志写入报 `FORBIDDEN/12/index read-only`：磁盘触发 flood stage，先删旧索引再看 ILM。

## 小结

- 先在 Dev Tools 确认 ES 有数据，再查 Data View 与时间范围。
- Discover + KQL 按 service、level、traceId 过滤，用「周围文档」看上下文。
- 用 traceId 串请求；EFK 不替代指标与链路。
- ILM 管滚动与删除；Kibana 要鉴权。

返回：[[05-数据库与中间件/00-索引|索引]]
