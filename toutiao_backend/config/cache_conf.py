import json
from typing import Any

import redis.asyncio as redis


REDIS_HOST = "localhost"
REDIS_PORT = 6379
REDIS_DB = 0


redis_client = redis.Redis(
    host=REDIS_HOST,  # 地址
    port=REDIS_PORT, # 端口号
    db=REDIS_DB, # db取0-15
    decode_responses=True # 是否将字符数据解码成字符串
)

# 封装设置和读取缓存的方法
# json.dump用于对象序列化，loads用于字符串的反序列化 ，jsonable_encoder用于接收orm对象将其转化成字典或者列表

# 读取字符串
async def get_cache(key : str):
    try:
        return await redis_client.get(key)
    except Exception as e:
        print(f"获取缓存失败 : {e}" )
        return None



# 读取可序列化的字典和列表
async def get_json_cache(key : str):
    try:
        data =  await redis_client.get(key)
        if data:
            # 反序列化
            return json.loads(data)
        else:
            return None
    except Exception as e:
        print(f"获取json缓存失败 : {e}" )
        return None

# 设置缓存setex(key , expired_time , value)
async def set_cache(key : str, value : Any , expire = 3600):
    try:
        if isinstance(value, (dict, list)):
            value = json.dumps(value , ensure_ascii=False)#保留中文且转格式
        await redis_client.set(key, value , ex=expire)
        return True
    except Exception as e:
        print(f"设置缓存失败 : {e}" )
        return False