from app.db.redis_client import redis_client

redis_client.delete("good_queries")
print("✅ Mémoire 'good_queries' vidée avec succès.")