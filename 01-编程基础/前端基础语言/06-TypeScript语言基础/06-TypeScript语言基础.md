# 本章地图

## 1. 这一章在干什么

**TypeScript**（常写成 TS）是**带类型说明的 JS**。浏览器跑的仍是编出来的 JS。`.ts` 里的类型给人和检查工具看。

## 2. 演示对照

| 顺序 | 笔记 | 演示 |
|------|------|------|
| 1 | [[#类型长什么样\|类型长什么样]] | `演示/01-对照.html`（可打开）+ `演示/greet.ts`（只读） |
| 2 | [[#联合与边界\|联合与边界]] | 同上，对照 `greet.ts` 里的 `interface` |

# 类型长什么样

> 打开 `演示/01-对照.html`，应看到「你好，学员」。再用编辑器打开 `演示/greet.ts`。

## 1. 冒号后面是形状

```ts
function greet(name: string): string {
  return "你好，" + name;
}
```

| 写法 | 描述 |
|------|------|
| `name: string` | 参数必须是文字 |
| `): string` | 返回值也是文字 |
| `number` / `boolean` | 数字 / 真假 |
| `string[]` | 文字组成的数组 |
| `interface User` | 给一种对象起名字，列出有哪些字段 |

```ts
interface User {
  id: number;
  name: string;
}
const u: User = { id: 1, name: "Ada" };
```

`greet(1)` 在检查阶段就会报错，还没跑到浏览器。

## 2. 小结

- 看到 `: User`、`interface`：在描述数据长什么样。  
- html 能出「你好，学员」，`.ts` 能对上函数和 `User`，这篇过了。

# 联合与边界

## 1. 两种结果里选一种

接口经常「成功带列表」或「失败带一句话」：

```ts
type Result =
  | { ok: true; data: string[] }
  | { ok: false; message: string };

function print(r: Result) {
  if (r.ok) {
    console.log(r.data.join(", "));
  } else {
    console.log(r.message);
  }
}
```

`if (r.ok)` 之后，检查工具知道走的是哪一支。Vue 里「用户可能还没有」常写成 `User | null`。

## 2. 和运行时的边界

| 说法 | 描述 |
|------|------|
| `any` | 关掉检查，初学少用 |
| 编译过了仍可能运行错 | 例如接口其实没返回 `name`。类型不是运行时再验一遍 |
| `<script setup lang="ts">` | Vue 里还是这些语法 |

## 3. 小结

- 联合：`ok` 为真或假，字段不一样。  
- 类型拦的是「你本地写错」，拦不住「服务器给错数据」。

返回：[[01-编程基础/前端基础语言/00-索引|索引]]
