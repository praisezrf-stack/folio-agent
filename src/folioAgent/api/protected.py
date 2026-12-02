from fastapi import APIRouter, Depends
from folioAgent.api.deps import get_current_user
from folioAgent.db.conversation_repository import get_conversations, create_conversation,get_conversation_messages
from pydantic import BaseModel

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])


class Conversation(BaseModel):
    title: str


@router.get("/conversations")
def get_conversations_list(user_id: int = Depends(get_current_user)):
    if not user_id:
        return {"code": 400, "msg": "缺少user"}
    conversations = [
        {"title": conversation[1], id: conversation[0]}
        for conversation in get_conversations(user_id)
    ]
    return {"code": 200, "msg": conversations}


@router.post("/conversations")
def add_conversation(params: Conversation, user_id: int = Depends(get_current_user)):
    id, title = create_conversation(user_id, params)
    return {"code": 200, "msg": {id, title}}

@router.get("/api/conversations/{id}/messages")
def get_messages(conversation_id:int,user_id: int = Depends(get_current_user)):
    messages = get_conversation_messages(user_id,conversation_id)
    return {"code": 200, "msg":messages}

"""
然后做会话 CRUD（这才是 T4 的核心）：

新建 src/folioAgent/db/conversation_repository.py：建会话、列会话、取消息三个函数。取消息时 SQL 必须 JOIN users 并带 user_id 条件——防越权（A 用户拿 B 的会话 id 查不到）
protected.py 里把假接口换成真接口：POST /api/conversations（建）、GET /api/conversations（列）、GET /api/conversations/{id}/messages（取消息），都靠 Depends(get_current_user) 拿到 user_id
顺手把路径 /api/documents 那个假接口删了，返回也别再用 {'ok'}
自测：带 token 建一个会话 → 列表能看到它 → 库里 conversations 从 0 变 1 → 再拿这个 id 取消息（现在应该是空列表）。


"""
