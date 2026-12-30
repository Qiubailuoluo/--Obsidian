> 上一篇：[[00-总览]]  

# 1. 列表 list：有序、可改

下标从 **0** 开始。

```mermaid
flowchart LR
  subgraph list [nums]
    i0["0: 10"]
    i1["1: 20"]
    i2["2: 30"]
  end
```

```python
nums = [10, 20, 30, 40]
print(nums[0], nums[-1])   # 第一个、最后一个
nums[1] = 99
nums.append(50)            # 末尾加
nums.insert(0, 5)          # 在下标 0 插入
print(nums)
print(len(nums), 20 in nums)
print(nums[1:3])           # 切片：下标 1、2（不含 3）
```

| 写法 | 描述 |
|------|------|
| `nums[i]` | 取 / 改一格 |
| `append` / `insert` | 追加 / 插入 |
| `len` / `in` | 长度 / 是否包含 |
| `nums[a:b]` | 切片得到新列表 |

越界 → `IndexError`。

# 2. 元组 tuple：有序、不可改

适合坐标、配置项等「凑齐就不变」的数据。

```python
point = (10, 20)
print(point[0], point[1])
# point[0] = 1  # TypeError
x, y = point    # 拆包
```

只有一个元素的元组要写逗号：`(1,)`。

# 3. 对照

| | list | tuple |
|--|------|-------|
| 可变 | 是 | 否 |
| 写法 | `[1, 2]` | `(1, 2)` |
| 典型用途 | 清单、缓冲 | 坐标、多返回值 |

# 4. 小结

- 要增删改 → list；固定几项 → tuple。

下一篇：[[02-dict与set]]  
返回：[[00-总览]]
