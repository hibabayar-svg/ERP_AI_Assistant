import json
import uuid
from datetime import datetime
from app.db.redis_client import redis_client

MAX_CONVERSATIONS_PER_USER = 50  #  quota par utilisateur  


# ================== NOUVEAU: gestion des conversations ==================

def create_conversation(user_id: str, first_question: str) -> str:
    """NOUVEAU: crée une nouvelle conversation (id + titre auto-généré),
    l'ajoute à l'index, puis applique le quota."""
    conversation_id = str(uuid.uuid4())
    title = generate_title(first_question)

    conv_meta = {
        "id": conversation_id,
        "title": title,
        "date": datetime.now().isoformat(),
        "is_important": False
    }

    redis_client.hset(f"conv_index:{user_id}", conversation_id, json.dumps(conv_meta))
    enforce_quota(user_id)  # NOUVEAU: vérifie le quota après chaque création

    return conversation_id


def generate_title(question: str) -> str:
    
    title = question.strip()
    if len(title) > 40:
        title = title[:40].rstrip() + "..."
    return title


def enforce_quota(user_id: str):
    """NOUVEAU: si l'utilisateur a plus de MAX_CONVERSATIONS_PER_USER conversations
    NON importantes, supprime la plus ancienne d'entre elles.
    Option A retenue : les conversations 'is_important=True' sont totalement
    intouchables, même si le quota reste dépassé après ce nettoyage."""
    conversations = get_conversations_list(user_id)
    non_important = [c for c in conversations if not c.get("is_important")]

    if len(non_important) > MAX_CONVERSATIONS_PER_USER:
        non_important.sort(key=lambda c: c["date"])  # plus ancienne en premier
        oldest = non_important[0]
        delete_conversation(user_id, oldest["id"])


def get_conversations_list(user_id: str) -> list:
    """NOUVEAU: liste des conversations (métadonnées seulement),
    triées par date décroissante (plus récente en haut) — pour la sidebar."""
    raw = redis_client.hgetall(f"conv_index:{user_id}")
    conversations = [json.loads(v) for v in raw.values()]
    conversations.sort(key=lambda c: c["date"], reverse=True)
    return conversations


def get_conversation_messages(user_id: str, conversation_id: str) -> list:
    """NOUVEAU: messages complets d'une conversation précise (au clic dans la sidebar)."""
    raw_entries = redis_client.lrange(f"conv_messages:{user_id}:{conversation_id}", 0, -1)
    return [json.loads(entry) for entry in raw_entries]


def delete_conversation(user_id: str, conversation_id: str):
    """NOUVEAU: supprime une conversation (messages + entrée dans l'index).
    Utilisée pour la suppression manuelle (bouton Supprimer) ET la suppression
    automatique par quota (enforce_quota)."""
    redis_client.delete(f"conv_messages:{user_id}:{conversation_id}")
    redis_client.hdel(f"conv_index:{user_id}", conversation_id)


def toggle_important(user_id: str, conversation_id: str) -> bool:
    """NOUVEAU: bascule le statut 'important' (bouton du menu contextuel).
    Retourne le nouvel état (True/False)."""
    raw = redis_client.hget(f"conv_index:{user_id}", conversation_id)
    if not raw:
        raise Exception("Conversation introuvable")

    conv_meta = json.loads(raw)
    conv_meta["is_important"] = not conv_meta.get("is_important", False)
    redis_client.hset(f"conv_index:{user_id}", conversation_id, json.dumps(conv_meta))
    return conv_meta["is_important"]


# ================== MODIFIÉ: sauvegarde d'un échange ==================

def save_to_history(user_id: str, conversation_id: str, question: str, sql: str, answer: str):
    """MODIFIÉ: prend désormais conversation_id en paramètre (avant : une seule
    liste globale par utilisateur ; maintenant : une liste par conversation)."""
    entry = {
        "question": question,
        "sql": sql,
        "answer": answer,
        "timestamp": datetime.now().isoformat()
    }
    redis_client.rpush(f"conv_messages:{user_id}:{conversation_id}", json.dumps(entry))


# ================== ANCIEN: conservé pour compatibilité ==================
# NOTE: n'est plus utilisée par le nouveau flux, gardée pour ne pas casser
# l'ancien endpoint /history si tu veux le laisser en place temporairement.
def get_history(user_id: str) -> list:
    raw_entries = redis_client.lrange(f"history:{user_id}", 0, -1)
    return [json.loads(entry) for entry in raw_entries]