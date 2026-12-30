> 上一篇：[[01-类与对象]]  

# 1. 继承：是一种

```mermaid
flowchart TB
  Animal --> Dog
  Animal --> Cat
```

```python
class Animal:
    def speak(self) -> str:
        return "..."

class Dog(Animal):
    def speak(self) -> str:
        return "wang"

class Cat(Animal):
    def speak(self) -> str:
        return "miao"

animals: list[Animal] = [Dog(), Cat()]
for a in animals:
    print(a.speak())  # 多态：同一句 speak，表现不同
```

真有「是一种」再用继承。只是「里面有一个」→ 组合（对象里再挂一个对象），往往更简单。

# 2. dataclass：一堆字段

```python
from dataclasses import dataclass

@dataclass
class TodoItem:
    title: str
    done: bool = False

    def finish(self) -> None:
        self.done = True

item = TodoItem(title="学 Python")
item.finish()
print(item)
```

自动生成 `__init__`、好看的打印等，少写样板代码。

# 3. 小结

- 继承表「是一种」；字段模型优先 `dataclass`。

下一篇：[[03-类型标注]]  
返回：[[00-总览]]
