# 配置与对接总则

把外部系统接到 FastAPI。原理回 [[05-数据库与中间件/00-索引|05-数据库与中间件]]。  
口径：**要动哪 → 步骤 → 流程 → 验证**。密钥**不进 Git**。

## 总则：配置与密钥

| 位置 | 用途 |
|------|------|
| `.env`（本地，gitignore）/ 环境变量 | 密码、密钥 |
| 代码里的默认值 | 仅非敏感开发默认 |

可用 `pydantic-settings` 读环境变量；示例：

```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Pydantic v2 写法；v1 的 class Config 已弃用
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "sqlite:///./app.db"
    redis_url: str = "redis://127.0.0.1:6379/0"


settings = Settings()
```

## 主线到这里之后

| 去向 | 入口 |
|------|------|
| JWT / 统一异常等竖切 | [[03-JWT与统一异常\|03-JWT与统一异常]] |
| 包结构 | [[01-基础与工程结构\|01-基础与工程结构]] |

### 收束清单

| 项 | 标准 |
|----|------|
| 启动 | `uvicorn` 可起；`/docs` 可开 |
| 接口 | 路由 + Pydantic |
| 数据 | 至少接上 SQLAlchemy 或 Redis |
| 配置 | 密钥不在仓库 |

# 接SQLAlchemy

> 数据库原理 → 中间件。本篇只写接到 FastAPI（SQLAlchemy 2.x）。

## 1. 定位

用 **SQLAlchemy** 访问关系库。开发可用 SQLite；生产常用 PostgreSQL / MySQL，换连接串即可。

## 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `sqlalchemy`；PostgreSQL 另加驱动（如 `psycopg[binary]`） |
| 配置 | `DATABASE_URL` |
| 会话 | `Session` / `sessionmaker`；请求结束关闭 |
| 模型 | `DeclarativeBase` 子类 |

## 3. 依赖

```powershell
pip install sqlalchemy
# PostgreSQL 示例：
# pip install "psycopg[binary]"
```

## 4. 引擎与会话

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

## 5. 模型与建表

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

## 6. 接到路由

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

## 7. 流程与验证

```text
请求 → Depends(get_db) 打开 Session → 路由用 db → finally 关闭
```

1. 启动后插入一条用户（脚本或临时接口）  
2. `GET /users/{id}` 能读到  
3. 换 `DATABASE_URL` 指向 PostgreSQL 后同样能通  

## 8. 小结

- 会话经 `Depends(get_db)` 注入，勿在路由里长期挂全局 Session  
- SQLite 便于本地；生产换 URL + 驱动  
- 表结构演进用 **Alembic**，勿长期依赖 `create_all`  

# 接Redis

> 原理（类型、TTL、穿透等）→ 中间件 Redis。本篇只写接到 FastAPI。

## 1. 定位

缓存、限流计数、简易黑名单等。Python 常用 **`redis`** 异步或同步客户端；入门用同步即可。

## 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `redis` |
| 配置 | `REDIS_URL`（含密码时写在 URL 或单独字段） |
| 客户端 | 应用启动时建连；经 Depends 注入 |
| 业务 | `get` / `set` / `setex` 等 |

## 3. 依赖

```powershell
pip install redis
```

## 4. 客户端与依赖

```python
from collections.abc import Generator

import redis
from fastapi import Depends, FastAPI

REDIS_URL = "redis://127.0.0.1:6379/0"  # 生产用环境变量


def get_redis() -> Generator[redis.Redis, None, None]:
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    try:
        yield client
    finally:
        client.close()


app = FastAPI()


@app.get("/cache/{key}")
def read_cache(key: str, r: redis.Redis = Depends(get_redis)) -> dict:
    value = r.get(key)
    return {"key": key, "value": value}


@app.put("/cache/{key}")
def write_cache(key: str, value: str, r: redis.Redis = Depends(get_redis)) -> dict:
    r.setex(key, 60, value)  # 60 秒 TTL
    return {"ok": True}
```

生产可把客户端做成**单例**（lifespan 里创建/关闭），避免每请求建连；入门用上面写法先跑通。

## 5. lifespan 单例（推荐形态）

```python
from contextlib import asynccontextmanager

import redis
from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    yield
    app.state.redis.close()


app = FastAPI(lifespan=lifespan)


def get_redis_from_app() -> redis.Redis:
    return app.state.redis
```

## 6. 验证

1. 本机 Redis 已起  
2. `PUT /cache/foo?value=bar`（或 body，按你接口）  
3. `GET /cache/foo` 读到值；过期后为 `null`  

## 7. 小结

- URL / 密码走环境变量  
- `decode_responses=True` 时值是 `str`，联调更直观  
- 热路径注意 TTL，避免永久脏键  

返回：[[03-后端开发/00-索引|索引]]
