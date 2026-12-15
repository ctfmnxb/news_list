# 从登录到改密：读懂项目里的三个用户接口

登录成功后，客户端拿到一个 token。下次读取个人资料或修改密码时，客户端把 token 放进请求头，后端据此找出一条具体的 `User` 记录。两个接口共享这一步，随后各自决定怎样使用这个用户对象。

| 接口 | 客户端提供什么 | 成功后得到什么 |
| --- | --- | --- |
| `POST /api/user/login` | JSON 中的 `username`、`password` | `data.token` 和 `data.userInfo` |
| `GET /api/user/info` | `Authorization` 请求头 | `data` 中的个人资料 |
| `PUT /api/user/password` | 同一请求头，加上包含新旧密码的 JSON | 成功消息，`data` 为 `null` |

## 一、获取用户信息：路由里的 user 从哪里来

```python
@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    return success_response(
        message="获取成功",
        data=UserInfoResponse.model_validate(user),
    )
```

这段代码位于 [routers/users.py](routers/users.py)。文件顶部定义了路由前缀 `/api/user`，[main.py](main.py) 又用 `include_router` 挂载了这个路由，所以完整地址是 `GET /api/user/info`。

**先看函数参数。** `user: User` 标明路由期望拿到的对象类型，`Depends(get_current_user)` 则告诉 FastAPI 如何取得它。客户端只需发送请求头，无需提供用户 ID。FastAPI 先执行认证依赖，把它返回的用户对象赋给 `user`，然后才执行路由函数体。如果依赖抛出异常，这次请求会提前结束。

**再看返回值。** `User` 是映射到数据库表的 SQLAlchemy 对象，`UserInfoResponse` 是面向客户端的 Pydantic 模型。它通过 `ConfigDict(from_attributes=True)` 启用属性读取，所以 `model_validate(user)` 可以读取 `user.id`、`user.username` 等属性并校验类型。模型自己声明了 `id` 和 `username`，还从 `UserInfoBase` 继承了 `nickname`、`avatar`、`gender` 和 `bio`。这四项允许为空。数据库中的密码哈希和手机号均未被选入这份响应。[响应模型](schemas/users.py) · [用户表映射](models/users.py)

最后，`success_response` 把模型放入 `data`，用 `jsonable_encoder` 转成可编码的数据，再构造 `JSONResponse`。因此前端读昵称时取 `data.nickname`。下面是一份示例响应。[响应封装](utils/response.py)

```json
{
  "code": 200,
  "message": "获取成功",
  "data": {
    "id": 7,
    "username": "reader",
    "nickname": "小读者",
    "avatar": null,
    "gender": "unknown",
    "bio": null
  }
}
```

## 二、验证登录状态：从密码登录到凭 token 找回用户

### 登录时怎样签发 token

1. 登录路由接收 `UserRequest`，把用户名和密码传给 `authenticate_user`。该函数按用户名查询 `User`，再用 `verify_password(提交的密码, user.password)` 校验。用户名不存在或密码不匹配都返回 `None`，路由统一抛出 401「用户名或密码错误」。
2. 验证成功后，`create_token(db, user.id)` 用 `str(uuid.uuid4())` 生成随机字符串，把到期时间设为当前时间加七天。用户身份、令牌值与到期时间的对应关系保存在 `user_token` 表中。后续验证依赖查表，不需要解码 token 中的字段。
3. 函数按 `UserToken.user_id` 查找已有记录。首次签发会添加一行并立即提交。已有记录时，函数在原对象上更新 `token` 和 `expires_at`，由 `get_db` 在请求正常结束时提交。更新落库后，上一次登录拿到的字符串就无法匹配这一行了。[登录与令牌签发](crud/users.py) · [会话依赖](config/db_conf.py)

### 后续请求怎样解析 token

客户端把登录响应的 `data.token` 填入请求头，格式为 `Authorization: Bearer <token>`。其中尖括号和占位词需替换为实际令牌值。

```python
async def get_current_user(
    authorization: str = Header(..., alias="Authorization"),
    db: AsyncSession = Depends(get_db),
):
    tk = authorization.replace("Bearer ", "")
    user = await users.get_user_by_token(db, tk)
    if not user:
        raise HTTPException(status_code=401, detail="无效令牌或者已过期")
    return user
```

`Header(...)` 将请求头声明为必填项，`alias` 指定读取的名称。缺少整个请求头时，FastAPI 默认返回 422。存在该头时，当前代码用大小写敏感的字符串替换移除 `Bearer `（包含末尾空格），再把结果送去匹配数据库。这里没有独立的前缀格式校验，直接传入能与数据库匹配的裸 token 也会通过。[认证依赖](utils/auth.py)

### 为什么要查两次数据库

第一次查询回答「这个 token 属于哪位用户，是否还有效」，第二次查询取得该用户的完整 ORM 对象。按当前源码缩写如下。[get_user_by_token](crud/users.py)

```python
res = await db.execute(select(UserToken).where(UserToken.token == tk))
db_token = res.scalar_one_or_none()
if db_token is None or db_token.expires_at < datetime.now():
    return None

res = await db.execute(select(User).where(User.id == db_token.user_id))
return res.scalar_one_or_none()
```

- `select(...).where(...)` 构造查询，`await db.execute(...)` 才执行数据库操作。`scalar_one_or_none()` 从此次结果取出单个 ORM 对象，零行返回 `None`，若有多行则抛出异常。这里第一次按唯一令牌值匹配，第二次按主键匹配。
- `or` 从左向右短路求值。查不到令牌时直接返回，避免访问 `None.expires_at`。查到了但到期时间早于当前时间，同样返回 `None`。令牌对应的用户查不到时，第二次查询也返回 `None`。这三种结果在认证依赖中统一转为 401。
- 例如令牌记录为 `id=31, user_id=7`，要查的是 `User.id == 7`。31 标识令牌记录，7 才是用户主键。模型中的 `ForeignKey(User.id)` 就声明了这一关系。[外键定义](models/users.py)

**对照之前的两次 500。** 漏写 `await users.get_user_by_token(...)` 时，传给路由的是协程，Pydantic 在读取用户属性时才报错。把条件写为 `User.user_id` 时，Python 在构造第二条查询时就会抛出 `AttributeError`。当前源码已使用 `await` 和 `User.id == db_token.user_id`。读这类堆栈时，可以先判断错误发生在「构造查询」「执行查询」还是「把结果转换为响应」这一步。

## 三、修改密码：验证旧密码，再持久化新哈希

请求发往 `PUT /api/user/password`，携带与获取资料时相同的认证头。以下为请求体示例。

```json
{
  "oldPassword": "ExampleOld123",
  "newPassword": "ExampleNew456"
}
```

**路由的三个参数各有来源。** `password_data` 来自 JSON 请求体，`user` 来自认证依赖，`db` 来自 `get_db`。请求模型用 `Field(alias="oldPassword")` 和 `Field(alias="newPassword")` 把前端的驼峰字段映射到 Python 的 `old_password`、`new_password`。两项都必填，新密码至少六个字符。认证通过且输入通过校验后，路由才把两个密码和当前用户对象传给 CRUD 函数。修改目标由令牌确定。[改密路由](routers/users.py) · [请求模型](schemas/users.py)

```python
if not security.verify_password(old_password, user.password):
    return False

hashed_pwd = security.get_hash_password(new_password)
user.password = hashed_pwd
db.add(user)
await db.commit()
await db.refresh(user)
return True
```

1. **校验旧密码。** `user.password` 保存的是 bcrypt 哈希。项目通过 Passlib 的 `CryptContext(schemes=["bcrypt"])` 管理密码处理。`verify` 根据已存哈希里的盐和成本参数校验输入。bcrypt 会使用随机盐，即使两次输入相同，重新调用 `hash` 也可能生成不同的字符串，因此这里使用专门的校验函数。[密码工具](utils/security.py)
2. **生成并赋值。** 旧密码正确时，`get_hash_password(new_password)` 为新密码生成哈希，赋给 `user.password`。此时修改首先体现在 Python 对象上。旧密码错误会在这一步之前返回 `False`。
3. **提交并刷新。** 默认情况下，FastAPI 会在一次请求内复用同一个 `get_db` 依赖结果，所以认证查出的 `user` 已由当前会话跟踪。这里的 `db.add(user)` 对已有对象不会创建第二个用户。提交时 SQLAlchemy 会将属性变更写入对应行并提交事务。`refresh(user)` 随后重新读取数据库中的状态。数据库异常会直接向外抛出，与旧密码错误返回 `False` 是两条不同的执行路径。[改密实现](crud/users.py) · [会话生命周期](config/db_conf.py)
4. **返回结果。** 成功时，响应为 `{"code":200,"message":"修改密码成功","data":null}`。这段代码只更新密码字段，未操作令牌表，因此改密后，原令牌在到期或被替换之前仍然有效；下一次用密码登录则需使用新密码。

### 在接口测试中辨认结果

下表每行假设其余输入均有效，描述当前源码的行为。

| 测试条件 | HTTP 状态 | 对应代码位置或原因 |
| --- | --- | --- |
| 读取资料，缺少整个认证头 | 422 | FastAPI 校验必填的 `Authorization` |
| 请求头中令牌查不到或已过期 | 401 | `get_current_user` 抛出「无效令牌或者已过期」 |
| 读取资料，认证成功 | 200 | `UserInfoResponse.model_validate(user)` 生成公开资料 |
| 修改密码，新密码只有五个字符 | 422 | 请求模型的 `min_length=6` 校验失败 |
| 修改密码，旧密码不匹配 | 500 | CRUD 返回 `False`，路由显式抛出「修改密码失败」 |
| 修改密码，认证与旧密码校验均通过且提交成功、刷新正常 | 200 | 返回「修改密码成功」 |

特别注意旧密码错误这一行。此处分支主动选择了 HTTP 500，即使数据库连接正常也会出现该状态。项目的业务异常处理器会保留这个状态码，并将异常说明放入响应的 `message` 字段。结合消息和抛出位置，才能区分这个分支与数据库执行异常。[业务异常处理器](utils/exception.py)
