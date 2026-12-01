from fastapi import APIRouter,Depends
from folioAgent.api.deps import get_current_user

router = APIRouter(prefix="/api",dependencies=[Depends(get_current_user)])


@router.get('/documents')
def upload_doc(id):
    return {'ok'}

@router.post('/conversations')
def conversations():
    pass

"""
然后做会话 CRUD（这才是 T4 的核心）：

新建 src/folioAgent/db/conversation_repository.py：建会话、列会话、取消息三个函数。取消息时 SQL 必须 JOIN users 并带 user_id 条件——防越权（A 用户拿 B 的会话 id 查不到）
protected.py 里把假接口换成真接口：POST /api/conversations（建）、GET /api/conversations（列）、GET /api/conversations/{id}/messages（取消息），都靠 Depends(get_current_user) 拿到 user_id
顺手把路径 /api/documents 那个假接口删了，返回也别再用 {'ok'}
自测：带 token 建一个会话 → 列表能看到它 → 库里 conversations 从 0 变 1 → 再拿这个 id 取消息（现在应该是空列表）。


"""