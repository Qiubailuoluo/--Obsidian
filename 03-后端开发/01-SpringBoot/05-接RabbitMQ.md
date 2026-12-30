> 上一篇：[[04-接Redis|02-接Redis]]  
> 原理 → 中间件 `03-RabbitMQ`。本篇只写接到 Boot。

# 1. 定位

业务事件、异步解耦走 RabbitMQ。  
引入 `spring-boot-starter-amqp` 后，Boot 会自动配 **ConnectionFactory** 和 **`RabbitTemplate`**；业务侧通常还要：**声明队列/交换机/绑定**、发送封装、`@RabbitListener` 消费，并按需改消息转换与应答模式。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `spring-boot-starter-amqp` |
| 配置 | `spring.rabbitmq.*`；密码环境变量 |
| 配置类 | `Queue` / `Exchange` / `Binding` Bean（或管理台预建，代码只引用名称） |
| 发送 | Service 注入 `RabbitTemplate` |
| 消费 | `@RabbitListener`；注意幂等与失败策略 |

# 3. 依赖

```xml
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-amqp</artifactId>
</dependency>
```

# 4. yaml

```yaml
spring:
  rabbitmq:
    host: ${RABBIT_HOST:127.0.0.1}
    port: ${RABBIT_PORT:5672}
    username: ${RABBIT_USER:guest}
    password: ${RABBIT_PASSWORD:guest}
    virtual-host: /
    publisher-confirm-type: correlated   # 可选：发送确认
    publisher-returns: true              # 可选：路由不到时回退
    listener:
      simple:
        acknowledge-mode: auto           # 学习期 auto；生产常改 manual
        prefetch: 10
        retry:
          enabled: true
          max-attempts: 3
```

# 5. 配置类：队列 / 交换机 / 绑定

直连队列可只用 `Queue`；更常见是 **Exchange + RoutingKey + Queue**：

```java
package com.example.demo.config;

import org.springframework.amqp.core.Binding;
import org.springframework.amqp.core.BindingBuilder;
import org.springframework.amqp.core.DirectExchange;
import org.springframework.amqp.core.Queue;
import org.springframework.amqp.support.converter.Jackson2JsonMessageConverter;
import org.springframework.amqp.support.converter.MessageConverter;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class AmqpConfig {

    public static final String EX_USER = "demo.user";
    public static final String Q_WELCOME = "demo.user.welcome";
    public static final String RK_WELCOME = "user.welcome";

    @Bean
    public DirectExchange userExchange() {
        return new DirectExchange(EX_USER, true, false);
    }

    @Bean
    public Queue welcomeQueue() {
        return new Queue(Q_WELCOME, true);
    }

    @Bean
    public Binding welcomeBinding(Queue welcomeQueue, DirectExchange userExchange) {
        return BindingBuilder.bind(welcomeQueue).to(userExchange).with(RK_WELCOME);
    }

    /** 收发 Java 对象时建议 JSON，避免默认 Java 序列化 */
    @Bean
    public MessageConverter jacksonMessageConverter() {
        return new Jackson2JsonMessageConverter();
    }
}
```

Boot 在存在 `MessageConverter` Bean 时，会用于 `RabbitTemplate` 与监听容器（版本行为以当前 Boot 为准；若未生效可再显式定制 `RabbitTemplate` Bean）。

只发字符串、管理台已建好队列时，可以只声明 `Queue` 名称常量，省略 Exchange——但联调环境要保证队列真实存在。

# 6. 发送（Service）

消息体单独放一个文件 `WelcomeMessage.java`：

```java
package com.example.demo.service;

public record WelcomeMessage(Long userId, String email) {}
```

```java
package com.example.demo.service;

import com.example.demo.config.AmqpConfig;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.stereotype.Service;

@Service
public class WelcomePublisher {

    private final RabbitTemplate rabbitTemplate;

    public WelcomePublisher(RabbitTemplate rabbitTemplate) {
        this.rabbitTemplate = rabbitTemplate;
    }

    public void sendWelcome(Long userId, String email) {
        // exchange + routingKey；不要只记 queue 名却走错交换机
        rabbitTemplate.convertAndSend(
                AmqpConfig.EX_USER,
                AmqpConfig.RK_WELCOME,
                new WelcomeMessage(userId, email));
    }
}
```

业务里：本地事务提交成功后再发消息（或事务消息 / 本地消息表——进阶）；本篇先保证「能发出去、能消费到」。

# 7. 消费（Listener）

```java
package com.example.demo.mq;

import com.example.demo.config.AmqpConfig;
import com.example.demo.service.WelcomeMessage;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

@Component
public class WelcomeListener {

    private static final Logger log = LoggerFactory.getLogger(WelcomeListener.class);

    @RabbitListener(queues = AmqpConfig.Q_WELCOME)
    public void onWelcome(WelcomeMessage msg) {
        // 幂等：同一 userId 重复消费应可安全忽略（查库/Redis 去重）
        log.info("welcome userId={} email={}", msg.userId(), msg.email());
        // 业务失败：auto 模式下抛异常会触发重试（见 yaml）；
        // manual 模式需 channel.basicAck / basicNack，本篇不展开
    }
}
```

启动类无需额外注解；`@SpringBootApplication` + 类路径有 amqp Starter 即可启用监听（旧版 `@EnableRabbit` 一般已不需要显式加）。

# 8. 流程

```text
yaml → ConnectionFactory / RabbitTemplate（自动）
     → AmqpConfig 声明 Exchange/Queue/Binding
     → Publisher.convertAndSend
     → Broker 路由
     → @RabbitListener 消费
```

# 9. 验证

1. 起 RabbitMQ → 起应用；管理台看到 Exchange、Queue、Binding。  
2. 调业务触发 `sendWelcome`，消费者日志出现同一 `userId`。  
3. 故意让 Listener 抛错：能看到重试或进入失败处理（按你 yaml）。  
4. 密码不进仓库。

# 10. 排障

| 现象 | 先查 |
|------|------|
| 连接失败 | host/port/账号/vhost、服务是否起 |
| 发出无消费 | 队列名、RoutingKey、Binding 是否一致；监听是否在同一 vhost |
| 反序列化失败 | 是否统一 `Jackson2JsonMessageConverter`；收发类型是否一致 |
| 消息堆积 | 消费者是否挂掉、抛错狂重试、prefetch |

# 11. 小结

- 交换机、队列、绑定在配置类声明；收发统一 JSON 转换器。  
- 发送放 Service，消费放 Listener，消费失败要有重试或失败处理。  
- 排障先对队列名、RoutingKey、vhost。  

下一篇：[[06-接MinIO|04-接MinIO]]  
返回：[[01-起步与配置|01-起步与配置]]
