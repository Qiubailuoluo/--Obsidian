> 上一篇：[[01-总览]]  
> 目标：会写 Lambda / 方法引用，认识常用函数式接口；
> 匿名类对照见 [[01-编程基础/JAVA/基础篇/04-面向对象/07-内部类]]。

# 1. 从匿名类到 Lambda

函数式接口 = **有且仅有一个抽象方法**的接口（可用 `@FunctionalInterface` 标注自检）。

```java
// 匿名内部类
Runnable r1 = new Runnable() {
    @Override 
    public void run() { System.out.println("hi"); }
};

// Lambda（参数) -> 体
Runnable r2 = () -> System.out.println("hi");
```

- 语法：`(参数) -> 表达式` 或 `(参数) -> { 语句; }`。
- 参数类型常可省略（靠目标类型推断）；单参数可省括号：`s -> s.length()`。
- Lambda **不是**内部类语法糖的全部等价物（`this` 指向外层实例，无独立 shadow）。

# 2. 常用函数式接口

| 接口 | 抽象方法直觉 | 例子 |
|------|--------------|------|
| `Predicate<T>` | `T → boolean` | 过滤条件 |
| `Function<T,R>` | `T → R` | 映射转换 |
| `Consumer<T>` | 消费 `T`，无返回 | `forEach` |
| `Supplier<T>` | 无参产出 `T` | 延迟创建、`orElseGet` |
| `UnaryOperator<T>` | `T → T` | 同类型变换 |
| `BiFunction<T,U,R>` | 二元函数 | 合并 |

```java
Predicate<String> startsT = s -> s.startsWith("T");
Function<String, Integer> len = String::length;
Consumer<String> print = System.out::println;
Supplier<List<String>> factory = ArrayList::new;
```

自己写回调接口时：保持**单一抽象方法**，便于调用方传 Lambda。

# 3. 方法引用 `::`

当 Lambda **只是调用已有方法**时，可写成方法引用：

| 形式 | 例子 |
|------|------|
| 静态方法 | `Integer::parseInt` |
| 某类实例方法 | `String::length`（第一个参数当 `this`） |
| 特定对象实例方法 | `System.out::println` |
| 构造器 | `ArrayList::new` |

```java
list.stream().map(String::toUpperCase).forEach(System.out::println);
// 约等于 .map(s -> s.toUpperCase()).forEach(s -> System.out.println(s));
```

# 4. 变量捕获

- Lambda 可使用外层**局部变量**，但该变量必须是 **effectively final**（赋值后不再改）。
- 可读写外层实例字段（注意多线程时的可见性，进阶见并发章）。

```java
int factor = 2;
Function<Integer, Integer> mul = x -> x * factor; // OK
// factor = 3; // 若再改，上面 Lambda 编译失败
```

# 小结

- 先认目标类型（函数式接口），再写 `->` 或 `::`。
- 日常够用：`Predicate` / `Function` / `Consumer` / `Supplier`。
- 与匿名类：短逻辑用 Lambda；需要多方法或厚状态时仍用具名类。

# 自测

- 什么样的接口能用 Lambda？`Comparator` 为什么可以？
- `s -> s.length()` 和 `String::length` 何时等价？
- 为何 Lambda 里不能改被捕获的局部变量？

下一篇：[[03-Stream]]
返回：[[01-编程基础/JAVA/00-总览/00-索引]] · [[01-总览]]
