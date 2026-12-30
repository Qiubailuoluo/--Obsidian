> 上一篇：[[01-接SQLAlchemy]]  
> 原理（类型、TTL、穿透等）→ 中间件 Redis。本篇只写接到 FastAPI。

# 1. 定位

缓存、限流计数、简易黑名单等。Python 常用 **`redis`** 异步或同步客户端；入门用同步即可。

# 2. 要动哪

| 项 | 说明 |
|----|------|
| 依赖 | `redis` |
| 配置 | `REDIS_URL`（含密码时写在 URL 或单独字段） |
| 客户端 | 应用启动时建连；经 Depends 注入 |
| 业务 | `get` / `set` / `setex` 等 |

# 3. 依赖

```powershell
pip install redis
```

# 4. 客户端与依赖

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

# 5. lifespan 单例（推荐形态）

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

# 6. 验证

1. 本机 Redis 已起  
2. `PUT /cache/foo?value=bar`（或 body，按你接口）  
3. `GET /cache/foo` 读到值；过期后为 `null`  

# 7. 小结

- URL / 密码走环境变量  
- `decode_responses=True` 时值是 `str`，联调更直观  
- 热路径注意 TTL，避免永久脏键  

返回：[[00-总览]]
