from fastapi import APIRouter, HTTPException, Header
from app.services.chat_service import process_question
from app.services.auth_service import authenticate_user, create_session, get_user_from_token
from app.services.history_service import ( 
    get_conversations_list,
    get_conversation_messages,
    delete_conversation,
    toggle_important,
)

router = APIRouter()


def _get_user(authorization: str):
    """NOUVEAU: factorise la vérification du token, répétée dans plusieurs routes."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Token manquant (header Authorization)")
    token = authorization.replace("Bearer ", "")
    try:
        return get_user_from_token(token)
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/login")
def login(data: dict):
    user_id = data.get("user_id")
    password = data.get("password")
    if not user_id or not password:
        raise HTTPException(status_code=422, detail="user_id et password requis")
    try:
        user = authenticate_user(user_id, password)
        token = create_session(user)
        return {"token": token, "user_id": user.user_id, "service": user.service}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/chat")
def chat(data: dict, authorization: str = Header(None)):
    question = data.get("question")
    conversation_id = data.get("conversation_id")  # NOUVEAU: optionnel — absent/None = nouvelle conversation
    if not question:
        raise HTTPException(status_code=422, detail="Le champ 'question' est requis")

    user = _get_user(authorization)

    try:
        return process_question(question, user, conversation_id)  # MODIFIÉ: + conversation_id
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ================== NOUVEAU: endpoints multi-conversations ==================

@router.get("/conversations")
def list_conversations(authorization: str = Header(None)):
    """NOUVEAU: liste des conversations (id, titre, date, important) — pour la sidebar."""
    user = _get_user(authorization)
    return {"conversations": get_conversations_list(user.user_id)}


@router.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str, authorization: str = Header(None)):
    """NOUVEAU: messages complets d'une conversation — au clic dans la sidebar."""
    user = _get_user(authorization)
    return {
        "conversation_id": conversation_id,
        "messages": get_conversation_messages(user.user_id, conversation_id)
    }


@router.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: str, authorization: str = Header(None)):
    """NOUVEAU: suppression manuelle explicite (menu contextuel -> Supprimer)."""
    user = _get_user(authorization)
    delete_conversation(user.user_id, conversation_id)
    return {"deleted": conversation_id}


@router.patch("/conversations/{conversation_id}/important")
def mark_important(conversation_id: str, authorization: str = Header(None)):
    """NOUVEAU: bascule le statut Important (menu contextuel -> Important).
    Protège la conversation de la suppression automatique par quota."""
    user = _get_user(authorization)
    new_status = toggle_important(user.user_id, conversation_id)
    return {"conversation_id": conversation_id, "is_important": new_status}


# ================== ANCIEN endpoint conservé (facultatif) ==================
# NOTE: /history n'est plus le mécanisme principal — remplacé par /conversations
# et /conversations/{id}. Garde-le seulement si tu veux une transition en douceur,
# sinon tu peux le supprimer.
@router.get("/history")
def history(authorization: str = Header(None)):
    from app.services.history_service import get_history
    user = _get_user(authorization)
    return {"user_id": user.user_id, "history": get_history(user.user_id)}