# 本章地图

## 1. 这一章在干什么

**JavaScript**（常写成 JS）让页面**会算、会等**。Vue 里 `<script>` 写的就是这种语言。  
本章不连真接口；「等」用 1 秒定时器演示。最后一篇认几种新写法：文件之间 `import` / `export`、一次取出多个值、取值前先问一声有没有。

## 2. 演示对照

| 顺序 | 笔记 | 演示 |
|------|------|------|
| 1 | [[#变量与函数\|变量与函数]] | `演示/01-计数.html` |
| 2 | [[#对象与数组\|对象与数组]] | `演示/02-对象.html` |
| 3 | [[#等一等\|等一等]] | `演示/03-等待.html` |
| 4 | [[#模块与简写\|模块与简写]] | `演示/04-简写.html` |

# 变量与函数

> 打开 `演示/01-计数.html`，点「点我」，数字应加 1。

## 1. 一段会跑的脚本

`<script>` 里写的是给浏览器执行的步骤，不是再画一个标签。

```html
<button type="button" id="btn">点我</button>
<p id="out">0</p>
<script>
  let n = 0;
  const out = document.getElementById("out");
  document.getElementById("btn").onclick = function () {
    n = n + 1;
    out.textContent = n;
  };
</script>
```

| 词 | 描述 |
|----|------|
| `let` | 可以再改的名字（这里的 `n`） |
| `const` | 这个名字不能再指向别的东西（`out` 一直是那个段落） |
| `function` | 一块可反复调用的步骤 |
| `===` | 两边值和类型都相同才算相等。少用 `==` |
| `var` | 老写法，新项目少用 |

`document.getElementById`：按 `id` 找到页面上那个零件。改字用 `textContent`。点按钮用 `onclick`。这些和「改页面」那一章是同一套，这里先会用。

## 2. 小结

- `let` / `const` 是名字；`function` 是步骤。  
- 比较用 `===`。演示能点数，这篇过了。

# 对象与数组

> 打开 `演示/02-对象.html`，点按钮后两行分数都应变成 2。

## 1. 数字拷贝，对象共用

数字、一段文字，赋值是**抄一份**。  
花括号 `{ }` 这种**对象**、方括号 `[ ]` **数组**，赋值常常是**两个名字指同一份**。

```js
const a = { score: 1 };
const b = a;
b.score = 2;
// a.score 也是 2
```

演示就是这件事。以后改列表、改用户信息，要小心「以为拷贝了其实没拷」。

## 2. 函数还记得外面的变量

```js
function createCounter(start) {
  let count = start;
  return {
    inc() {
      count += 1;
      return count;
    },
  };
}
const c = createCounter(10);
c.inc(); // 11
```

`inc` 能改 `count`，外面不能直接写 `count`。别人代码里「做一个计数器交出去」就是这种。先认现象，不必背名字。

## 3. 小结

- 改了 `b`，`a` 一起变：同一份对象。  
- 函数能用到定义它时外面的 `let`，这是常见写法。

# 等一等

> 打开 `演示/03-等待.html`。点按钮：立刻出现「开始」，约 1 秒后变成「到了」。

## 1. 有的步骤不能当场算完

向服务器要数据时，结果不会立刻到。现代写法：

```js
async function loadUser(id) {
  const res = await fetch("/api/users/" + id);
  if (!res.ok) {
    throw new Error("HTTP " + res.status);
  }
  return await res.json();
}
```

| 词 | 描述 |
|----|------|
| `fetch` | 按网址去要一份数据（本章演示没用它，避免本地文件被拦） |
| `async` | 这个函数里允许写 `await` |
| `await` | 等到右边那件事结束，再往下走 |
| `.json()` | 把回包正文变成对象 |
| `res.ok` | 这次请求算不算成功（状态码一章细讲） |

演示用「等 1 秒」代替真接口，体会 `await` 后面的字会晚出来。

## 2. 打印顺序（见到就认）

```js
console.log("A");
setTimeout(() => console.log("B"), 0);
Promise.resolve().then(() => console.log("C"));
console.log("D");
// 顺序：A D C B
```

先把眼前的打印跑完，再跑「微任务」（`Promise`），再跑定时器。F12 控制台里自己贴这段也能看。

浏览器这样安排「等着的事」，叫**事件循环**：

```mermaid
flowchart TD
  A["执行眼前这段脚本<br/>（A、D 当场打印）"] --> B{"微任务队列<br/>有没有？"}
  B -- 有 --> C["全部跑完<br/>Promise.then、await 后面的代码（C）"]
  C --> B
  B -- 没有 --> D["必要时重画页面"]
  D --> E{"宏任务队列<br/>有没有？"}
  E -- 有 --> F["取出一个来跑<br/>setTimeout、点击回调（B）"]
  F --> B
  E -- 没有 --> G["空闲，等新事件"]
  G --> E
```

| 队列 | 描述 | 例子 |
|------|------|------|
| 微任务 | 眼前代码一跑完就清空，插队最快 | `Promise.then`、`await` 之后的那一行 |
| 宏任务 | 每轮只取一个，取之前先把微任务清空 | `setTimeout`、点击、网络回来的通知 |

所以 `setTimeout(..., 0)` 的 0 不是「马上」，而是「排到下一轮宏任务」。一段很长的同步计算会把整个循环卡住，页面点不动，就是这个原因。

## 3. 小结

- 看到 `async` / `await` / `fetch`：在等，不是同步算完。  
- 演示 1 秒后变字，这篇过了。

# 模块与简写

> 打开 `演示/04-简写.html`，点「跑一遍」，四行结果依次对应下面第 2～4 节。

## 1. 一个文件交出去，另一个文件拿进来

项目大了不会把所有代码塞进一个文件。每个 `.js` 文件是一个**模块**：自己决定把哪些东西交给别人用。

```js
// math.js：交出去
export function add(a, b) {
  return a + b;
}
export const PI = 3.14;
export default function hello() {
  return "hi";
}
```

```js
// main.js：拿进来
import hello, { add, PI } from "./math.js";
import { ref } from "vue";

add(1, 2); // 3
```

| 写法 | 描述 |
|------|------|
| `export` | 把这个名字交出去，别的文件才能用 |
| `export default` | 这个文件「最主要的那一个」，一个文件最多一个 |
| `import { add } from "./math.js"` | 按名字拿，花括号里的名字要和对方交出的一致 |
| `import hello from "./math.js"` | 拿 `default` 那一个，名字可以自己起 |
| `from "./..."` | 以 `./` 或 `../` 开头：项目里自己的文件 |
| `from "vue"` | 不带路径：装好的包（装包那一章细讲） |

Vue 文件里 `<script setup>` 第一行常是一串 `import`，就是这件事。

直接双击打开的 html 里写 `import` 往往会被浏览器拦住（本地文件不让这样加载），所以演示页不跑模块。到 Vite 项目里它就正常了。

## 2. 拆开：一次取出好几个值

```js
const user = { name: "小明", age: 18 };
const { name, age } = user;      // 按名字取
const [first, second] = [10, 20]; // 按位置取

function show({ name }) {         // 参数里直接拆
  return "你好，" + name;
}
```

| 写法 | 描述 |
|------|------|
| `const { name } = user` | 等于 `const name = user.name` |
| `const [a, b] = list` | 取第 1、第 2 个 |
| `const { name = "匿名" } = user` | 取不到时用默认值 |

## 3. 拼起：`...` 把内容摊开

三个点放在对象或数组前面，意思是「把里面的东西一个个摊出来」。

```js
const older = { ...user, age: 19 };  // 复制一份，再改 age
const all = [...listA, ...listB];    // 两个数组接起来
```

对象与数组那篇说过：`const b = a` 是两个名字指同一份。用 `{ ...a }` 才是复制出新的一份（只复制最外一层）。Vue 和 Pinia 里改列表、改表单，经常这样写。

## 4. 问一声 `?.` 和给默认 `??`

后端回来的数据常有空的字段。直接 `user.address.city`，如果 `address` 是空，会报错，整页白掉。

```js
const city = user.address?.city;   // address 为空就停下，得到 undefined
const shown = city ?? "未填写";     // 左边为空才用右边
```

| 写法 | 描述 |
|------|------|
| `a?.b` | `a` 是 `null` 或 `undefined` 时不再往下取，直接得到 `undefined` |
| `a?.()` | 有这个函数才调用 |
| `a ?? b` | `a` 是 `null` 或 `undefined` 才用 `b` |
| `a \|\| b` | 老写法：`a` 是 `0`、空字符串时也会用 `b`，数量为 0 会被误换掉 |

`null`＝明确写了「空」，`undefined`＝根本没给值。两者 `??` 都当作空。

## 5. 小结

- 文件之间用 `export` 交出、`import` 拿进；不带 `./` 的是装好的包。  
- `{ name } = user` 拆开取值，`{ ...user }` 复制再改。  
- 数据可能为空：取值用 `?.`，兜底用 `??`。演示四行都对，这篇过了。

返回：[[01-编程基础/前端基础语言/00-索引|索引]]
