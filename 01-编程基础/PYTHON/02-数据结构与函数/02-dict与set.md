> 上一篇：[[01-list与tuple]]  

# 1. 字典 dict：键 → 值

```mermaid
flowchart LR
  k1[alice] --> v1[90]
  k2[bob] --> v2[85]
```

```python
scores = {"alice": 90, "bob": 85}
print(scores["alice"])
print(scores.get("tom", 0))  # 没有键时给默认值，避免 KeyError

scores["cindy"] = 78
scores["bob"] = 88
del scores["alice"]

for name, score in scores.items():
    print(name, score)

print(list(scores.keys()))
print(list(scores.values()))
```

| 写法 | 描述 |
|------|------|
| `d[k]` | 取值；没有 → `KeyError` |
| `d.get(k, 默认)` | 更安全 |
| `d[k] = v` | 新增或覆盖 |
| `items()` | 遍历键值对 |

键通常用不可变类型（字符串、数字、元组）。

# 2. 集合 set：去重、成员判断快

```python
tags = {"python", "python", "fastapi"}
print(tags)

a, b = {1, 2, 3}, {2, 3, 4}
print(a | b, a & b, a - b)  # 并、交、差
```

没有下标；不能 `tags[0]`。

# 3. 小结

- 按名字查 → dict；只要唯一一堆东西 → set。

下一篇：[[03-推导式]]  
返回：[[00-总览]]
