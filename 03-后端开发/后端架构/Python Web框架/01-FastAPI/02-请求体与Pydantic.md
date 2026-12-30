# 请求体与 Pydantic

# 1. 定位

POST/PUT 的 JSON 体用 **Pydantic 模型**声明字段与类型。FastAPI 负责解析、校验、生成文档。

# 2. 请求模型

```python
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI()


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)
    done: bool = False


@app.post("/todos", status_code=201)
def create_todo(todo: TodoIn) -> dict:
    return {"title": todo.title, "done": todo.done}
```

- 函数参数是 `BaseModel` 子类 → 从 **body** 读  
- 缺字段 / 类型错 / 违反 `Field` → 422  
- `status_code=201`：创建成功常用码  

# 3. 响应模型（可选但推荐）

```python
class TodoOut(BaseModel):
    id: int
    title: str
    done: bool


@app.post("/todos", response_model=TodoOut, status_code=201)
def create_todo(todo: TodoIn) -> TodoOut:
    return TodoOut(id=1, title=todo.title, done=todo.done)
```

`response_model`：过滤多余字段、写入 OpenAPI 响应形状。

# 4. 嵌套与列表

```python
class OrderIn(BaseModel):
    product_name: str
    amount: int = Field(gt=0)


@app.post("/orders")
def create_orders(items: list[OrderIn]) -> dict[str, int]:
    return {"count": len(items)}
```

# 5. 小结

- 入参用 `BaseModel`；约束用 `Field`  
- 出参可用 `response_model` 固定形状  
- 422 = 数据形状问题，不是业务规则失败  

下一篇：[[03-依赖注入与路由组织]]  
返回：[[00-总览]]
