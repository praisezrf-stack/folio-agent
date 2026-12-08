from fastapi import APIRouter, Depends
from folioAgent.api.deps import get_current_user
from folioAgent.db.conversation_repository import (
    get_conversations,
    create_conversation,
    get_conversation_messages,
    save_message,
)
from pydantic import BaseModel
from folioAgent.rag.ask import ask
from langchain.messages import HumanMessage, AIMessage

router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])


class Conversation(BaseModel):
    title: str


class Messages(BaseModel):
    content: str
    conversation_id: int


@router.get("/conversations")
def get_conversations_list(user_id: int = Depends(get_current_user)):
    if not user_id:
        return {"code": 400, "msg": "缺少user"}
    conversations = [
        {"title": conversation[1], "id": conversation[0]}
        for conversation in get_conversations(user_id)
    ]
    return {"code": 200, "msg": conversations}


@router.post("/conversations")
def add_conversation(params: Conversation, user_id: int = Depends(get_current_user)):
    id, title = create_conversation(user_id, params.title)
    return {"code": 200, "msg": {"id": id, "title": title}}


@router.get("/conversations/{id}/messages")
def get_messages(id, user_id: int = Depends(get_current_user)):
    messages = get_conversation_messages(user_id, id)
    return {"code": 200, "msg": messages}


@router.post("/chat")
def chat(params: Messages):
    aswer = ask(params.content)
    user_id = Depends(get_current_user)
    rows = get_conversation_messages(user_id,params.conversation_id)
    if not rows:
        return {"code": 400, "msg": '获取会话失败'} 
    # user和会话是不是绑定的
    messages = [
        {"role": "user", "content": params.content},
        {"role": "assistant", "content": aswer},
    ]
    if aswer:
        for msg in messages:
            print("=== msg ===", msg)
            save_message(
                role=msg["role"],
                content=msg["content"],
                conversation_id=params.conversation_id,
            )
    return {"code": 200, "msg": aswer}


"""
改造 M1 的 ask.py：把命令行脚本变成可被调用的函数

现在是 while 循环直接跑。把核心逻辑抽成：

python

def answer(question: str) -> str:
    context = retrieve(question)      # 你已有的检索
    if not context:
        return "资料中未提及：知识库中没有相关内容。"
    ...拼 prompt → create_model().invoke(...)...
    return 答案文本
原来的 while 循环放进 if __name__ == "__&#8203;main__": 里继续用。另外把顶层 emb = get_embedder() 改成函数内懒加载（老朋友了，M2 后端 import 它会加载 2GB 模型）。

② conversation_repository.py 加一个 save_message(conversation_id, role, content)

就是往 messages 表 INSERT。

③ protected.py 加 /api/chat 接口

plaintext

请求：{"conversation_id": 1, "question": "什么是 checkpointer？"}
流程：
  1. 先验证这个会话属于当前用户（拿 conversation_id + user_id 查一次，查不到 404）——又一次 IDOR 防护
  2. answer(question) 拿到答案
  3. save_message 两次：一条 role=user 存问题，一条 role=assistant 存答案
  4. 返回答案
验收：带 token 发一个 chat 请求 → 返回带引用的答案 → 查该会话的 messages → 能看到一问一答两条记录。

这一步过了，你的项目就从“各自为战的命令行工具 + API”变成真正的后端服务了。改完贴输出，或者卡在哪一步直接说。
"""
