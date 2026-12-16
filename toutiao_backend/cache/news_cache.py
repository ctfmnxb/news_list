# 新闻相关的缓存方法 ， 自设计key-value
from typing import Any, Dict, List, Optional


from config.cache_conf import get_json_cache , set_cache

CATEGORIES_KEYS = "news : categories"
NEWS_LIST_PREFIX = "news_list:"
NEWS_COUNT_PREFIX = "news_count:"

#获取新闻分类缓存
async def get_cached_categories():
    return await get_json_cache(CATEGORIES_KEYS)

#写入缓存方法 , 缓存数据和过期时间
#分类、配置一般是7200 ， 列表 ：600 ，详情 ： 1800 ， 验证码 ：120
#数据越稳定 ， 缓存越持久
async def set_cached_categories(data : List[Dict[str , Any]], expire : int = 7200):
    return await set_cache(CATEGORIES_KEYS, data , expire)


# 定义新闻列表写入缓存的方式
async def set_cache_news_list(category_id : Optional[int] , page : int ,
                              page_size : int , news_list : List[Dict[str, Any]] ,
                              expire = 1800):
    category_part = category_id if category_id is not None else "all"
    key = f"{NEWS_LIST_PREFIX}{category_part}:{page}:{page_size}"
    return await set_cache(key , news_list, expire)

# 读取缓存新闻列表
async def get_cached_news_list(category_id : Optional[int] , page : int ,
                              page_size : int):
    category_part = category_id if category_id is not None else "all"
    key = f"{NEWS_LIST_PREFIX}{category_part}:{page}:{page_size}"
    return await get_json_cache(key)


# 缓存新闻总量
async def get_cached_news_count(category_id : int):
    key = f"{NEWS_COUNT_PREFIX}{category_id}"
    return await get_json_cache(key)

# 设置缓存新闻总量
async def set_cached_news_count(category_id : int, count : int ,expire : int = 1800):
    key = f"{NEWS_COUNT_PREFIX}{category_id}"
    return await set_cache(key, count, expire)