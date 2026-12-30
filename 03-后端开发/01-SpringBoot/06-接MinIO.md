> 上一篇：[[05-接RabbitMQ|03-接RabbitMQ]]  
> 原理 → 中间件 `04-MinIO`。本篇只写接到 Boot。

# 1. 定位

对象存储（头像、附件）。MinIO 兼容 S3 API。  
**没有**官方 `spring-boot-starter-minio` 当唯一标准；常见做法：引入 **MinIO Java SDK**（或 AWS S3 SDK）→ **`@ConfigurationProperties` + 客户端 Bean** → Service 封装上传/下载。不要在 Controller 里直接 new 客户端。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `io.minio:minio`（版本跟项目锁定） |
| 配置 | endpoint、bucket、accessKey、secretKey（后两者环境变量） |
| 配置类 | 属性类 + `MinioClient` `@Bean` |
| Service | put / get /（可选）预签名 URL |
| Controller | 收 `MultipartFile`，调 Service |

# 3. 依赖

```xml
<dependency>
  <groupId>io.minio</groupId>
  <artifactId>minio</artifactId>
  <version>用你们文档锁定的版本</version>
</dependency>
```

# 4. yaml

```yaml
app:
  minio:
    endpoint: ${MINIO_ENDPOINT:http://127.0.0.1:9000}
    bucket: ${MINIO_BUCKET:demo}
    access-key: ${MINIO_ACCESS_KEY}
    secret-key: ${MINIO_SECRET_KEY}
```

# 5. 配置类

```java
package com.example.demo.config;

import io.minio.MinioClient;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class MinioConfig {

    @Bean
    @ConfigurationProperties(prefix = "app.minio")
    public MinioProperties minioProperties() {
        return new MinioProperties();
    }

    @Bean
    public MinioClient minioClient(MinioProperties props) {
        return MinioClient.builder()
                .endpoint(props.getEndpoint())
                .credentials(props.getAccessKey(), props.getSecretKey())
                .build();
    }

    public static class MinioProperties {
        private String endpoint;
        private String bucket;
        private String accessKey;
        private String secretKey;
        // getter / setter
        public String getEndpoint() { return endpoint; }
        public void setEndpoint(String endpoint) { this.endpoint = endpoint; }
        public String getBucket() { return bucket; }
        public void setBucket(String bucket) { this.bucket = bucket; }
        public String getAccessKey() { return accessKey; }
        public void setAccessKey(String accessKey) { this.accessKey = accessKey; }
        public String getSecretKey() { return secretKey; }
        public void setSecretKey(String secretKey) { this.secretKey = secretKey; }
    }
}
```

Boot 3 若属性绑定报错，可在启动类加 `@EnableConfigurationProperties`，或把 `MinioProperties` 提成独立 `@Component` + `@ConfigurationProperties`。

# 6. Service

```java
package com.example.demo.service;

import com.example.demo.config.MinioConfig.MinioProperties;
import io.minio.BucketExistsArgs;
import io.minio.GetObjectArgs;
import io.minio.MakeBucketArgs;
import io.minio.MinioClient;
import io.minio.PutObjectArgs;
import io.minio.GetPresignedObjectUrlArgs;
import io.minio.http.Method;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.io.InputStream;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

@Service
public class ObjectStorageService {

    private final MinioClient minioClient;
    private final MinioProperties props;

    public ObjectStorageService(MinioClient minioClient, MinioProperties props) {
        this.minioClient = minioClient;
        this.props = props;
    }

    public String upload(MultipartFile file) throws Exception {
        ensureBucket();
        String objectKey = "upload/" + UUID.randomUUID() + "-" + file.getOriginalFilename();
        try (InputStream in = file.getInputStream()) {
            minioClient.putObject(PutObjectArgs.builder()
                    .bucket(props.getBucket())
                    .object(objectKey)
                    .stream(in, file.getSize(), -1)
                    .contentType(file.getContentType())
                    .build());
        }
        return objectKey;
    }

    public InputStream download(String objectKey) throws Exception {
        return minioClient.getObject(GetObjectArgs.builder()
                .bucket(props.getBucket())
                .object(objectKey)
                .build());
    }

    /** 浏览器直链下载/预览（有过期时间） */
    public String presignedGetUrl(String objectKey, int expireMinutes) throws Exception {
        return minioClient.getPresignedObjectUrl(GetPresignedObjectUrlArgs.builder()
                .method(Method.GET)
                .bucket(props.getBucket())
                .object(objectKey)
                .expiry(expireMinutes, TimeUnit.MINUTES)
                .build());
    }

    private void ensureBucket() throws Exception {
        boolean ok = minioClient.bucketExists(BucketExistsArgs.builder()
                .bucket(props.getBucket()).build());
        if (!ok) {
            minioClient.makeBucket(MakeBucketArgs.builder()
                    .bucket(props.getBucket()).build());
        }
    }
}
```

# 7. Controller（薄）

```java
@RestController
@RequestMapping("/api/files")
public class FileController {

    private final ObjectStorageService storage;

    public FileController(ObjectStorageService storage) {
        this.storage = storage;
    }

    @PostMapping("/upload")
    public ApiResponse<String> upload(@RequestParam("file") MultipartFile file) throws Exception {
        return ApiResponse.success(storage.upload(file));
    }
}
```

# 8. 流程

```text
yaml → MinioProperties → MinioClient Bean
      → ObjectStorageService.put/get
      → Controller 收文件
```

# 9. 验证

1. 起 MinIO，配好 access/secret（环境变量）。  
2. 上传接口返回 `objectKey`；用 `presignedGetUrl` 或 `download` 能取回。  
3. 管理台桶内能看到对象。  
4. 密钥不进仓库；bucket 名错误时异常信息明确。

# 10. 排障

| 现象 | 先查 |
|------|------|
| 连接拒绝 | endpoint 是否含 `http://`、端口（API 常 9000，控制台另端口） |
| Access Denied | accessKey/secret、桶策略 |
| 上传 0 字节 / 流错误 | `getSize()`、是否重复读流 |
| 预签名打不开 | 过期时间、浏览器访问的是否同一 endpoint |

# 11. 小结

- `MinioClient` 在配置类 `@Bean` 提供，业务里不要 `new`。  
- 上传返回 objectKey，下载走预签名或流。  
- endpoint 带协议、端口分清 API 与控制台。  

下一篇：[[07-接Elasticsearch|05-接Elasticsearch]]  
返回：[[01-起步与配置|01-起步与配置]]
