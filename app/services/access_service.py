import json

def load_role_access():
    with open("app/knowledge/role_access.json", "r", encoding="utf-8") as f:
        return json.load(f)

def get_allowed_tables(user) -> list:
    role_access = load_role_access()
    allowed = role_access.get(user.service, [])  # [] si le service n'est pas connu

    if allowed == ["*"]:
        return None  # None = aucune restriction

    return allowed