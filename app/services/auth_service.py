import uuid
from app.db.connection import get_connection
from app.models.user import User

SESSIONS = {}


def authenticate_user(user_id: str, password: str) -> User:
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT User_Id, UService, User_Fonction FROM dbo.Users WHERE User_Id = ? AND User_PW = ?",
            (user_id, password)
        )
        row = cursor.fetchone()
        conn.close()
    except Exception as e:
        raise Exception(f"Erreur SQL: {str(e)}")

    if not row:
        raise Exception("Identifiant ou mot de passe incorrect")

    service = row[1] or row[2]
    return User(user_id=row[0], service=service)


def create_session(user: User) -> str:
    token = str(uuid.uuid4())
    SESSIONS[token] = user
    return token


def get_user_from_token(token: str) -> User:
    user = SESSIONS.get(token)
    if not user:
        raise Exception("Session invalide ou expirée, veuillez vous reconnecter")
    return user