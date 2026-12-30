> 上一篇：[[01-日志与命令行]]  
> 在已激活的 venv：`pip install pytest black ruff`

# 1. pytest

```text
project/
  math_utils.py
  test_math_utils.py
```

```python
# math_utils.py
def add(a: int, b: int) -> int:
    return a + b

# test_math_utils.py
from math_utils import add

def test_add():
    assert add(2, 3) == 5

def test_add_negative():
    assert add(-1, 1) == 0
```

```powershell
pytest
pytest -q
```

测试文件名建议 `test_*.py`，函数名 `test_…`。

# 2. black 与 ruff

```powershell
black .
ruff check .
```

| 工具 | 描述 |
|------|------|
| `black` | 统一格式（空格、换行） |
| `ruff` | 找未使用变量、危险写法等 |

# 3. 小结

- 小函数用测试锁行为。  
- 格式与静态检查进习惯即可。

返回：[[00-总览]] · [[../框架-总览/00-索引]]
