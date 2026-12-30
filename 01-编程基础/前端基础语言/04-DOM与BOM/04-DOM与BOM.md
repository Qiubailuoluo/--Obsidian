# 本章地图

## 1. 这一章在干什么

页面画好之后，JS 还能**改树上的零件**（字、class、删一行）。这棵树常叫 **DOM**。  
窗口、当前网址、本机小仓库常叫 **BOM**。Vue 最后也是在改 DOM，只是少手写。

## 2. 演示对照

| 顺序 | 笔记 | 演示 |
|------|------|------|
| 1 | [[#找节点\|找节点]] | `演示/01-改字.html` |
| 2 | [[#点击\|点击]] | `演示/02-列表删除.html` |
| 3 | [[#网址与本地存\|网址与本地存]] | `演示/03-存储.html` |

# 找节点

> 打开 `演示/01-改字.html`，点按钮。

## 1. 找到零件再改

```js
const first = document.querySelector("#list li");
first.textContent = "已点";
first.classList.add("active");
```

| 词 | 描述 |
|----|------|
| `querySelector` | 按 CSS 选择器找**第一个**。`#list li`＝列表里第一项 |
| `querySelectorAll` | 找出一堆 |
| `textContent` | 读写纯文字 |
| `classList.add` | 加上一个 class，给 CSS 用 |
| `getElementById` | 只按 id 找，上一章用过 |

脚本要放在 `</body>` 前，或等页面解析完再查。太早执行会拿到空（`null`），再改就会报错。

## 2. 小结

- 先 `querySelector` 找到，再改 `textContent` / `classList`。  
- 演示第一项变黄且文字变成「已点」，这篇过了。

# 点击

> 打开 `演示/02-列表删除.html`。点「删」，整行应消失。

## 1. 监听放在父亲上

列表会变长。不要给每一个按钮单独绑一次。把耳朵放在整份列表上：

```js
document.querySelector("#list").addEventListener("click", function (e) {
  const btn = e.target.closest(".del");
  if (!btn) return;
  btn.closest("li").remove();
});
```

| 词 | 描述 |
|----|------|
| `addEventListener` | 发生某件事时跑这块函数。这里听 `click`（点击） |
| `e.target` | 真正点到的那个零件 |
| `closest` | 从这一点往上找，最近的匹配 |
| `remove` | 从页面拿掉 |

点到的是「删」才删行；点到空白则什么都不做。

## 2. 小结

- 列表删除：父亲上一次 `addEventListener`。  
- 三行都能删掉，这篇过了。

# 网址与本地存

> 打开 `演示/03-存储.html`。保存名字后刷新，名字还应在。

## 1. 窗口给的能力

和「页面树」相对，这些是浏览器窗口带的：

| 词 | 描述 |
|----|------|
| `location.href` | 当前完整网址 |
| `location.assign` | 跳到另一个地址 |
| `localStorage.setItem` | 按名字存一段文字 |
| `localStorage.getItem` | 按名字取回来 |

关页或换域名后，同一浏览器、同一站点的 `localStorage` 往往还在。不是发给服务器。Vue 改地址栏（路由）底层也用窗口这类能力。

## 2. 小结

- 看现在在哪：`location.href`。  
- 本机记住一点偏好：`localStorage`。刷新后名字还在，这篇过了。

返回：[[01-编程基础/前端基础语言/00-索引|索引]]
