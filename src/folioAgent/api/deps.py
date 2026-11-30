"""依赖校验+会话CRUD"""

from fastapi import Request, HTTPException
import jwt
from folioAgent.config import require_env


def get_current_user(request: Request):
    auth = request.headers.get("Authorization", "")
    print('==== AUTH ====',auth)
    if not auth.startswith("Bearer "):
        raise HTTPException(401, "缺少登录凭证")
    auth = auth[6:]
    try:
        res = jwt.decode(auth, require_env("JWT_SECRET"), algorithms="HS256")
        print(res)
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "凭证已过期")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "凭证无效")
    return int(res["sub"])

if __name__=="__main__":
    get_current_user()