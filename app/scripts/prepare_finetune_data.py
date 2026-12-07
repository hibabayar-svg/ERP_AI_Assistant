import json
from app.db.redis_client import redis_client

# ===== FINE-TUNING : préparation des données =====
# On extrait les bonnes requêtes pour entraîner le modèle plus tard

def export_good_queries(output_file="finetune_data.jsonl"):
    """
    Exporte les bonnes requêtes au format JSONL
    (format standard pour le fine-tuning)
    """
    raw = redis_client.lrange("good_queries", 0, -1)

    with open(output_file, "w", encoding="utf-8") as f:
        for item in raw:
            entry = json.loads(item)
            # format simple pour fine-tuning
            example = {
                "instruction": "Génère une requête SQL Server pour cette question.",
                "input": entry["question"],
                "output": entry["sql"]
            }
            f.write(json.dumps(example, ensure_ascii=False) + "\n")

    print(f"✅ {len(raw)} exemples exportés dans {output_file}")

if __name__ == "__main__":
    export_good_queries()