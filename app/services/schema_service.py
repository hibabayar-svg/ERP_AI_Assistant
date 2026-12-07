import pyodbc
from app.utils.knowledge_loader import load_table_summary, load_business_dictionary

def get_schema(tables: list = None):
    """
    Approche HYBRIDE :
    - Colonnes réelles depuis SQL Server
    - Relations + descriptions depuis table_summary.json
    - Signification des colonnes depuis business_dictionary.json
    """
    conn = pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=.\\SQLEXPRESS;"
        "DATABASE=DEVPACK;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )
    cursor = conn.cursor()

    query = "SELECT TABLE_NAME, COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS"
    if tables:
        placeholders = ",".join(f"'{t}'" for t in tables)
        query += f" WHERE TABLE_NAME IN ({placeholders})"
    query += " ORDER BY TABLE_NAME"

    cursor.execute(query)

    raw_schema = {}
    for table, column in cursor.fetchall():
        raw_schema.setdefault(table, []).append(column)
    conn.close()

    # ===== HYBRIDE : enrichissement avec JSON =====
    table_summary = load_table_summary()
    business_dict = load_business_dictionary()

    enriched = {}
    for table, columns in raw_schema.items():
        info = table_summary.get(table, {})
        description = info.get("description", "")
        relations = info.get("relations", [])

        # Colonnes + signification
        cols_text = []
        for col in columns:
            meaning = business_dict.get(col, {}).get("meaning", "")
            if meaning:
                cols_text.append(f"  - {col}: {meaning}")
            else:
                cols_text.append(f"  - {col}")

        text = f"Table: {table}\n"
        if description:
            text += f"Description: {description}\n"
        if relations:
            text += "Relations:\n"
            for r in relations:
                text += f"  - {r}\n"
        text += "Colonnes:\n" + "\n".join(cols_text)

        enriched[table] = text

    return enriched