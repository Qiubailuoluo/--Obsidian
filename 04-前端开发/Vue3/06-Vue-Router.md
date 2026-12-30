# 本章地图

多页面 URL 与跨组件共享数据。

单页应用只有一个 `index.html`。「换页面」其实是 Vue Router 根据地址栏切换渲染哪个组件；「登录用户、购物车」这类好几个页面都要读的数据，放进 Pinia 统一管理，而不是层层 props 传递。

```text
地址栏 /orders ──► Router 路由表 ──► 守卫(登录?) ──► 渲染 Orders.vue
                                                  │
                                                  └─► useUserStore() 读 token / 用户名
```

先读 Router（URL 和页面怎么对应、守卫怎么拦），再读 Pinia（Option Store 与 Setup Store 两种写法）。

| 顺序 | 笔记 |
|------|------|
| 1 | [[#Vue-Router\|Vue-Router]] |
| 2 | [[07-Pinia\|02-Pinia]] |

# Vue-Router

## 1. 干什么

单页应用：换 URL 不整页刷新，只换视图组件。  
`vue-router` 维护**路由表**，把 path 映射到组件。

## 2. 最小配置

```ts
import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import Home from "./views/Home.vue";
import Login from "./views/Login.vue";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", component: Home },
    { path: "/login", component: Login },
    {
      path: "/orders",
      component: () => import("./views/Orders.vue"),
      meta: { requiresAuth: true },
    },
  ],
});

createApp(App).use(router).mount("#app");
```

`App.vue` 里放 `<RouterView />`。链接用 `<RouterLink to="/">`。

| 模式 | 说明 |
|------|------|
| `createWebHistory` | 干净 URL；部署要配「回退到 index.html」 |
| `createWebHashHistory` | `#/path`；部署简单，URL 带 hash |

## 3. 导航守卫（登录）

```ts
router.beforeEach((to) => {
  const token = localStorage.getItem("token");
  if (to.meta.requiresAuth && !token) {
    return { path: "/login", query: { redirect: to.fullPath } };
  }
});
```

- `meta` 自定标记（权限、标题）  
- 返回路由对象 = 重定向；不 return / return true = 放行  
- 注意条件写全，避免登录页 ↔ 业务页死循环  

一次跳转里，各层守卫按固定顺序跑，任何一步返回 `false` 或新路由都会中断后面的步骤：

```mermaid
sequenceDiagram
  participant U as 用户点击 / router.push
  participant G as 全局守卫
  participant R as 路由配置
  participant C as 组件
  U->>C: 旧组件 onBeforeRouteLeave（离开确认）
  U->>G: router.beforeEach（登录 / 权限）
  G->>C: 复用组件 onBeforeRouteUpdate（只换参数时）
  G->>R: 路由表 beforeEnter（单条路由的检查）
  R->>R: 解析异步组件 () => import(...)
  R->>G: router.beforeResolve（最后一道，适合拉必需数据）
  G->>C: 导航确认，渲染新组件
  C->>G: router.afterEach（改标题、埋点，不能拦截）
```

| 守卫 | 放什么 |
|------|--------|
| `beforeEach` | 登录态、角色权限 |
| `beforeEnter` | 只有某一条路由才有的检查 |
| `onBeforeRouteLeave` | 表单没保存时弹确认 |
| `afterEach` | `document.title`、统计埋点 |

## 4. 常见问题

| 现象 | 处理 |
|------|------|
| 刷新 404 | Nginx/网关 history fallback 到 `index.html` |
| 跳转没反应 | path/name 写错，或守卫一直 redirect |
| 动态段 | `path: '/users/:id'`，页内 `useRoute().params.id` |

## 5. 小结

- 路由表 + `RouterView`  
- 鉴权放 `beforeEach` + `meta`  
- history 模式要配服务端回退  

返回：[[04-前端开发/00-索引|索引]]
