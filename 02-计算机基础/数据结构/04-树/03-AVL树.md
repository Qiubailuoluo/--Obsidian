> 上一篇：[[02-二叉搜索树]]

# 1. 为什么要平衡

BST 的速度来自高度。AVL 给每个结点加一条更严的规矩：

**平衡因子 BF = 左子树高 - 右子树高，只能是 -1、0、1。**

任意结点左右高度差不超过 1，整棵树高度就是 O(log n)，查找/插入/删除最坏也是 O(log n)。代价是插入删除后可能要**旋转**把差拉回 1 以内，旋转次数比红黑树多（更「严格」）。

# 2. 旋转：不改中序，只改形状

旋转是局部改指针，中序序列不变，所以仍然是 BST，只是把瘦高的子树压矮。

**右旋（LL）**：左孩子太高，把左孩子提上来。

```
    y              x
   / \            / \
  x   C    →     A   y
 / \                / \
A   B              B   C
```

```java
TreeNode rotateRight(TreeNode y) {
    TreeNode x = y.left;
    TreeNode b = x.right;
    x.right = y;
    y.left = b;
    return x; // 新的子树根
}
```

**左旋（RR）**对称：右孩子太高，右孩子上来。

```java
TreeNode rotateLeft(TreeNode x) {
    TreeNode y = x.right;
    TreeNode b = y.left;
    y.left = x;
    x.right = b;
    return y;
}
```

另外两种是「折一下再转」：

| 形态 | 含义 | 做法 |
|------|------|------|
| LL | 新结点在左孩子的左边 | 对当前结点右旋 |
| RR | 新结点在右孩子的右边 | 对当前结点左旋 |
| LR | 新结点在左孩子的右边 | 先对左孩子左旋，再对当前右旋 |
| RL | 新结点在右孩子的左边 | 先对右孩子右旋，再对当前左旋 |

记住口诀：**哪边沉，就把哪边的孩子提上来；折线先把孙子转到外侧，变成 LL 或 RR。**

四种形态按「插入 1、2、3 的不同顺序」各画一遍，失衡点都是最上面那个结点（BF = ±2）：

```mermaid
flowchart LR
    subgraph LL["LL：插 3,2,1"]
        direction TB
        a3((3)) --> a2((2)) --> a1((1))
    end
    subgraph RR["RR：插 1,2,3"]
        direction TB
        b1((1)) --> b2((2)) --> b3((3))
    end
    subgraph LR["LR：插 3,1,2"]
        direction TB
        c3((3)) --> c1((1)) --> c2((2))
    end
    subgraph RL["RL：插 1,3,2"]
        direction TB
        d1((1)) --> d3((3)) --> d2((2))
    end
    LL -- "对 3 右旋" --> OK
    RR -- "对 1 左旋" --> OK
    LR -- "对 1 左旋 → 变 LL<br/>再对 3 右旋" --> OK
    RL -- "对 3 右旋 → 变 RR<br/>再对 1 左旋" --> OK
    subgraph OK["结果都一样"]
        direction TB
        r2((2)) --> r1((1))
        r2 --> r3((3))
    end
```

四种情况殊途同归：**中间值当根，小的放左，大的放右**。中序始终是 1、2、3。

# 3. 插入时何时转

递归插入（同 BST）回来的路上，更新高度，看 BF：

- |BF| ≤ 1：不用转。
- BF = 2 且左子 BF ≥ 0：LL，右旋。
- BF = 2 且左子 BF < 0：LR，先左后右。
- BF = -2 且右子 BF ≤ 0：RR，左旋。
- BF = -2 且右子 BF > 0：RL，先右后左。

AVL 插入后沿着回来的路径最多转 O(1) 次就能恢复（一次单旋或一次双旋），整次插入仍 O(log n)。删除后可能沿途多次旋转，仍 O(log n)。

高度要存在结点上（或每次算，会慢）。示意：

```java
class AvlNode {
    int val, h;
    AvlNode left, right;
    AvlNode(int val) { this.val = val; }
}

int h(AvlNode t) {
    return t == null ? -1 : t.h;
}

void pull(AvlNode t) {
    t.h = 1 + Math.max(h(t.left), h(t.right));
}

int bf(AvlNode t) {
    return h(t.left) - h(t.right);
}
```

插入骨架（旋转函数把 `AvlNode` 当 `TreeNode` 用同一套指针改法）：

```java
AvlNode insert(AvlNode t, int x) {
    if (t == null) {
        return new AvlNode(x);
    }
    if (x < t.val) {
        t.left = insert(t.left, x);
    } else if (x > t.val) {
        t.right = insert(t.right, x);
    } else {
        return t;
    }
    pull(t);
    int b = bf(t);
    if (b > 1 && x < t.left.val) {          // LL
        return rotateRight(t);
    }
    if (b < -1 && x > t.right.val) {        // RR
        return rotateLeft(t);
    }
    if (b > 1 && x > t.left.val) {          // LR
        t.left = rotateLeft(t.left);
        return rotateRight(t);
    }
    if (b < -1 && x < t.right.val) {        // RL
        t.right = rotateRight(t.right);
        return rotateLeft(t);
    }
    return t;
}
```

# 4. 和红黑树怎么选印象

AVL 更矮更严，查找稍稳定；插入删除旋转更多。红黑树允许左右差到大约 2 倍高度，旋转更少，更适合「改比查多」的映射。Java `TreeMap` 选红黑不是因为 AVL 不能用，是改操作更便宜、实现成熟。

# 5. 典型题

题里很少让你手写 AVL，考的是「高度差」这条判据和「有序数组建平衡树」：

- **判平衡**：后序算高度，子树不平衡就返回 -1 一路上传。110. 平衡二叉树。
- **有序建树**：每次取中点当根，天然平衡。108. 将有序数组转换为二叉搜索树、1382. 将二叉搜索树变平衡。

# 小结

- AVL = BST + |左右高差| ≤ 1。
- 旋转保中序、压高度；四种失衡对应单旋或双旋。
- 插入删除都是 O(log n)，靠旋转维持，不是靠运气。

下一篇：[[04-红黑树]]  
返回：[[../00-总览/00-索引]]
