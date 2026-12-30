> 上一篇：[[03-集合框架-Set与Queue]]

# Map 是什么

- **键值对**：一个 key 对应一个 value。
- **键唯一**：同一个 key 再次 `put`，会**覆盖**旧 value（除非用 `putIfAbsent`）。
- 适合：缓存、计数、配置、按 ID 查实体。

```mermaid
flowchart LR
  K1[key_Tom] --> V1[value_98分]
  K2[key_Jerry] --> V2[value_87分]
  get[get_Tom] --> V1
```

# 常见实现怎么选

| 实现 | 键顺序 | 一句话 |
|------|--------|--------|
| `HashMap` | 无序 | **默认首选** |
| `LinkedHashMap` | 插入顺序 | 要稳定遍历顺序时 |
| `TreeMap` | 键排序 | 要按 key 排序时 |
| `Hashtable` | 旧 API | 了解即可，新项目用 `ConcurrentHashMap` |

```mermaid
flowchart TD
  Need[需要Map] --> Sort{键要排序?}
  Sort -->|是| TM[TreeMap]
  Sort -->|否| Order{要插入顺序?}
  Order -->|是| LHM[LinkedHashMap]
  Order -->|否| HM[HashMap]
```

# 常用 API 示例

```java
import java.util.HashMap;
import java.util.Map;

Map<String, Integer> score = new HashMap<>();

score.put("Tom", 98);              // 新增或覆盖
score.put("Jerry", 87);
score.putIfAbsent("Tom", 60);      // Tom 已存在，不会改成 60

System.out.println(score.get("Tom"));              // 98
System.out.println(score.getOrDefault("Bob", 0)); // 没有 Bob 返回 0
System.out.println(score.containsKey("Jerry"));      // true

// 遍历：只要值
for (Integer v : score.values()) {
    System.out.println(v);
}
// 遍历：键值一起
for (Map.Entry<String, Integer> e : score.entrySet()) {
    System.out.println(e.getKey() + " -> " + e.getValue());
}

score.remove("Jerry");
```

# 和 Set 的关系（理解用）

- `HashMap` 里「键不重复」靠内部结构保证；可以把 **key 的集合** 想成 `keySet()`，**值的集合** 想成 `values()`（值可重复）。

```java
Map<String, Integer> m = new HashMap<>();
m.put("a", 1);
m.put("b", 2);
System.out.println(m.keySet());   // [a, b] 顺序不保证
```

# 工程建议

- 普通业务：**`HashMap`**。
- 需要按 key 排序输出：**`TreeMap`**。
- 多线程：**不要**用 `Hashtable` 凑合；`HashMap` 也非线程安全 → 进阶并发章（见 [[01-编程基础/JAVA/00-总览/00-索引]]）。

# 小结

- 普通业务 `HashMap`，要插入顺序 `LinkedHashMap`，要按 key 排序 `TreeMap`。
- 自定义 key 必须正确实现 `equals` / `hashCode`；多线程不要直接用 `HashMap`。

下一篇：[[05-集合框架-迭代与工具类]]  
返回：[[01-编程基础/JAVA/00-总览/00-索引]]
