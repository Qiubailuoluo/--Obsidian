> 上一篇：[[06-接MinIO|04-接MinIO]]  
> 原理 → 中间件 `05-Elasticsearch`。本篇只写接到 Boot。

# 1. 定位

全文检索、搜索列表。  
Boot 3 常用 **`spring-boot-starter-data-elasticsearch`**：自动配客户端；业务侧还要：**文档模型**、`ElasticsearchOperations` / Repository、在 Service 里 index/search。也可只用官方 Java API Client，本篇以 Spring Data 为主。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-boot-starter-data-elasticsearch` |
| 配置 | `spring.elasticsearch.uris`；有账号则配用户名密码（环境变量） |
| 模型 | `@Document` 索引文档类 |
| 访问 | `ElasticsearchOperations` 或 `ElasticsearchRepository` |
| Service | 写库后同步/异步写 ES；按关键字查 |

# 3. 依赖

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-data-elasticsearch</artifactId>
</dependency>
```

版本跟 Boot 父 POM；**ES 服务端大版本**要与客户端兼容（以官方兼容矩阵为准）。

# 4. yaml

```yaml
spring:
  elasticsearch:
    uris: ${ES_URIS:http://127.0.0.1:9200}
    username: ${ES_USER:}
    password: ${ES_PASSWORD:}
```

无安全插件时可留空用户名密码。生产账号走环境变量。

# 5. 文档模型

```java
package com.example.demo.search;

import org.springframework.data.annotation.Id;
import org.springframework.data.elasticsearch.annotations.Document;
import org.springframework.data.elasticsearch.annotations.Field;
import org.springframework.data.elasticsearch.annotations.FieldType;

@Document(indexName = "demo_user")
public class UserDocument {

    @Id
    private String id;

    @Field(type = FieldType.Text)
    private String name;

    @Field(type = FieldType.Keyword)
    private String email;

    // getter / setter
    public String getId() { return id; }
    public void setId(String id) { this.id = id; }
    public String getName() { return name; }
    public void setName(String name) { this.name = name; }
    public String getEmail() { return email; }
    public void setEmail(String email) { this.email = email; }
}
```

中文分词需在 ES 侧装分析器并在 `@Field` 指定 `analyzer`——细节回中间件；本篇先英文/简单 Text 跑通。

# 6. Repository（可选）

```java
package com.example.demo.search;

import org.springframework.data.elasticsearch.repository.ElasticsearchRepository;

import java.util.List;

public interface UserSearchRepository extends ElasticsearchRepository<UserDocument, String> {

    List<UserDocument> findByNameContaining(String keyword);
}
```

启动类所在包能扫到该接口即可（与 Spring Data 其它 Repository 相同）。若与 JPA 共存，注意不要扫混包，或按文档区分。

# 7. Service

```java
package com.example.demo.service;

import com.example.demo.search.UserDocument;
import com.example.demo.search.UserSearchRepository;
import org.springframework.data.elasticsearch.client.elc.NativeQuery;
import org.springframework.data.elasticsearch.core.ElasticsearchOperations;
import org.springframework.data.elasticsearch.core.SearchHit;
import org.springframework.data.elasticsearch.core.query.Query;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class UserSearchService {

    private final UserSearchRepository repository;
    private final ElasticsearchOperations operations;

    public UserSearchService(UserSearchRepository repository,
                             ElasticsearchOperations operations) {
        this.repository = repository;
        this.operations = operations;
    }

    /** DB 保存成功后调用：写入 / 更新索引 */
    public void index(Long userId, String name, String email) {
        UserDocument doc = new UserDocument();
        doc.setId(String.valueOf(userId));
        doc.setName(name);
        doc.setEmail(email);
        repository.save(doc);
    }

    public void deleteIndex(Long userId) {
        repository.deleteById(String.valueOf(userId));
    }

    public List<UserDocument> searchByName(String keyword) {
        return repository.findByNameContaining(keyword);
    }

    /** 需要复杂查询时用 Operations（API 随 Data ES 版本略有差异） */
    public List<UserDocument> searchByNameNative(String keyword) {
        Query query = NativeQuery.builder()
                .withQuery(q -> q.match(m -> m.field("name").query(keyword)))
                .build();
        return operations.search(query, UserDocument.class)
                .getSearchHits()
                .stream()
                .map(SearchHit::getContent)
                .toList();
    }
}
```

与 MySQL 的节奏：先落库再 `index`；删除用户时 `deleteIndex`。高并发可用 MQ 异步建索引（见 [[05-接RabbitMQ|03-接RabbitMQ]]）。

# 8. 流程

```text
yaml → Elasticsearch 客户端（自动）
     → @Document 模型 + Repository / Operations
     → Service.index / search
     →（可选）业务保存后同步或发 MQ 再建索引
```

# 9. 验证

1. 起 ES，应用启动无连接错误。  
2. `index` 一条后，`searchByName` 能命中；或用 Kibana/curl 看索引 `demo_user`。  
3. 删索引后再搜不到。  
4. 停 ES：写入/查询失败策略明确（降级或报错），不静默空列表装成功。  
5. 账号密码不进仓库。

# 10. 排障

| 现象 | 先查 |
|------|------|
| 连不上 | uris、端口（9200）、安全是否开启却未配账号 |
| 版本不兼容 | Boot / spring-data-elasticsearch / ES 服务端矩阵 |
| 搜不到 | 是否已 `save`；字段名；分词；索引名是否一致 |
| 与 JPA 冲突 | Repository 扫描包、排除自动配置 |

# 11. 小结（对接夹）

| 篇 | 至少补齐 |
|----|----------|
| MySQL / Redis / MQ / MinIO / ES | 依赖 + yaml +（常要）Config/模型 + Service |
| 主线 | 至少打通 [[03-分层调用与接MySQL#接MySQL\|接MySQL]]；其余按需 |
| 竖切 | [[03-后端开发/00-索引\|03-后端开发]] |

下一篇：[[08-可观测性|05-可观测性]]  
返回：[[01-起步与配置|01-起步与配置]]
