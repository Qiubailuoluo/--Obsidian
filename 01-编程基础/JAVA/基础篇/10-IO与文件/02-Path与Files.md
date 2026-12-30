> 上一篇：[[01-IO与文件]]  
> 本篇是**日常读写本地文件的主场**：`Path` + `Files`。大文件流式、NIO 三件套见本章阅读顺序。

# 1. Path 与 Files

Java 7+：`Path` 表示路径，`Files` 做读写、复制、遍历。  
业务代码优先这里；需要时再转成 `InputStream`。

```java
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.List;
import java.io.IOException;

public class FilesDemo {
    public static void main(String[] args) throws IOException {
        Path dir = Paths.get("data");
        Files.createDirectories(dir);

        Path file = dir.resolve("hello.txt");
        Files.writeString(file, "第一行\n第二行", StandardCharsets.UTF_8);

        String all = Files.readString(file, StandardCharsets.UTF_8);
        List<String> lines = Files.readAllLines(file, StandardCharsets.UTF_8);

        Path backup = dir.resolve("hello.bak.txt");
        Files.copy(file, backup, StandardCopyOption.REPLACE_EXISTING);
    }
}
```

| 方法 | 适用 |
|------|------|
| `readString` / `writeString` | 小文本（JDK 11+） |
| `readAllLines` | 中等大小，注意内存 |
| `newBufferedReader` | 大文件，**按行流式读** |
| `copy` / `move` / `delete` | 文件管理 |
| `walk` | 遍历目录树 |

# 2. File 类（会认即可）

- `java.io.File` 只表示路径名，不代表已打开的文件。
- 新代码用 `Path`：`file.toPath()`。

```java
File f = new File("data/hello.txt");
Path p = f.toPath();
```

# 3. 大文件注意点

```java
// 不推荐：一次载入内存
// byte[] all = Files.readAllBytes(huge);

try (var reader = Files.newBufferedReader(path, StandardCharsets.UTF_8)) {
    String line;
    while ((line = reader.readLine()) != null) {
        // 处理一行
    }
}
```

- 写之前 `Files.createDirectories(parent)`。
- 相对路径相对的是**进程工作目录**，不是 `.java` 所在目录。

# 小结

- 本地文件第一选择：`Path` + `Files` + **UTF-8**。
- 要边读边处理 → 下一篇传统流模板。

下一篇：[[03-传统流]]
返回：[[01-IO与文件]] · [[01-编程基础/JAVA/00-总览/00-索引]]
