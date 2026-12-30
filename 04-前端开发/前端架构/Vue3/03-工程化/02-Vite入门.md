# 1. 定位

Vue3 项目默认用 **Vite** 做开发服务器与生产打包（本库不以 Webpack 为主线）。

```text
源码 ──dev──► Vite 开发服（HMR）
源码 ──build──► dist/ 静态资源
```

# 2. 创建与启动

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

# 3. 和脚本的关系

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

# 4. 常见问题

| 现象 | 处理 |
|------|------|
| 端口占用 | `vite.config` 里改 `server.port`，或关占用进程 |
| 模板选错 | 重建时选 `vue-ts` / `vue` |
| 预览白屏 | 检查 `base` 与部署子路径是否一致 |

# 5. 小结

- 创建 → `dev` 开发 → `build` 出 `dist`  
- 本库 Vue 工程默认 Vite  

下一篇：[[03-Vite配置与代理]]  
返回：[[00-总览]]
