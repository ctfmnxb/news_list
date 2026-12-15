from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse


def success_response(message : str = "success" , data = None):
    #将任何fastapi、orm、pydantic对象都转化为json
    content = {"code" : 200,"message": message, "data": data}
    return JSONResponse(content=jsonable_encoder(content))

