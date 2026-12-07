import re

def validate_sql(query: str) -> bool:
    normalized = query.strip().upper()

    if not normalized.startswith("SELECT"):
        return False

    if ";" in query.strip().rstrip(";"):
        return False

    forbidden = ["DELETE", "UPDATE", "INSERT", "DROP", "ALTER", "CREATE", "EXEC", "TRUNCATE"]
    for word in forbidden:
        if re.search(rf"\b{word}\b", normalized):
            return False

    return True