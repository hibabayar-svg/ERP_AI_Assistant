import json
from app.db.redis_client import redis_client

# Récupérer toutes les bonnes requêtes
raw_queries = redis_client.lrange("good_queries", 0, -1)

print(f"\nNombre de bonnes requêtes : {len(raw_queries)}\n")
print("=" * 80)

for i, item in enumerate(raw_queries, 1):
    entry = json.loads(item)

    print(f"\n#{i}")
    print(f"Question : {entry['question']}")
    print(f"SQL      : {entry['sql']}")
    print("-" * 80)