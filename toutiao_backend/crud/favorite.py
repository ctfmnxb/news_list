from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News


async def is_news_favorite(db : AsyncSession,
                           user_id: int ,
                           news_id : int):
    query = select(Favorite).where(Favorite.news_id == news_id , Favorite.user_id == user_id)
    res = await db.execute(query)
    return res.scalar_one_or_none() is not None


async def add_news_favorite(db : AsyncSession,
                            user_id: int ,
                            news_id : int):
    fav = Favorite(news_id=news_id, user_id=user_id)
    db.add(fav)
    await db.commit()
    await db.refresh(fav)
    return fav

async def delete_news_favorite(db : AsyncSession,user_id: int ,news_id : int):
    stmt = delete(Favorite).where(Favorite.news_id == news_id , Favorite.user_id == user_id)
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount > 0


async def get_favorite_list(db : AsyncSession,
                            user_id: int ,
                            page : int ,
                            page_size : int
                            ):
    #总量
    count_query = select(func.count()).where(Favorite.user_id == user_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()
    offset = (page - 1) * page_size
    #多表查询 + 分页 + 收藏时间排序
    #得到的是列表
    query = (select(News , Favorite.created_at.label("favorite_time") ,Favorite.id.label("favorite_id"))
             .join(Favorite , Favorite.news_id == News.id)
             .where(Favorite.user_id == user_id)
             .order_by(Favorite.created_at.desc())
             .offset(offset)
             .limit(page_size))

    res = await db.execute(query)
    #为什么不用scalars,在 FastAPI 中搭配 SQLAlchemy 使用时，scalars().all() 和 all() 的核心区别在于返回的数据形态：
    #前者是扁平的值列表，后者是包含完整行数据的元组或 Row 对象列表。
    rows = res.all()
    return rows , total


async def remove_all_favorites(db : AsyncSession , user_id: int):
    query = delete(Favorite).where(Favorite.user_id == user_id)
    res = await db.execute(query)
    await db.commit()

    return res.rowcount or 0