> 上一篇：[[01-异常处理]]  

# 1. 文本：with 自动关门

```mermaid
flowchart LR
  open[open] --> use[读写]
  use --> close[自动 close]
```

```python
with open("note.txt", "w", encoding="utf-8") as f:
    f.write("hello python\n")
    f.write("第二行\n")

with open("note.txt", "r", encoding="utf-8") as f:
    for line in f:
        print(line.strip())
```

| 模式 | 描述 |
|------|------|
| `"r"` | 读（文件必须存在） |
| `"w"` | 写（覆盖；没有则创建） |
| `"a"` | 追加 |
| `encoding="utf-8"` | 中文推荐 |

# 2. pathlib + JSON

```python
from pathlib import Path
import json

path = Path("data.json")
data = {"name": "python", "ok": True, "scores": [1, 2]}
path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

obj = json.loads(path.read_text(encoding="utf-8"))
print(obj["name"], path.resolve())
```

| 词 | 描述 |
|----|------|
| `Path` | 路径对象 |
| `json.dumps` | 对象 → JSON 文本 |
| `json.loads` | JSON 文本 → 对象 |
| `ensure_ascii=False` | 中文不要被 `\uXXXX` |
| `indent=2` | 好看缩进 |

| 报错 | 常见原因 |
|------|----------|
| `FileNotFoundError` | 路径/文件名错 |
| `UnicodeDecodeError` | 编码不一致 |
| `JSONDecodeError` | 文件不是合法 JSON |

# 3. 小结

- 文件优先 `with`；配置/接口数据常用 JSON。

下一章：[[../05-面向对象与类型标注/00-总览]]  
返回：[[00-总览]]
