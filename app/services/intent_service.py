from app.llm.ollama_client import ask_llm

def detect_intent(question: str, context: str = "") -> str:
    # MODIFIÉ: ajout du paramètre context (historique récent de la conversation)
    context_block = f"\nConversation précédente:\n{context}\n" if context else ""

    prompt = f"""Classify the user's question into exactly one category:

- "DATA" if the question asks for actual data/records from the database
- "META" if the question asks about the meaning/description of a table or column,
  INCLUDING follow-up questions asking which table/column a previous answer came from
{context_block}
Question: {question}

Answer with ONLY one word: DATA or META
"""
    response = ask_llm(prompt).strip().upper()
    return "META" if "META" in response else "DATA"