from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import history
from models.users import User
from schemas.history import HistoryAddRequest, HistoryNewsItemResponse , HistoryListResponse
from crud.history import add_history , get_history_list
from utils.auth import get_current_user
from utils.response import success_response

router = APIRouter(prefix="/api/history", tags=["history"])


@router.post("/add")
async def add_history(data : HistoryAddRequest ,
                      user : User = Depends(get_current_user),
                      db : AsyncSession = Depends(get_db)):
    res = await history.add_history(db , user.id , data.news_id)
    return success_response(message="添加成功" , data=res)

@router.get("/list")
async def get_history_list(page : int = Query(1 , ge=1),
                           page_size : int = Query(10 , ge=10 , le=100 , alias="pageSize"),
                           user : User = Depends(get_current_user),
                           db : AsyncSession = Depends(get_db)
                           ):
    rows , total = await history.get_history_list(db , user.id , page , page_size)
    history_list = [HistoryNewsItemResponse.model_validate(
        {
            **news.__dict__,
            "view_time" : view_time,
            "history_id" : history_id
        })
        for news , view_time , history_id in rows
    ]
    has_more = total > page_size * page
    data = HistoryListResponse(list = history_list , total = total , hasMore = has_more)
    return success_response(message="查询历史记录成功" , data=data)


@router.delete("/delete/{history_id}")
async def delete_history(history_id : int, db : AsyncSession = Depends(get_db) , user : User = Depends(get_current_user)):
    res = await history.delete_history(db , user.id , history_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="历史记录不存在")
    return success_response(message="删除历史记录成功")


@router.delete("/clear")
async def clear_history(db : AsyncSession = Depends(get_db) , user : User = Depends(get_current_user)):
    res = await history.clear_history(db , user.id)
    return success_response(message=f"清除了{res}条历史记录")