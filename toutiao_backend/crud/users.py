import uuid
from datetime import timedelta, datetime

from fastapi import HTTPException
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.users import User , UserToken
from schemas.users import UserRequest, UserUpdateRequest
from utils import security
from utils.security import verify_password



async def get_user_by_username(db: AsyncSession,username : str):
    stmt = select(User).where(User.username == username)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()

#创建用户
async def create_user(db: AsyncSession , user_data : UserRequest):
    # 密码加密处理
    hashed_pwd = security.get_hash_password(user_data.password)
    user = User(username=user_data.username, password=hashed_pwd)
    db.add(user)#同步操作不需要await
    await db.commit()
    await db.refresh(user) #读数据库最新的数据
    return user

#生成访问令牌
async def create_token(db: AsyncSession, user_id : int):
    tk = str(uuid.uuid4())
    expires = datetime.now() + timedelta(days=7)
    stmt = select(UserToken).where(UserToken.user_id == user_id)
    res = await db.execute(stmt)
    user_token = res.scalar_one_or_none()
    if user_token is None:#无令牌创建令牌添加到数据库
        user_token = UserToken(user_id=user_id , token=tk , expires_at=expires)
        db.add(user_token)
        await db.commit()
    else:#有令牌更新即可
        user_token.expires_at = expires
        user_token.token = tk
    return tk


async def authenticate_user (db: AsyncSession, username : str, password: str):
    user = await get_user_by_username(db, username)
    if user is None:
        return None
    if not verify_password(password, user.password):
        return None
    return user

async def get_user_by_token(db: AsyncSession, tk : str):
    stmt =  select(UserToken).where(UserToken.token == tk)
    res = await db.execute(stmt)
    db_token = res.scalar_one_or_none()

    if db_token is None or db_token.expires_at < datetime.now():
        return None
    query = select(User).where(User.id == db_token.user_id)
    res = await db.execute(query)
    return res.scalar_one_or_none()

async def update_user(db : AsyncSession, user_data : UserUpdateRequest , username : str):
    query = update(User).where(User.username == username).values(**user_data.model_dump(
        exclude_unset= True,
        exclude_none= True
    ))
    res = await db.execute(query)
    await db.commit()

    if res.rowcount == 0:
        raise HTTPException(status_code=404, detail="用户不存在")

    updated_user = await get_user_by_username(db, username)
    return updated_user

async def update_password(db : AsyncSession , user : User, old_password : str , new_password : str):
    if not security.verify_password(old_password, user.password):
        return False

    hashed_pwd = security.get_hash_password(new_password)

    user.password = hashed_pwd
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True