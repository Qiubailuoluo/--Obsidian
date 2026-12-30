> 上一篇：[[01-集合框架]]

# List 是什么

- **有序**：先 `add（）` 的先排在前面（除非指定下标插入）。
- **可重复**：同一个元素可以出现多次。
- **有下标**：`get(0)`、`set(1, x)`，适合当「动态数组」用。

```mermaid
flowchart LR
  subgraph arrayList [ArrayList_底层数组]
    I0[0_a]
    I1[1_b]
    I2[2_c]
  end
  get0[get_1] --> I1
```

# ArrayList vs LinkedList

```mermaid
flowchart TB
  subgraph al [ArrayList]
    A1[连续内存_下标直接算地址]
    A2[中间插入要挪动后面元素]
  end
  subgraph ll [LinkedList]
    L1[节点挂节点_找第i个要从头走]
    L2[头尾插入只改指针]
  end
```

| 操作 | `ArrayList` | `LinkedList` |
|------|-------------|--------------|
| `get(i)` / `set(i)` | 快 O(1) | 慢 O(n) |
| 尾部 `add` | 均摊快 | 快 |
| 中间 `add(i)` | 慢 | 慢（要先走到 i） |
| 当队列用 | 更常用 `ArrayDeque` | 可以，但不首选 |

# 常用 API 示例

```java
import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;

List<String> list = new ArrayList<>();
list.add("a");           // 尾部加
list.add("b");
list.add(1, "x");        // 下标 1 插入，变成 [a, x, b]

System.out.println(list.get(0));     // a
System.out.println(list.size());     // 3
System.out.println(list.contains("x")); // true

list.set(2, "B");        // 改下标 2
list.remove("x");        // 按对象删第一个匹配的
list.remove(0);          // 按下标删

// 遍历
for (String s : list) {
    System.out.println(s);
}

// 需要头尾频繁操作时，可换实现类（业务里队列更常 ArrayDeque）
List<String> linked = new LinkedList<>();
linked.add("first");
linked.add("last");
```

# 选型口诀

- **查得多、按下标访问多** → `ArrayList`（默认首选）。
- **只在头尾增删很多、几乎不按随机下标查** → 考虑 `LinkedList`；若只是队列语义 → [[03-集合框架-Set与Queue#Queue / Deque：队列结构]] 里的 `ArrayDeque`。

# Vector（了解）

- JDK 早期带 `synchronized` 的 `ArrayList`，现在多线程场景用并发容器，**新项目很少直接写 `Vector`**。
- **线程安全详表与替代**：进阶并发章（见 [[01-编程基础/JAVA/00-总览/00-索引]]）。

# 小结

- 默认 `ArrayList`：按下标快、尾部追加快；`LinkedList` 很少是更好的选择。
- `Vector` 是历史遗留，多线程用并发容器。

下一篇：[[03-集合框架-Set与Queue]]  
返回：[[01-编程基础/JAVA/00-总览/00-索引]]
