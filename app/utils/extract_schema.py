import pyodbc
import json

def get_connection():
    return pyodbc.connect(
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=.\\SQLEXPRESS;"
        "DATABASE=DEVPACK;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

def extract_full_schema():
    conn = get_connection()
    cursor = conn.cursor()

    # ========== 1. Tables + Colonnes ==========
    cursor.execute("""
        SELECT 
            t.TABLE_NAME,
            c.COLUMN_NAME,
            c.DATA_TYPE,
            c.IS_NULLABLE,
            c.CHARACTER_MAXIMUM_LENGTH
        FROM INFORMATION_SCHEMA.TABLES t
        JOIN INFORMATION_SCHEMA.COLUMNS c 
            ON t.TABLE_NAME = c.TABLE_NAME
        WHERE t.TABLE_TYPE = 'BASE TABLE'
        ORDER BY t.TABLE_NAME, c.ORDINAL_POSITION
    """)

    tables = {}
    for row in cursor.fetchall():
        table, column, dtype, nullable, length = row
        if table not in tables:
            tables[table] = []
        tables[table].append({
            "column": column,
            "type": dtype,
            "nullable": nullable,
            "length": length
        })

    # ========== 2. Relations (Foreign Keys) ==========
    cursor.execute("""
        SELECT 
            fk.name AS FK_Name,
            OBJECT_NAME(fk.parent_object_id) AS TableName,
            COL_NAME(fc.parent_object_id, fc.parent_column_id) AS ColumnName,
            OBJECT_NAME(fk.referenced_object_id) AS ReferencedTable,
            COL_NAME(fc.referenced_object_id, fc.referenced_column_id) AS ReferencedColumn
        FROM sys.foreign_keys AS fk
        INNER JOIN sys.foreign_key_columns AS fc 
            ON fk.object_id = fc.constraint_object_id
        ORDER BY TableName
    """)

    relations = []
    for row in cursor.fetchall():
        relations.append({
            "fk_name": row.FK_Name,
            "table": row.TableName,
            "column": row.ColumnName,
            "referenced_table": row.ReferencedTable,
            "referenced_column": row.ReferencedColumn
        })

    conn.close()

    # ========== Résultat final ==========
    result = {
        "tables": tables,
        "relations": relations
    }

    # Sauvegarde dans un fichier JSON
    with open("full_schema.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print("✅ Schéma extrait avec succès !")
    print(f"→ Nombre de tables : {len(tables)}")
    print(f"→ Nombre de relations : {len(relations)}")
    print("→ Fichier généré : full_schema.json")

    return result


if __name__ == "__main__":
    extract_full_schema()