> 本页用两种方式加载数据：①`TensorDataset` 最快；② 自定义 `Dataset` 最通用（未来读图片/大文件都用它）。

## 可运行实战 A：TensorDataset + DataLoader（每行注释）

先安装：

```powershell
pip install torch
```

新建 `dataloader_tensor.py`：

```python
import torch  # 导入 PyTorch
from torch.utils.data import DataLoader, TensorDataset  # 导入张量数据集与加载器

torch.manual_seed(0)  # 固定种子

X = torch.randn(120, 4)  # 120 条样本，每条约 4 个特征
y = (X[:, 0] + X[:, 1] > 0).long()  # 简单规则生成标签 0/1

ds = TensorDataset(X, y)  # 把特征与标签“打包”为数据集

# Windows 上训练脚本常见写法：num_workers=0 避免多进程问题
loader = DataLoader(
    ds, batch_size=16, shuffle=True, num_workers=0, drop_last=False
)

for batch_x, batch_y in loader:  # 按批次迭代
    print("batch_x.shape", batch_x.shape)  # 一般是 [16,4]
    print("batch_y.shape", batch_y.shape)  # 一般是 [16]
    break  # 只看第一批
```

## 可运行实战 B：自定义 Dataset（每行注释）

新建 `dataloader_custom.py`：

```python
import torch  # 导入 PyTorch
from torch.utils.data import Dataset, DataLoader  # 导入基类与加载器

class MyDataset(Dataset):  # 继承 Dataset
    def __init__(self, n: int) -> None:  # 构造函数
        self.n = n  # 数据条数
        self.x = torch.randn(n, 3)  # 随机造特征
        self.y = (self.x.sum(dim=1) > 0).long()  # 用求和规则造标签

    def __len__(self) -> int:  # 告诉 DataLoader 一共有多少条
        return self.n  # 返回条数

    def __getitem__(self, i: int):  # 告诉 DataLoader 第 i 条怎么取
        return self.x[i], self.y[i]  # 返回单条 (x, y)

ds = MyDataset(50)  # 构造 50 条数据
loader = DataLoader(ds, batch_size=8, shuffle=True, num_workers=0)  # 造 loader

x0, y0 = ds[0]  # 也可以直接下标取单条
print("single x0", x0.shape, "y0", y0.item())  # 单条 x 是向量

for bx, by in loader:  # 批次迭代
    print("bx", bx.shape, "by", by.shape)  # 看 batch 形状
    break
```

## 如何运行与验证

```powershell
python dataloader_tensor.py
python dataloader_custom.py
```

## 逐行解读

- `TensorDataset`：你已经有 `X`/`y` 张量时，最快最省事。
- `__getitem__`：是 Dataset 的“取数接口”，`DataLoader` 会不断调用它拼 batch。

## 常见报错

- 维度不一致：`batch_x` 的列数与模型第一层 `in_features` 对不上。
- Windows 多卡/多进程坑：脚本入口建议 `if __name__ == "__main__":` 再启动 DataLoader 多进程（高阶；初学先 `num_workers=0`）。

## 练习

- 把 `drop_last=True`，观察最后一批是否变完整 batch。
- 把 `shuffle` 开/关各跑一次，看同一 epoch 的 batch 内容是否不同。

## 验收清单

- [ ] 能说明 `Dataset` 与 `DataLoader` 各自负责什么。
- [ ] 能打印出一个 batch 的 `shape` 并解释每维含义。

## 小结

- Dataset 负责「第 i 条是什么」，DataLoader 负责分批、打乱、并行加载
- 数据已在内存用 TensorDataset，读文件、图片用自定义 Dataset
- 先打印一个 batch 的 shape，确认每一维的含义

返回：[[07-AI与AI编程/AI+/模型训练/00-索引|模型训练]]
