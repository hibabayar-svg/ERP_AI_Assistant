from app.llm.ollama_client import ask_llm
from app.utils.knowledge_loader import load_table_summary

def select_relevant_tables(question: str, allowed_tables: list = None) -> list:
    table_summary = load_table_summary()

    if allowed_tables is not None:
        table_summary = {k: v for k, v in table_summary.items() if k in allowed_tables}

    summary_text = "\n".join(f"{t}: {info['description']}" for t, info in table_summary.items())

    prompt = f"""Available tables:

    {summary_text}

    Question: {question}

    Return ONLY a comma-separated list of relevant table names.
    """
    response = ask_llm(prompt)
    return [t.strip() for t in response.split(",") if t.strip() in table_summary]