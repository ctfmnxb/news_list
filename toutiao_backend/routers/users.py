from fastapi import APIRouter, Depends, Query, HTTPException
from starlette import status

from models.users import User
from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse, UserUpdateRequest, UserChangePwdRequest
from sqlalchemy.ext.asyncio import AsyncSession

from config.db_conf import get_db
from crud import users
from utils.response import success_response
from utils.auth import get_current_user

router = APIRouter(prefix="/api/user", tags=["users"])


#请求体参数+pydantic请求校验
@router.post("/register")
async def register(user_data : UserRequest , db: AsyncSession = Depends(get_db)):
    #校验用户是否存在
    existing_user = await users.get_user_by_username(db , user_data.username)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户已存在")
    user = await users.create_user(db , user_data)
    token = await users.create_token(db , user.id)
    #生成token
    response_data = UserAuthResponse(token=token , userInfo=UserInfoResponse.model_validate(user))
    return success_response(message="注册成功" , data=response_data)

@router.post("/login")
async def login(user_data : UserRequest , db: AsyncSession = Depends(get_db)):
    user = await users.authenticate_user(db , user_data.username , user_data.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    tk = await users.create_token(db , user.id)
    response_data = UserAuthResponse(token=tk , userInfo=UserInfoResponse.model_validate(user))
    return success_response(message="登录成功" , data=response_data)


#需要认证token ——> select检查token是否过期(过期返回None) ——> 查找用户(无则抛出异常) ， 注意交互式文档无法验证token
@router.get("/info")
async def get_user_info(user : User = Depends(get_current_user)):
    return success_response(message="获取成功" , data=UserInfoResponse.model_validate(user))

#修改用户信息 , 验证token + 修改用户信息 + 响应结果 + 用户输入为请求体参数
@router.put("/update")
async def update_user_info(user : User = Depends(get_current_user) ,
                           user_data : UserUpdateRequest = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    updated_user = await users.update_user(db , user_data , user.username)
    return success_response(message="更新成功" , data=UserInfoResponse.model_validate(updated_user))


#修改密码
@router.put("/password")
async def update_password(password_data : UserChangePwdRequest,
                          user : User = Depends(get_current_user),
                          db: AsyncSession = Depends(get_db)):
    res = await users.update_password(db , user , password_data.old_password , password_data.new_password)
    if not res:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="修改密码失败")
    return success_response(message="修改密码成功")