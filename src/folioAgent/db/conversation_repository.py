"""建会话、列会话、取消息。"""

from folioAgent.db.store import db_server


def create_conversation(user_id: int, title: str) -> tuple[int, str]:
    return db_server.execute(
        """
        INSERT INTO conversations (user_id, title)
        VALUES (%s, %s)
        RETURNING id, title
        """,
        (user_id, title),
    )[0]


def get_conversations(user_id: int) -> list[tuple[int, str]]:
    return db_server.execute(
        """
        SELECT id, title
        FROM conversations
        WHERE user_id = %s
        ORDER BY id DESC
        """,
        (user_id,),
    )


def get_conversation_messages(
    user_id: int, conversation_id: int
) -> list[tuple[int, str, str]] | None:
    """获取会话消息"""
    rows = db_server.execute(
        """
        SELECT messages.id, messages.role, messages.content
        FROM conversations
        LEFT JOIN messages ON messages.conversation_id = conversations.id
        WHERE conversations.id = %s AND conversations.user_id = %s
        ORDER BY messages.id
        """,
        (conversation_id, user_id),
    )
    if not rows:
        return None
    return [(message_id, role, content) for message_id, role, content in rows if message_id is not None]


def save_message(role,content,conversation_id):
   return db_server.execute("""
INSERT INTO messages (role,content,conversation_id)
VALUES (%s,%s,%s)
RETURNING id
""",(role,content,conversation_id))