from typing import Optional

from pydantic import BaseModel, Field, ConfigDict



class UserRequest(BaseModel):
    username: str
    password: str

class UserInfoBase(BaseModel):
    """
    用户模型基础类
    """
    nickname: Optional[str] = Field(None, max_length=50, description="昵称")
    avatar: Optional[str] = Field(None, max_length=255, description="头像URL")
    gender: Optional[str] = Field(None, max_length=10, description="性别")
    bio: Optional[str] = Field(None, max_length=500, description="个⼈简介")

class UserInfoResponse(UserInfoBase):
    id: int
    username: str
    model_config = ConfigDict(
        from_attributes=True
    )


class UserAuthResponse(BaseModel):
    token : str
    user_info : UserInfoResponse = Field(... , alias="userInfo")


    #添加模型类配置
    model_config = ConfigDict(
        populate_by_name=True,#允许存在别名
        from_attributes=True#允许从orm对象属性中取值
    )


class UserUpdateRequest(BaseModel):
    nickname : str = None
    avatar: str = None
    gender: str = None
    bio: str = None
    phone : str = None

class UserChangePwdRequest(BaseModel):
    old_password: str = Field(..., description="旧密码" , alias="oldPassword")
    new_password: str = Field(..., min_length = 6 , description="新密码" , alias="newPassword")
