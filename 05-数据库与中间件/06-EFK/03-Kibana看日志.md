> 上一篇：[[02-Filebeat采集]]  
> Kibana 用来确认日志进了 ES，并按时间、服务、traceId 把一条请求捞出来。

# 1. Discover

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

# 2. 先确认数据进来了

「Kibana 里看不到日志」不一定是 Kibana 的事。按顺序排：

| 检查 | 方法 | 不对时 |
|------|------|--------|
| ES 里有没有数据 | Dev Tools：`GET _cat/indices/*filebeat*?v` 或 `GET _data_stream` | 回上一篇查 Filebeat |
| Data View 对不对 | Stack Management → Data Views，模式能匹配到索引 | 改模式，例如 `filebeat-*` |
| 时间字段 | Data View 里时间字段是 `@timestamp` | 重建 Data View |
| 时间范围 | 右上角改成「最近 24 小时」再看 | 时区或时间解析错位 |
| 权限 | 当前用户有没有该索引的 `read` | 给角色加索引权限 |

ES 里有数据、Kibana 里没有，十有八九是 Data View 或时间范围。

# 3. 排障顺序

```text
告警或用户报错
  → 拿 traceId
  → Kibana 滤该 id
  → 看这条请求经过的服务与错误行
  → 需要时再回 MySQL / 代码
```

EFK 替代不了指标和链路：QPS、堆、跨服务跨度仍是 Prometheus / SkyWalking。Kibana 只回答「当时打了什么字」。

# 4. 别当运营报表

日志索引很大，在 Discover 里做复杂可视化会拖 ES。看板用采样或专门的指标栈。保留期限要设，否则磁盘先于功能爆掉。

在 Stack Management → Index Lifecycle Policies 里改 data stream 用的策略。日志常见设法：

```text
hot：写入中，单个后备索引到 50GB 或 30 天就滚动
delete：滚动后 14～30 天删除（按合规要求定）
```

磁盘涨到 85% / 90% / 95% 的后果（不再分配、迁移分片、索引只读）在 ES 章讲过，日志集群最常撞上的就是这个。

# 5. 常见坑

- Data View 的时间字段不是 `@timestamp`：图是空的或时间轴乱。
- 浏览器时区与文档时区拧着：以为日志在「未来」被滤掉。
- 生产 Kibana 对公网裸放：日志里有 token 和手机号。
- 时间范围选「最近 7 天」再全文搜：扫遍所有索引，查询超时。先缩时间，再加条件。
- 在 KQL 里对 `text` 字段写精确值、对 `keyword` 字段写半截词：一边搜不到。
- 日志写入报 `FORBIDDEN/12/index read-only`：磁盘触发 flood stage，先删旧索引再看 ILM。

# 小结

- 先在 Dev Tools 确认 ES 有数据，再查 Data View 与时间范围。
- Discover + KQL 按 service、level、traceId 过滤，用「周围文档」看上下文。
- 用 traceId 串请求；EFK 不替代指标与链路。
- ILM 管滚动与删除；Kibana 要鉴权。

下一篇：[[../07-Nacos/00-总览]]  
返回：[[../00-总览/00-索引]]
