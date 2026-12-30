> 上一篇：[[01-三件套分工]]  
> Filebeat 只做一件事：把日志文件里的新行可靠地送到 Elasticsearch。

# 1. 它采的是文件，不是控制台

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

# 2. 最小配置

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

# 3. 送到哪

最小路径：Filebeat → Elasticsearch。默认写入名为 `filebeat-<版本>` 的 **data stream**，背后由 ILM 按大小 / 时间滚动出新的隐藏索引，并按策略删旧的。自己指定名字时也建议用 data stream，而不是手工按日建索引。

本专栏不走 Kafka 中转。量大到 ES 写入跟不上、或要同一份日志喂多个系统时，才在中间加 Kafka 缓冲。

启动顺序：先 ES，再应用（确保在写文件），再 Filebeat。Kibana 可在 ES 起来之后任何时候开。

# 4. 要带上的字段

除了原文 `message`，尽量有：

- `@timestamp`
- `level`
- `service` / 应用名
- `traceId`（和网关、业务日志约定同一字段）

没有 traceId，EFK 只能全文搜，跨请求对不上。这是日志格式的问题，不是 Kibana 的问题。

# 5. 验证与排障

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

# 6. 常见坑

- 路径写死成某台电脑的项目目录，换环境就静默无数据。
- 权限：进程读不了日志目录。
- 同一文件被两个 Filebeat 采：重复文档。
- 只看控制台有日志、磁盘上没有 file appender。
- 两个 `filestream` 用了同一个 `id`，或 `id` 改过：偏移对不上，整份文件被重采。
- ES 证书校验失败就设 `ssl.verification_mode: none`：先这样能通，但等于把口令明文交给中间人。
- 多行规则写反（`negate` / `match`）：每行堆栈各自成一条，或整份文件粘成一条。

# 小结

- Filebeat 跟文件、记偏移，不跟控制台。
- 先 ES 后采集；默认写 data stream，由 ILM 滚动和删除。
- `filestream` 必须有唯一 id；JSON 日志优先，文本日志配多行。
- `test config` / `test output` 两条命令先跑通。
- 日志里要有 level 与 traceId，后面才查得动。

下一篇：[[03-Kibana看日志]]  
返回：[[../00-总览/00-索引]]
