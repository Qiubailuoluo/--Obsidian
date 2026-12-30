> 上一篇：[[02-集合框架-List]]

# Set：去重集合

**像签到表**：同一个人（同一个 `equals` 认为相等的对象）只保留一条。

```mermaid
flowchart LR
  add1[add_java] --> SetBox[HashSet]
  add2[add_java_again] --> SetBox
  SetBox --> Result[集合里仍只有1个java]
```

| 实现 | 顺序 | 典型场景 |
|------|------|----------|
| `HashSet` | 无序 | 去重、判重，**首选** |
| `LinkedHashSet` | 插入顺序 | 去重且遍历顺序稳定 |
| `TreeSet` | 自然序或 Comparator | 去重且要排序 |

```java
import java.util.*;

Set<String> set = new HashSet<>();
set.add("a");
set.add("b");
set.add("a");  // 第二次 add 无效，集合仍是 {a, b}
System.out.println(set.size());        // 2
System.out.println(set.contains("a"));  // true

// 需要排序时
Set<Integer> sorted = new TreeSet<>();
sorted.add(30);
sorted.add(10);
System.out.println(sorted);  // [10, 30]
```

## Set 与多线程

- `HashSet` / `LinkedHashSet` / `TreeSet` **默认都不是线程安全的**（`HashSet` 底层即 `HashMap`）。
- 多线程共享去重集合：优先 `ConcurrentHashMap.newKeySet()` 或 `CopyOnWriteArraySet` → 进阶并发章（见 [[01-编程基础/JAVA/00-总览/00-索引]]）。

# Queue / Deque：队列结构

```mermaid
flowchart LR
  subgraph fifo [Queue_先进先出]
    E1[1] --> E2[2] --> E3[3]
    poll[poll出队头] --> E1
  end
```

| 概念 | 方法直觉 | 说明 |
|------|----------|------|
| 入队 | `offer(e)` | 加到队尾 |
| 出队 | `poll()` | 取出并移除队头 |
| 只看队头 | `peek()` | 不移除 |

```java
Queue<Integer> q = new ArrayDeque<>();
q.offer(1);
q.offer(2);
q.offer(3);
System.out.println(q.poll());  // 1
System.out.println(q.peek());  // 2，还在队列里

// Deque 还可当栈：push / pop（一般也推荐 ArrayDeque）
Deque<String> stack = new ArrayDeque<>();
stack.push("bottom");
stack.push("top");
System.out.println(stack.pop()); // top
```

# PriorityQueue：按优先级出队

- 内部是**堆**；默认**小根堆**（数字越小越先 `poll` 出来）。
- 常用于 TopK、任务调度、Dijkstra 等。

```java
Queue<Integer> pq = new PriorityQueue<>();
pq.offer(30);
pq.offer(10);
pq.offer(20);
System.out.println(pq.poll()); // 10
System.out.println(pq.poll()); // 20
```

```mermaid
flowchart TB
  PQ[PriorityQueue小根堆] --> P1[每次poll当前最小]
```

# 小结

- 去重用 `HashSet`，要顺序用 `LinkedHashSet`，要排序用 `TreeSet`。
- 栈和队列都用 `ArrayDeque`；按优先级出队用 `PriorityQueue`（小根堆）。

下一篇：[[04-集合框架-Map]]  
返回：[[01-编程基础/JAVA/00-总览/00-索引]]
