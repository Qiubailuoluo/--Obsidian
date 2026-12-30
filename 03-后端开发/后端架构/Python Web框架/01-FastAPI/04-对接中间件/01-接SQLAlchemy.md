> 上一篇：[[00-总览]]  
> 数据库原理 → 中间件。本篇只写接到 FastAPI（SQLAlchemy 2.x）。

# 1. 定位

用 **SQLAlchemy** 访问关系库。开发可用 SQLite；生产常用 PostgreSQL / MySQL，换连接串即可。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `sqlalchemy`；PostgreSQL 另加驱动（如 `psycopg[binary]`） |
| 配置 | `DATABASE_URL` |
| 会话 | `Session` / `sessionmaker`；请求结束关闭 |
| 模型 | `DeclarativeBase` 子类 |

# 3. 依赖

```powershell
pip install sqlalchemy
# PostgreSQL 示例：
# pip install "psycopg[binary]"
```

# 4. 引擎与会话

```python
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = "sqlite:///./app.db"  # 生产用环境变量

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},  # 仅 SQLite 需要
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

# 5. 模型与建表

```python
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(128))


Base.metadata.create_all(bind=engine)  # 入门可用；正式项目用 Alembic 迁移
```

# 6. 接到路由

```python
from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

app = FastAPI()


@app.get("/users/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db)) -> dict:
    user = db.get(User, user_id)
    if user is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="not found")
    return {"id": user.id, "username": user.username}
```

# 7. 流程与验证

```text
请求 → Depends(get_db) 打开 Session → 路由用 db → finally 关闭
```

1. 启动后插入一条用户（脚本或临时接口）  
2. `GET /users/{id}` 能读到  
3. 换 `DATABASE_URL` 指向 PostgreSQL 后同样能通  

# 8. 小结

- 会话经 `Depends(get_db)` 注入，勿在路由里长期挂全局 Session  
- SQLite 便于本地；生产换 URL + 驱动  
- 表结构演进用 **Alembic**，勿长期依赖 `create_all`  

返回：[[00-总览]]
