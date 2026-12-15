from fastapi import APIRouter, Query, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud.favorite import is_news_favorite, add_news_favorite, delete_news_favorite
from models.users import User
from schemas.favorite import FavoriteCheckResponse, FavoriteAddRequest, FavoriteListResponse
from utils.auth import get_current_user
from utils.response import success_response
from crud import favorite

router = APIRouter(prefix="/api/favorite", tags=["favorite"])

@router.get("/check")
async def check_favorite(news_id : int = Query(... , alias="newsId"),
                         user : User = Depends(get_current_user),
                         db : AsyncSession = Depends(get_db)):
    is_favorited = await is_news_favorite(db, user.id , news_id)
    return success_response(message="检查收藏成功"  , data=FavoriteCheckResponse(isFavorite=is_favorited))


@router.post("/add")
async def add_favorite(data : FavoriteAddRequest,
                       user : User = Depends(get_current_user),
                       db : AsyncSession = Depends(get_db)
                       ):
    res = await add_news_favorite(db, user.id, data.news_id)
    return success_response(message="添加收藏成功" , data=res)


@router.delete("/remove")
async def remove_favorite(news_id : int = Query(... , alias="newsId"),
                          user : User = Depends(get_current_user),
                          db : AsyncSession = Depends(get_db)):
    res = await delete_news_favorite(db, user.id, news_id)
    if not res:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="收藏记录不存在")
    return success_response(message="删除收藏成功")


@router.get("/list")
async def get_favorite_list(db : AsyncSession = Depends(get_db) ,
                            page : int = Query(1 , ge=1),
                            page_size: int = Query(10, ge=1 , le=100 , alias="pageSize"),
                            user : User = Depends(get_current_user)):
    rows , total = await favorite.get_favorite_list(db, user.id , page, page_size)
    favorite_list = [
        {
            **news.__dict__ ,
            "favorite_time" : favorite_time ,
            "favorite_id" : favorite_id
        }
        for news , favorite_time , favorite_id in rows
    ]
    has_more = total > page_size * page

    return success_response(message="分页收藏查询成功" , data=FavoriteListResponse(list=favorite_list ,
                                                                                   total=total,
                                                                                   hasMore=has_more))


@router.delete("/clear")
async def clear_favorite(db : AsyncSession = Depends(get_db),
                         user : User = Depends(get_current_user)):
    cnt = await favorite.remove_all_favorites(db , user.id)

    return success_response(message=f"清空了{cnt}条新闻")