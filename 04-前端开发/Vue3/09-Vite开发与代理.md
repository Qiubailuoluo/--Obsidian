# Vite入门

## 1. 定位

Vue3 项目默认用 **Vite** 做开发服务器与生产打包（本库不以 Webpack 为主线）。

```text
源码 ──dev──► Vite 开发服（HMR）
源码 ──build──► dist/ 静态资源
```

## 2. 创建与启动

```bash
npm create vite@latest my-vue-app -- --template vue-ts
cd my-vue-app
npm install
npm run dev
```

浏览器打开终端提示的本地地址。改 `.vue` 一般会热更新。

生产包：

```bash
npm run build
npm run preview   # 本地预览 dist
```

## 3. 和脚本的关系

`package.json` 里通常：

```json
{
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc -b && vite build",
    "preview": "vite preview"
  }
}
```

## 4. 常见问题

| 现象 | 处理 |
|------|------|
| 端口占用 | `vite.config` 里改 `server.port`，或关占用进程 |
| 模板选错 | 重建时选 `vue-ts` / `vue` |
| 预览白屏 | 检查 `base` 与部署子路径是否一致 |

## 5. 小结

- 创建 → `dev` 开发 → `build` 出 `dist`  
- 本库 Vue 工程默认 Vite  

# Vite配置与代理

## 1. 配置入口

> 版本锚点（2026-10）：按 **Vite 7** 写，要求 Node 20.19+ / 22.12+。Vite 正在把打包器换成 Rust 写的 **Rolldown**（统一原先开发用 esbuild、生产用 Rollup 的两套），可通过 `rolldown-vite` 提前试用；配置写法基本不变，本篇示例两边都适用。

`vite.config.ts` 控制插件、别名、开发服、打包。

```ts
import { defineConfig } from "vite";
import vue from "@vitejs/plugin-vue";
import path from "node:path";

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "src") },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8080",
        changeOrigin: true,
      },
    },
  },
});
```

`tsconfig` 里也要配 `paths`：`"@/*": ["src/*"]`，否则编辑器不认别名。

## 2. 本地代理在解决什么

浏览器同源限制：前端 `5173`，后端 `8080`，直接请求会跨域。  
开发期把 `/api` **代理**到后端，浏览器只打同源，由 Vite 转发。

```mermaid
sequenceDiagram
  participant B as 浏览器 localhost:5173
  participant V as Vite 开发服务器
  participant S as 后端 127.0.0.1:8080
  B->>V: GET /src/main.ts（页面与模块）
  V-->>B: 编译后的 JS
  B->>V: GET /api/orders（同源，不触发 CORS）
  V->>S: 转发 GET /api/orders（changeOrigin 改 Host）
  S-->>V: 200 JSON
  V-->>B: 原样返回
```

- 后端路径没有 `/api` 前缀时，加 `rewrite: (p) => p.replace(/^\/api/, "")`  
- 代理只在 `vite dev` 生效；`vite build` 产出的静态文件里没有它  
- 请求 502 / ECONNREFUSED：先确认后端真的在 8080 上监听  

生产一般由 Nginx / 网关反代，不依赖 Vite proxy。

## 3. 其它常用项

| 项 | 用途 |
|----|------|
| `base` | 部署在子路径时，如 `/admin/` |
| `build.outDir` | 输出目录，默认 `dist` |
| `envPrefix` | 默认只暴露 `VITE_` 开头变量 |

## 小结

- 别名 `@` → `src`  
- 联调跨域用 `server.proxy`  
- 子路径部署记得 `base`  

返回：[[04-前端开发/00-索引|索引]]
