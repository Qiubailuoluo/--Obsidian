# 1. 定位

**Vue CLI（Webpack）** 是上一代官方脚手架。新项目用 **Vite**；本篇只为读懂老仓库或迁移。

```text
Vue CLI / Webpack  ──迁移──►  Vite / ESM
```

# 2. 差异印象

| | Vue CLI | Vite |
|--|---------|------|
| 开发启动 | Webpack 编译感更重 | 原生 ESM，通常更快 |
| 配置 | `vue.config.js` | `vite.config.ts` |
| 现状 | 维护期 / 历史项目 | 新项目默认 |

# 3. 迁移思路

1. `npm create vite` 建同技术栈空壳  
2. 把 `src` 业务迁过去  
3. 把 `vue.config.js` 的 proxy、alias 迁到 `vite.config.ts`  
4. 环境变量：`VUE_APP_*` → `VITE_*`，读取改为 `import.meta.env`  
5. 跑通 `dev` / `build` 再删旧工程  

细节以官方迁移说明为准；不要两边混用两套构建。

# 4. 小结

- 新项目不选 Vue CLI  
- 老项目按「配置对照 + 环境变量前缀」迁到 Vite  

下一章：[[10-目录与分层|10-目录与分层]]  
返回：[[04-前端开发/00-索引|04-前端开发]]
