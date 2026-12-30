# 1. 定位

把「状态、计算、侦听、可复用逻辑」用函数组合起来，而不是按 options（data/methods）散开。  
入口：`<script setup>` + `ref` / `reactive` / `computed` / `watch`。

# 2. ref 与 reactive

```ts
import { ref, reactive } from "vue";

const count = ref(0);           // 基础类型常用 ref；读写 .value
const user = reactive({ name: "qiu", age: 20 }); // 对象常用 reactive
```

| | 适用 | 注意 |
|--|------|------|
| `ref` | 数字、字符串、也可包对象 | 脚本里要 `.value`；模板自动解包 |
| `reactive` | 对象、数组 | 解构会丢响应式 → 用 `toRefs` |

# 3. 响应式怎么起作用

`ref` / `reactive` 背后是 Proxy（`ref` 用 getter/setter）。Vue 不靠「定时检查」，而是两步：

1. **依赖收集（track）**：组件渲染、`computed`、`watchEffect` 运行时读到 `count.value`，Vue 记下「这个副作用依赖 count」。  
2. **触发（trigger）**：之后写 `count.value++`，Vue 找到记下的副作用，放进调度队列，**同一轮里合并**后再统一重跑。

```mermaid
sequenceDiagram
  participant E as 副作用(渲染/computed/watchEffect)
  participant R as 响应式数据 count
  participant D as 依赖表
  participant Q as 调度队列
  E->>R: 运行时读 count.value
  R->>D: track：记下 count → E
  Note over E,R: 之后用户点击
  R->>D: count.value++ 触发 trigger
  D->>Q: 取出依赖 count 的 E，入队(去重)
  Q->>E: 下一个微任务里统一重跑
  E->>R: 重新读取，重新收集依赖
```

由此能推出几条常见现象：

| 现象 | 原因 |
|------|------|
| 连续改三次，只渲染一次 | 触发只是入队，同一轮合并 |
| 改完立刻读 DOM 还是旧的 | 渲染在之后的微任务；要读新 DOM 用 `await nextTick()` |
| 解构 `reactive` 后不更新 | 拿到的是普通值，读它不再经过 Proxy，收集不到依赖 |
| `watchEffect` 只在某分支里读的值不触发 | 那次运行没走到该分支，就没收集 |

# 4. computed 与 watch

```ts
import { computed, watch, ref } from "vue";

const page = ref(1);
const pageSize = ref(10);
const offset = computed(() => (page.value - 1) * pageSize.value);

watch(page, (n, o) => {
  console.log("page", o, "->", n);
});
```

- `computed`：由别的状态**派生**，只读计算（也可写 getter/setter）  
- `watch`：指定源变化时跑副作用；`watchEffect` 自动收集依赖  

# 5. 组合函数 composable

```ts
import { ref, computed } from "vue";

export function usePagination(total: number, pageSize = 10) {
  const page = ref(1);
  const pageCount = computed(() => Math.ceil(total / pageSize));
  const next = () => {
    if (page.value < pageCount.value) page.value += 1;
  };
  return { page, pageCount, next };
}
```

按领域命名 `useXxx`，在多个组件里复用同一套状态逻辑。

# 小结

- 状态用 `ref`/`reactive`；派生用 `computed`；副作用用 `watch`  
- 复用逻辑抽 `useXxx`，不要堆成一个巨型 setup  

下一篇：[[03-组件通信与类型#组件与通信|组件与通信]]  
返回：[[04-前端开发/00-索引|04-前端开发]]
