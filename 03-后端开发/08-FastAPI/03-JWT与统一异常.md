# JWT 概念与流程

## 1. 要解决什么

HTTP 无状态：每个请求默认不知道「是谁」。  
常见做法：登录成功签发 **JWT**，客户端之后在 `Authorization: Bearer <token>` 携带。

## 2. 流程

```mermaid
sequenceDiagram
  participant C as 客户端
  participant L as 登录接口
  participant D as 鉴权Depends
  participant API as 业务接口

  C->>L: 用户名密码
  L-->>C: access_token
  C->>D: 业务请求 + Bearer
  D->>D: 验签与过期
  alt 无效
    D-->>C: 401
  else 有效
    D->>API: 注入 user_id
    API-->>C: 200
  end
```

| 状态 | 含义 |
|------|------|
| 401 | 未登录 / Token 无效 |
| 403 | 已登录但无权限 |

## 3. 零件

| 零件 | 作用 |
|------|------|
| 密码哈希（如 bcrypt） | 入库不明文 |
| 签发函数 | 写入 sub、exp，用密钥签名 |
| Depends | 解析 Header、校验、注入用户 |
| 白名单 | 登录、`/docs` 等可不验 |

密钥只放环境变量。Payload 可被解码 → 勿放密码。

# JWT 实现

## 1. 依赖

```powershell
pip install "python-jose[cryptography]" passlib bcrypt
```

（也可用 `PyJWT`；选一种锁版本即可。）

## 2. 配置

```python
import os

JWT_SECRET = os.environ["JWT_SECRET"]  # 禁止写死进仓库
JWT_ALG = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))
```

## 3. 签发与解析

```python
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt


def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": str(user_id), "exp": expire},
        JWT_SECRET,
        algorithm=JWT_ALG,
    )


def parse_user_id(token: str) -> int:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
        return int(payload["sub"])
    except (JWTError, KeyError, ValueError) as exc:
        raise ValueError("invalid token") from exc
```

## 4. 登录（示意）

```python
from fastapi import APIRouter, HTTPException
from passlib.context import CryptContext
from pydantic import BaseModel

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    username: str
    password: str


def find_user_by_username(username: str):
    raise NotImplementedError("接数据库后实现")


@router.post("/login")
def login(body: LoginIn) -> dict[str, str]:  # 账号密码走请求体，不进 URL
    user = find_user_by_username(body.username)
    if user is None or not pwd.verify(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="bad credentials")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}
```

注册：`pwd.hash(raw)` 再入库。

## 5. 鉴权 Depends

```python
from fastapi import Depends, Header, HTTPException


def get_current_user_id(authorization: str | None = Header(default=None)) -> int:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="unauthorized")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return parse_user_id(token)
    except ValueError:
        raise HTTPException(status_code=401, detail="unauthorized") from None


@router.get("/orders/mine")
def my_orders(user_id: int = Depends(get_current_user_id)) -> dict[str, int]:
    return {"user_id": user_id}
```

`/docs`、`/openapi.json`、`/auth/login` 勿强制 Depends；需要时在网关或中间件做路径白名单。

## 6. 自检

- 密码错 → 无 token  
- 无 Bearer 调受保护接口 → 401  
- 合法 token → `user_id` 正确  

# 异常体系

## 1. 为什么要统一

没有统一出口时：有的返回字符串、有的只抛栈、有的结构不同；前端无法依赖稳定字段。

**做法**：约定一种 `code / message / data`（或团队等价形状）；业务只抛有意义的异常；在 `exception_handler` 转成 JSON。

## 2. 三类错误

```mermaid
flowchart TB
  ex[异常] --> t{类型}
  t -->|请求体校验| v[422 字段提示]
  t -->|BizError| b[业务码加文案]
  t -->|其它 Exception| s[通用内部错误加日志]
  t -->|未登录| a[Depends 或中间件 401]
```

| 类型 | 谁产生 | 给前端 |
|------|--------|--------|
| 校验失败 | Pydantic / FastAPI | 哪个字段不对（默认可已是 422） |
| 业务失败 | service 抛 BizError | 「库存不足」等 |
| 系统失败 | 未预料异常 | 「内部错误」 |
| 未登录 | 鉴权 Depends | 401 |

## 3. 响应形状（约定一种）

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

失败：非 0 + `message`。HTTP 状态与 `code` 的对应关系在项目内统一即可。

# 异常与统一响应实现

## 1. 业务异常

```python
class BizError(Exception):
    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)
```

service：`raise BizError(40400, "订单不存在")`

## 2. 统一包装

```python
from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class Result(BaseModel, Generic[T]):
    code: int = 0
    message: str = "ok"
    data: T | None = None

    @classmethod
    def ok(cls, data: T | None = None) -> "Result[T]":
        return cls(code=0, message="ok", data=data)

    @classmethod
    def fail(cls, code: int, message: str) -> "Result[Any]":
        return cls(code=code, message=message, data=None)
```

## 3. exception_handler

```python
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

log = logging.getLogger(__name__)
app = FastAPI()


@app.exception_handler(BizError)
async def on_biz(_: Request, exc: BizError) -> JSONResponse:
    body = Result.fail(exc.code, exc.message)
    status = exc.code // 100  # 40400 → 404，40100 → 401
    if not 400 <= status < 600:
        status = 400
    return JSONResponse(status_code=status, content=body.model_dump())


@app.exception_handler(RequestValidationError)
async def on_valid(_: Request, exc: RequestValidationError) -> JSONResponse:
    msg = "; ".join(
        f"{'.'.join(str(x) for x in e.get('loc', ()))}: {e.get('msg')}"
        for e in exc.errors()
    )
    body = Result.fail(42200, msg or "validation error")
    return JSONResponse(status_code=422, content=body.model_dump())


@app.exception_handler(Exception)
async def on_other(_: Request, exc: Exception) -> JSONResponse:
    log.exception("unhandled")
    body = Result.fail(50000, "内部错误")
    return JSONResponse(status_code=500, content=body.model_dump())
```

注意：过宽的 `Exception` 处理器会盖住部分框架行为；团队可只捕获明确基类。鉴权 401 仍可由 `HTTPException` 或 Depends 直接抛出。

## 4. 自检

1. 缺字段 → 统一校验错误体  
2. `BizError` → 业务码 + 文案  
3. 故意抛 `RuntimeError` → 通用内部错误，日志有栈  

返回：[[03-后端开发/00-索引|索引]]
