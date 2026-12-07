from app.db.connection import get_connection

def execute_query(query):
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(query)

        rows = cursor.fetchall()

        # convert to JSON-safe format
        columns = [column[0] for column in cursor.description]

        result = [
            dict(zip(columns, row))
            for row in rows
        ]

        conn.close()
        return result

    except Exception as e:
        return {"error": str(e), "query": query}