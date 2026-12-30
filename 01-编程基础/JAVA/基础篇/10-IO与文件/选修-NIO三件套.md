> **选修**。不挡主线；从 [[01-IO与文件]] 阅读顺序进入。  
> 只建立直觉：高并发网络底层在干什么；生产多用 **Netty** 等封装。

# 1. 三件套

| 组件 | 作用 | 类比 |
|------|------|------|
| **Buffer** | 一块可 flip/clear 的内存 | 托盘 |
| **Channel** | 与文件/套接字连接，数据经 Buffer 搬运 | 双向车道 |
| **Selector** | 轮询哪些 Channel 可读/可写 | 一个服务员盯多桌 |

本地小文件仍用本章 `Path`/`Files`；这里面向**块式 I/O** 与**多连接**。

# 2. Buffer 读写（了解 flip）

- `clear()`：准备往 Buffer **写**。
- `flip()`：写完后切成**读**模式。
- `compact()`：部分读走后整理剩余（进阶）。

```java
Path path = Paths.get("nio-demo.txt");
try (FileChannel channel = FileChannel.open(
        path,
        StandardOpenOption.CREATE,
        StandardOpenOption.WRITE,
        StandardOpenOption.TRUNCATE_EXISTING)) {

    ByteBuffer buf = StandardCharsets.UTF_8.encode("NIO Buffer 写入");
    while (buf.hasRemaining()) {
        channel.write(buf);
    }
}
```

# 3. Selector（伪代码级）

```java
Selector selector = Selector.open();
ServerSocketChannel server = ServerSocketChannel.open();
server.configureBlocking(false);
server.bind(new InetSocketAddress(8080));
server.register(selector, SelectionKey.OP_ACCEPT);

while (true) {
    selector.select();
    for (SelectionKey key : selector.selectedKeys()) {
        if (key.isAcceptable()) { /* 新连接 */ }
        else if (key.isReadable()) { /* 读到 Buffer */ }
    }
}
```

# 4. 和 BIO 网络模型差在哪

| | BIO | NIO（多路复用） |
|--|-----|----------------|
| 连接与线程 | 常「一连接一线程」 | 少量线程盯多个 Channel |
| 适用 | 连接少、逻辑简单 | 连接多、要省线程 |
| 工程 | 传统 Socket + 流 | 思想在这；实现多交给 **Netty** / WebFlux |

大文件零拷贝可了解 `FileChannel.transferTo`；不必在基础篇深挖。

# 小结

- 记住三件套名字与「少线程盯多连接」即可。
- 日常文件 I/O 回章首主线。

返回：[[01-IO与文件]] · [[01-编程基础/JAVA/00-总览/00-索引]]
