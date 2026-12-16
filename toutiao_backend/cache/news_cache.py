# 新闻相关的缓存方法 ， 自设计key-value
from typing import Any, Dict, List

from config.cache_conf import get_json_cache , set_cache

CATEGORIES_KEYS = "news : categories"


#获取新闻分类缓存
async def get_cached_categories():
    return await get_json_cache(CATEGORIES_KEYS)

#写入缓存方法 , 缓存数据和过期时间
#分类、配置一般是7200 ， 列表 ：600 ，详情 ： 1800 ， 验证码 ：120
#数据越稳定 ， 缓存越持久
async def set_cached_categories(data : List[Dict[str , Any]], expire : int = 7200):
    return await set_cache(CATEGORIES_KEYS, data , expire)