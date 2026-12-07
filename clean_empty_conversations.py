from app.db.redis_client import redis_client
from app.services.history_service import get_conversations_list, delete_conversation

USER_ID = "Khouloud"  # remplace par ton vrai user_id

conversations = get_conversations_list(USER_ID)
removed = 0

for conv in conversations:
    key = f"conv_messages:{USER_ID}:{conv['id']}"
    if redis_client.llen(key) == 0:
        delete_conversation(USER_ID, conv["id"])
        removed += 1

print(f"✅ {removed} conversation(s) vide(s) supprimée(s).")