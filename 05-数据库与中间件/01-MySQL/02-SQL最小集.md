> 上一篇：[[01-实例与连接]]  
> 一张业务表怎么建，增删改查分别是哪类语句。

# 1. 三类语句

| 类别 | 干什么 | 例子 |
|------|--------|------|
| DDL | 改结构 | `CREATE TABLE` / `ALTER` / `DROP` |
| DML | 改数据 | `INSERT` / `UPDATE` / `DELETE` |
| DQL | 读数据 | `SELECT` |

本篇只求能写对。跑得快、走不走索引，是后面两篇的事。窗口函数本专栏不展开。

# 2. 建一张能用的表

后面索引、事务都拿订单举例，结构先定死：

```sql
CREATE TABLE t_order (
  id         BIGINT PRIMARY KEY,
  user_id    BIGINT NOT NULL,
  status     TINYINT NOT NULL,
  amount     DECIMAL(12,2) NOT NULL,
  created_at DATETIME NOT NULL,
  KEY idx_user_status_time (user_id, status, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

几条一开始就要有的习惯：

- 引擎写明 `InnoDB`，不要默默落到 MyISAM。
- 主键短且有序（自增或有序雪花），随机 UUID 当主键会打散页。
- 金额用 `DECIMAL`，不用 `FLOAT`。
- 状态用整数或枚举，查询条件会反复出现在索引里。

# 3. 增删改

```sql
INSERT INTO t_order (id, user_id, status, amount, created_at)
VALUES (1001, 7, 1, 99.00, NOW());

UPDATE t_order SET status = 2 WHERE id = 1001;

DELETE FROM t_order WHERE id = 1001;
```

`UPDATE` / `DELETE` 必须带能定位行的条件。条件若走不上索引，InnoDB 可能锁住远比你想象的多（锁篇再讲）。开发时先 `SELECT` 确认范围，再改。

# 4. 查：过滤、关联、聚合

执行顺序的直觉（和优化器实际可能重排不是一回事，但写 SQL 时按这个想）：

```text
FROM / JOIN  →  WHERE  →  GROUP BY  →  HAVING  →  SELECT  →  ORDER BY  →  LIMIT
```

```sql
SELECT u.id, u.name, COUNT(o.id) AS order_cnt
FROM t_user u
LEFT JOIN t_order o ON o.user_id = u.id
WHERE u.status = 1
GROUP BY u.id, u.name
HAVING COUNT(o.id) >= 3
ORDER BY order_cnt DESC
LIMIT 20;
```

- `JOIN` 的 ON 字段两侧都要能用上索引，否则是两张表的笛卡尔再过滤。
- `WHERE` 滤行，`HAVING` 滤分组。能在 WHERE 里写的不要拖到 HAVING。
- `LIMIT` 只截结果，不减少前面的扫描。深翻页（`LIMIT 100000, 20`）会愈翻愈慢，设计篇用主键游标收。

# 5. 常见坑

- `SELECT *`：把不需要的列也读出来，后面还容易迫使回表。
- JOIN 条件缺失：行数爆炸，看起来像「偶发重复」。
- `GROUP BY` 漏列：MySQL 5.7+ 严格模式下会直接报错，这是好事。
- 用字符串列去比数字：隐式转换，索引作废。

# 小结

- DDL 定结构，DML 改行，DQL 读行。
- 表要声明引擎、字符集、主键；金额与状态选对类型。
- 会写 WHERE / JOIN / GROUP BY / LIMIT，就可以看「这条语句在实例里怎么走」。

下一篇：[[03-查询怎么执行]]  
返回：[[05-数据库与中间件/00-索引|05-数据库与中间件]]
