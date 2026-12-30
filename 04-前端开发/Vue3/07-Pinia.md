# 1. 定位

跨组件、跨页面的**共享状态**。比 provide/inject 适合「用户信息、购物车、权限」这类全局域。

```text
组件 ──► useXxxStore() ──► state / getters / actions
```

# 2. 定义 store

```ts
import { defineStore } from "pinia";

export const useUserStore = defineStore("user", {
  state: () => ({
    name: "",
    token: "",
  }),
  getters: {
    isLogin: (s) => !!s.token,
  },
  actions: {
    setSession(name: string, token: string) {
      this.name = name;
      this.token = token;
    },
    logout() {
      this.name = "";
      this.token = "";
    },
  },
});
```

| 块 | 职责 |
|----|------|
| state | 原始数据 |
| getters | 派生（类似 computed） |
| actions | 同步/异步业务流程 |

按**业务域**拆多个 store，避免一个巨型 `useAppStore`。

# 3. Setup Store：用组合式写

上面是 Option Store（state / getters / actions 三块）。Pinia 还支持第二种写法：第二个参数传一个函数，里面就是普通组合式代码，`return` 出去的东西就是 store。

```ts
import { defineStore } from "pinia";
import { ref, computed } from "vue";

export const useCartStore = defineStore("cart", () => {
  // ref → state
  const items = ref<{ id: number; price: number; qty: number }[]>([]);

  // computed → getters
  const total = computed(() =>
    items.value.reduce((sum, i) => sum + i.price * i.qty, 0),
  );

  // function → actions
  function add(id: number, price: number) {
    const hit = items.value.find((i) => i.id === id);
    if (hit) hit.qty += 1;
    else items.value.push({ id, price, qty: 1 });
  }

  function clear() {
    items.value = [];
  }

  // 没 return 的变量是私有的，devtools 和 SSR 都看不到
  return { items, total, add, clear };
});
```

| | Option Store | Setup Store |
|--|--------------|-------------|
| 写法 | 对象三块 | 函数 + `ref` / `computed` |
| 复用 composable | 不方便 | 可以直接调 `useXxx()`、`watch` |
| `$reset()` | 自带 | 没有，要自己写一个 action |
| 适合 | 简单全局状态、新手 | 逻辑多、要和其它组合函数配合 |

两种写法在组件里用法完全一样。团队选一种为主即可；Pinia 3 两种都支持。

# 4. 在组件里用

```ts
import { storeToRefs } from "pinia";
import { useUserStore } from "@/stores/user";

const user = useUserStore();
const { name, token } = storeToRefs(user); // 解构要保持响应式
user.setSession("qiu", "…");
```

只解构 actions 可以直接拿；解构 state 必须用 `storeToRefs`。

# 5. 注意

- 刷新丢状态：需要再自己持久化（插件或手动写 `localStorage`）  
- Token 也可只放内存 + 登录接口；敏感策略按项目定  
- 请求层（axios）可在拦截器读 `useUserStore().token`  

# 小结

- 共享状态进 Pinia；组件内私有状态继续用 `ref`  
- 按域拆 store；解构 state 用 `storeToRefs`  
- 逻辑复杂、要复用 composable 时用 Setup Store  

下一章：[[04-前端开发/00-索引|04-前端开发]]  
返回：[[06-Vue-Router|06-Vue-Router]]
