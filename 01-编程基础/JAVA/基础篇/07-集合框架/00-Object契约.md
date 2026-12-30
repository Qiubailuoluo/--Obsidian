> 承接：[[01-编程基础/JAVA/基础篇/06-泛型/01-泛型]]  
> 本篇是集合章的前置：`HashMap` / `HashSet` 靠 `equals` 与 `hashCode` 判断「是不是同一个键」。

# Object：所有类的根

常用方法：

- `equals()`：逻辑相等
- `hashCode()`：哈希容器把对象分到哪个桶
- `toString()`：日志和调试输出
- `getClass()`：运行时类型，反射入口

# equals 与 hashCode

默认 `equals` 等价于 `==`（是不是同一个实例）。业务上要比「内容是否一样」时，需要重写。

规则：

- 重写 `equals()`，通常必须同步重写 `hashCode()`。
- 两个对象 `equals` 为 true，则 `hashCode` 必须相同；`hashCode` 相同不一定 `equals`。
- `equals` 应满足自反、对称、传递；比较时先判 `null`、再判类型。

```java
@Override
public boolean equals(Object o) {
    if (this == o) return true;
    if (o == null || getClass() != o.getClass()) return false;
    User user = (User) o;
    return id == user.id;
}

@Override
public int hashCode() {
    return Integer.hashCode(id);
}
```

不遵守这份契约的典型后果：同一个 `User` 放进 `HashMap` 当 key，再 `get` 时找不到。

`String` 已经正确重写了这对方法；比较字符串内容用 `equals`，
见 [[01-编程基础/JAVA/基础篇/03-三种引用/02-字符串]]。

不可变数据载体可优先考虑 `record`（自动生成 `equals` / `hashCode` / `toString`），
见 [[01-编程基础/JAVA/基础篇/09-现代写法/05-语言演进选讲]]。

# toString

DTO / 实体建议重写 `toString()`，排查日志更省时间。`record` 自带一份可读输出。

# 小结

- 进集合之前先记住：内容相等走 `equals`，哈希桶走 `hashCode`，两者必须一起改。
- 本篇不讲 List / Map 怎么选，那是下一篇。

下一篇：[[01-集合框架]]
返回：[[01-编程基础/JAVA/00-总览/00-索引]]
