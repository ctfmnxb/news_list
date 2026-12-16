from fastapi.encoders import jsonable_encoder
from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.news import Category , News
from cache import news_cache


async def get_categories(db: AsyncSession , skip: int = 0, limit: int = 100):
    #先从缓存中获取数据
    cached_categories = await news_cache.get_cached_categories()
    if cached_categories:
        return cached_categories
    stmt = select(Category).offset(skip).limit(limit)
    res = await db.execute(stmt)
    categories = res.scalars().all() #orm结果
    if categories :
        categories =  jsonable_encoder(categories)
        await news_cache.set_cached_categories(categories)
    return categories

#获取新闻
async def get_news_list(db: AsyncSession, category_id : int , skip: int = 0, limit: int = 100):
    #尝试从缓存获取数据 skip = (page - 1) * limit
    page = skip // limit + 1
    cached_news_list = await news_cache.get_cached_news_list(category_id , page , limit)
    if cached_news_list:
        return [News(**item) for item in cached_news_list]
    stmt = select(News).where(News.category_id == category_id).offset(skip).limit(limit)
    res = await db.execute(stmt)
    news_list = res.scalars().all()

    #写入缓存
    if news_list :
        news_list = jsonable_encoder(news_list)
        await news_cache.set_cache_news_list(category_id , page , limit , news_list)
        """
        也可以转化成pydantic对象然后再转成字典格式
        """

    return news_list


#计算新闻总量
async def get_news_count(db: AsyncSession, category_id : int):
    #先搜索缓存
    cached_news_count = await news_cache.get_cached_news_count(category_id)
    if cached_news_count is not None:
        return cached_news_count
    stmt = select(func.count(News.id)).where(News.category_id == category_id)
    res = await db.execute(stmt)
    count = res.scalar_one()
    await news_cache.set_cached_news_count(category_id , count)
    return count

#获取新闻详情
async def get_news_detail(db: AsyncSession, news_id : int):
    stmt = select(News).where(News.id == news_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


#增加收藏量
async def increase_news_views(db: AsyncSession, news_id : int):
    stmt = update(News).where(News.id == news_id).values(views=News.views + 1)
    res = await db.execute(stmt)

    #数据库更新需要检查数据库是否命中数据
    return res.rowcount > 0

#获取相关新闻，查询同类其他新闻
async def get_related_news(db: AsyncSession, news_id : int , category_id : int , limit: int = 5):
    stmt = select(News).where(
        News.id != news_id , News.category_id == category_id).order_by(
        News.views.desc() , News.publish_time.desc()).limit(limit)
    res = await db.execute(stmt)
    return res.scalars().all()
