import json
import requests
import numpy as np
from app.db.redis_client import redis_client

# ===== MÉMOIRE + RAG AVANCÉ =====
# On stocke les bonnes requêtes + leur embedding pour retrouver les plus similaires

MAX_MEMORY = 200
EMBED_MODEL = "nomic-embed-text"   # modèle d'embedding local via Ollama


def get_embedding(text: str) -> list:
    """# RAG : génère un vecteur (embedding) avec Ollama"""
    try:
        response = requests.post(
            "http://localhost:11434/api/embeddings",
            json={"model": EMBED_MODEL, "prompt": text},
            timeout=30
        )
        return response.json()["embedding"]
    except Exception:
        return []


def cosine_similarity(a, b):
    """# RAG : calcule la similarité entre deux vecteurs"""
    a = np.array(a)
    b = np.array(b)
    if len(a) == 0 or len(b) == 0:
        return 0
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))


def save_good_query(question: str, sql: str):
    """Sauvegarde une requête réussie + son embedding"""
    embedding = get_embedding(question)
    entry = {
        "question": question,
        "sql": sql,
        "embedding": embedding
    }
    redis_client.lpush("good_queries", json.dumps(entry))
    redis_client.ltrim("good_queries", 0, MAX_MEMORY - 1)


def get_similar_good_queries(question: str, limit: int = 3) -> list:
    """
    # RAG AVANCÉ
    Retrouve les questions les plus similaires grâce aux embeddings
    """
    query_emb = get_embedding(question)
    if not query_emb:
        return []

    raw = redis_client.lrange("good_queries", 0, -1)
    scored = []

    for item in raw:
        entry = json.loads(item)
        emb = entry.get("embedding", [])
        score = cosine_similarity(query_emb, emb)
        if score > 0.55:  # seuil de similarité
            scored.append((score, entry))

    # trier par score décroissant
    scored.sort(key=lambda x: x[0], reverse=True)

    # retourner seulement question + sql
    results = []
    for score, entry in scored[:limit]:
        results.append({
            "question": entry["question"],
            "sql": entry["sql"]
        })
    return results