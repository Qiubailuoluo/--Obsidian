> 上一篇：[[02-Lambda与函数式接口]]  
> 目标：会搭「源 → 中间操作 → 终端操作」管道；
> 
> 集合里的过滤/映射/聚合优先想 Stream。  
> 集合选型仍看 [[01-编程基础/JAVA/基础篇/07-集合框架/01-集合框架]]。

# 1. 管道模型

```
源（集合/数组等）
  → 中间操作（filter/map/…，惰性，可链式）
  → 终端操作（collect/forEach/count/…，触发计算）
```

- **惰性**：只写中间操作时几乎不算；碰到终端操作才跑。
- 一条流**只能消费一次**；再终端会抛 `IllegalStateException`。

```java
List<String> names = List.of("Tom", "Jerry", "Tom");
long count = names.stream()
    .filter(n -> n.startsWith("T"))
    .distinct()
    .count();  // 1（Tom 去重后）
```

# 2. 常用中间操作

| 操作 | 作用 |
|------|------|
| `filter` | 保留满足条件的元素 |
| `map` | 一对一转换 |
| `flatMap` | 一对多再摊平（如 `List<List<?>>`） |
| `distinct` | 去重（依 `equals`） |
| `sorted` | 排序（可传 `Comparator`） |
| `limit` / `skip` | 截取 / 跳过 |
| `peek` | 调试窥视（少在生产逻辑里堆副作用） |

```java
List<Integer> lens = names.stream()
    .filter(n -> n.length() > 3)
    .map(String::length)
    .toList();  // Java 16+；旧版用 collect(Collectors.toList())
```

# 3. 常用终端操作

| 操作 | 作用 |
|------|------|
| `forEach` | 遍历副作用 |
| `collect` | 收集到集合/字符串/分组 |
| `toList()` | 不可变 List（16+） |
| `reduce` | 归约成一个值 |
| `count` / `anyMatch` / `allMatch` / `findFirst` | 统计与判定 |

```java
String joined = names.stream().collect(Collectors.joining(", "));
Map<Integer, List<String>> byLen = names.stream()
    .collect(Collectors.groupingBy(String::length));
Optional<String> firstT = names.stream()
    .filter(n -> n.startsWith("T"))
    .findFirst();
```

`Collectors` 够用：`toList` / `toSet` / `toMap` / `joining` / `groupingBy`；不必一次背完。

# 4. 创建流的几种源

```java
list.stream();
Arrays.stream(array);
Stream.of("a", "b");
"abc".chars();           // IntStream
Files.lines(path);       // 文本行，用完要关流（或 try-with-resources）
```

# 5. 常见坑

- **用完再流**：`stream.collect(...); stream.count();` → 非法。
- **中间操作里乱改外部集合**：难读、易错；管道宜保持无副作用。
- **`parallelStream()`**：默认别用；线程池与拆分细节见并发章。
- **基本类型**：大量数值优先 `IntStream` / `LongStream`，减少装箱。
- 名称别和 **IO 流**混淆：那边是字节/字符水管，见 IO 章。

# 小结

- 先写清终端目标（要 List？要 count？要 Optional？），再往前挂 `filter`/`map`。
- 复杂业务可读性优先：管道超过一屏时，拆方法或回到清晰循环。

# 自测

- 中间操作与终端操作的区别？为何说惰性？
- `map` 和 `flatMap` 何时选后者？
- 为何不建议默认 `parallelStream()`？

下一篇：[[04-Optional]]
返回：[[01-编程基础/JAVA/00-总览/00-索引]] · [[01-总览]]
