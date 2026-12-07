import json
import os

KNOWLEDGE_DIR = os.path.join(os.path.dirname(__file__), "..", "knowledge")

def load_table_summary():
    path = os.path.join(KNOWLEDGE_DIR, "table_summary.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_business_dictionary():
    path = os.path.join(KNOWLEDGE_DIR, "business_dictionary.json")
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)