> 上一篇：[[03-Stream]]  
> 目标：用 Optional 表达「可能没有」；重点记住**反模式**（对齐索引自测）。

# 1. 动机

- 部分 API 用 `null` 表示「没有」，调用方易忘检查 → NPE。
- `Optional<T>` 把「有或没有」变成**类型上可见**的容器（最多 0/1 个值）。
- **不是**要消灭所有 null，也**不是**异常的替代品。

# 2. 创建

| 方法 | 含义 |
|------|------|
| `Optional.of(x)` | x 非 null；为 null 则立刻 NPE |
| `Optional.ofNullable(x)` | x 可为 null → empty |
| `Optional.empty()` | 明确没有 |

```java
Optional<String> a = Optional.of("Tom");
Optional<String> b = Optional.ofNullable(maybeNull);
Optional<String> c = Optional.empty();
```

# 3. 常用操作

```java
Optional<String> name = Optional.ofNullable(findName());

String v1 = name.orElse("anonymous");           // 没有则默认值（参数立刻求值）
String v2 = name.orElseGet(() -> loadDefault()); // 没有才调用 Supplier
String v3 = name.orElseThrow(() -> new BizException("NAME", "无姓名"));

name.ifPresent(System.out::println);
name.map(String::toUpperCase)
    .filter(s -> s.length() > 2)
    .ifPresent(System.out::println);
```

- `map`：有值则转换；`flatMap`：转换结果已是 `Optional` 时用，避免 `Optional<Optional<?>>`。
- Stream 的 `findFirst` / `max` 等常返回 `Optional`，与 [[03-Stream]] 衔接。

# 4. 反模式（必记）

| 反模式 | 问题 | 更好做法 |
|--------|------|----------|
| 实体/字段类型用 `Optional<String> name` | 序列化、JPA、Bean 不友好 | 字段仍可为 null；方法返回值再用 Optional |
| `optional.get()` 不先判断 | 空则 `NoSuchElementException` | `orElse` / `orElseThrow` / `ifPresent` |
| `orElse(doHeavy())` | **无论是否有值都执行** doHeavy | 重计算用 `orElseGet(() -> doHeavy())` |
| 什么都包 Optional | API 噪音 | 仅「确实可能缺」的返回值 |
| `optional == null` | Optional 变量本身不应为 null | 返回 `empty()`，不要返回 null Optional |

```java
// 糟：重逻辑总是跑
user.orElse(queryDbForDefault());

// 好：仅 missing 时跑
user.orElseGet(this::queryDbForDefault);
```

# 小结

- Optional 适合**返回值**上的「可能没有」，不适合当到处传的字段类型。
- 优先 `map` / `orElse*` / `ifPresent`，少用裸 `get()`。
- `orElse` vs `orElseGet`：默认值是否昂贵，决定选哪个。

# 自测

- `of` 和 `ofNullable` 区别？
- 为何字段不建议声明为 `Optional`？
- 举一个该用 `orElseGet` 而不是 `orElse` 的例子。

下一篇：[[05-语言演进选讲]]（选修）· 或主线见 [[01-编程基础/JAVA/00-总览/00-索引]]（IO 与文件）
返回：[[01-编程基础/JAVA/00-总览/00-索引]] · [[01-总览]]
