from datetime import datetime

from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from models.history import History
from models.news import News


async def add_history(db : AsyncSession,
                      user_id : int ,
                      news_id : int):
    stmt = select(History).where(History.user_id == user_id , History.news_id == news_id)
    res = await db.execute(stmt)
    ex_history = res.scalar_one_or_none()
    if ex_history:
        ex_history.view_time = datetime.now()
        await db.commit()
        await db.refresh(ex_history)
        return ex_history
    else:
        history = History(user_id=user_id, news_id=news_id)
        db.add(history)
        await db.commit()
        await db.refresh(history)
        return history


async def get_history_list(db : AsyncSession,
                           user_id : int,
                           page : int ,
                           page_size : int):
    count_query = select(func.count()).where(History.user_id == user_id)
    count_res = await db.execute(count_query)
    total = count_res.scalar_one()
    offset = (page - 1) * page_size

    stmt = (select(News , History.view_time, History.id.label('history_id'))
            .join(History , History.news_id == News.id)
            .where(History.user_id == user_id)
            .order_by(History.view_time.desc())
            .offset(offset)
            .limit(page_size))

    res = await db.execute(stmt)
    rows = res.all()
    return rows , total


async def delete_history(db : AsyncSession , user_id : int , history_id : int):
    stmt = delete(History).where(History.user_id == user_id , History.news_id == history_id)
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount > 0


async def clear_history(db : AsyncSession , user_id : int):
    stmt = delete(History).where(History.user_id == user_id)
    res = await db.execute(stmt)
    await db.commit()
    return res.rowcount or 0