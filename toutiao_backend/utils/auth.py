from fastapi import Header, Depends, HTTPException
from starlette import status

from config.db_conf import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from crud import users
#整合 根据token查询用户  ，返回用户 , fastapi使用Header参数
async def get_current_user(authorization: str = Header(... , alias="Authorization"),
                           db: AsyncSession = Depends(get_db)):
    tk = authorization.replace("Bearer ", "")
    user = await users.get_user_by_token(db , tk)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效令牌或者已过期")
    return user