# 1. Widget 是什么

几乎所有界面节点都是 **Widget**（一份配置）。框架据此创建 Element / RenderObject 去做布局和绘制。

```text
改状态 → 重建相关 Widget 子树 → 对比更新 → 屏幕变化
```

父给子的是**约束**（最大宽高）；子回报自己的尺寸。溢出（黄黑条纹）= 子在约束里放不下。

# 2. 无状态与有状态

**StatelessWidget**：只靠构造参数。  
**StatefulWidget**：可变数据放在 `State`，`setState` 触发重建。

```dart
class CounterPage extends StatefulWidget {
  const CounterPage({super.key});
  @override
  State<CounterPage> createState() => _CounterPageState();
}

class _CounterPageState extends State<CounterPage> {
  int _count = 0;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('计数')),
      body: Center(
        child: Text('count=$_count', style: Theme.of(context).textTheme.headlineMedium),
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: () => setState(() => _count++),
        child: const Icon(Icons.add),
      ),
    );
  }
}
```

规则：只在 `State` 里改自己的字段，并且用 `setState` 包住修改；不要在 `build` 里发起网络请求（放到 `initState` 或按钮回调，见异步篇）。

# 3. 常用布局

| Widget | 作用 |
|--------|------|
| `Row` / `Column` | 横 / 竖排 |
| `Expanded` / `Flexible` | 在 Flex 里分剩余空间 |
| `Padding` / `SizedBox` | 间距、固定宽高 |
| `Container` | 颜色、圆角、边距的便利盒 |
| `Stack` + `Positioned` | 叠放 |
| `ListView` | 可滚动；长列表用 `.builder` |
| `SafeArea` | 避开刘海、底部横条 |
| `SingleChildScrollView` | 单子可滚，防小屏溢出 |

```dart
SafeArea(
  child: Padding(
    padding: const EdgeInsets.all(16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        const Text('标题', style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        Row(
          children: [
            const Expanded(child: Text('左边占满剩余')),
            FilledButton(onPressed: () {}, child: const Text('按钮')),
          ],
        ),
        const SizedBox(height: 12),
        Expanded(
          child: ListView.builder(
            itemCount: 30,
            itemBuilder: (context, index) {
              return ListTile(
                leading: CircleAvatar(child: Text('$index')),
                title: Text('第 $index 项'),
                onTap: () {},
              );
            },
          ),
        ),
      ],
    ),
  ),
)
```

`Column` 里再塞无限高的 `ListView` 会冲突 → 给 `ListView` 包 `Expanded`，或用 `shrinkWrap`（短列表才合适）。

# 4. 输入与基础交互

```dart
final controller = TextEditingController();

TextField(
  controller: controller,
  decoration: const InputDecoration(
    labelText: '用户名',
    border: OutlineInputBorder(),
  ),
);

// State.dispose 里：
controller.dispose();
```

按钮：`FilledButton` / `TextButton` / `IconButton`。  
提示：`ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('ok')));`

# 5. 和 Vue 对照

| Vue | Flutter |
|-----|---------|
| `.vue` 组件 | Widget 类 |
| `ref` + 模板 | `State` + `setState`（跨页见状态篇） |
| HTML 模板 | 嵌套的 Dart Widget |
| CSS | 约束 + `Theme` + 各参数 |

# 6. 小结

- UI = Widget 树；本地可变状态用 `StatefulWidget`  
- 布局先熟 Row/Column/Expanded/ListView.builder  
- 溢出先查「无限高度套无限高度」  

下一篇：[[03-导航与路由]]  
返回：[[04-前端开发/00-索引|04-前端开发]]
