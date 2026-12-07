from app.services.intent_service import detect_intent
from app.services.access_service import get_allowed_tables
from app.services.table_selector_service import select_relevant_tables
from app.services.schema_service import get_schema
from app.services.llm_service import generate_sql_from_llm, generate_natural_response, clean_sql
from app.services.validation_service import validate_sql
from app.repositories.sql_repository import execute_query
from app.services.history_service import save_to_history, create_conversation, get_conversation_messages
from app.utils.knowledge_loader import load_table_summary, load_business_dictionary
from app.llm.ollama_client import ask_llm
from app.services.memory_service import save_good_query, get_similar_good_queries  # ===== MÉMOIRE + RAG =====


def build_context(user_id: str, conversation_id: str) -> str:
    messages = get_conversation_messages(user_id, conversation_id)
    recent = messages[-3:]
    context_lines = []
    for m in recent:
        context_lines.append(f"Q: {m['question']}\nR: {m['answer']}")
    return "\n".join(context_lines)


def check_forbidden_table_mention(question: str, allowed_tables: list) -> str:
    all_tables = load_table_summary().keys()
    question_lower = question.lower()

    for table in all_tables:
        if table.lower() in question_lower and allowed_tables is not None and table not in allowed_tables:
            return f"Vous n'avez pas accès à la table '{table}' avec votre rôle actuel."
    return None


def answer_meta_question(question: str, allowed_tables: list, context: str = "") -> str:
    table_summary = load_table_summary()
    business_dict = load_business_dictionary()

    if allowed_tables is not None:
        table_summary = {k: v for k, v in table_summary.items() if k in allowed_tables}

    knowledge = "Tables:\n" + "\n".join(f"{t}: {i.get('description', '')}" for t, i in table_summary.items())
    knowledge += "\n\nColonnes:\n" + "\n".join(f"{c}: {i['meaning']}" for c, i in business_dict.items())

    context_block = f"\nConversation précédente:\n{context}\n" if context else ""

    prompt = f"""Tu es un assistant qui explique la signification des tables et colonnes d'un ERP.

Contexte métier (uniquement les tables auxquelles l'utilisateur a accès):
{knowledge}
{context_block}
Question: {question}

RÈGLE STRICTE:
- Si la question porte sur une table, une colonne ou une donnée qui n'apparaît PAS dans le contexte métier ci-dessus,
  réponds UNIQUEMENT: "Vous n'avez pas accès à cette information avec votre rôle actuel."
- Ne tente JAMAIS de deviner ou d'improviser une réponse à partir d'informations non fournies.
- Réponds en français, de façon claire et concise, en te basant uniquement sur le contexte fourni.
"""
    return ask_llm(prompt)


def process_question(question: str, user, conversation_id: str = None):
    is_new = conversation_id is None
    if is_new:
        conversation_id = create_conversation(user.user_id, question)
        context = ""
    else:
        context = build_context(user.user_id, conversation_id)

    allowed_tables = get_allowed_tables(user)

    forbidden_check = check_forbidden_table_mention(question, allowed_tables)
    if forbidden_check:
        save_to_history(user.user_id, conversation_id, question, None, forbidden_check)
        return {"question": question, "answer": forbidden_check, "conversation_id": conversation_id}

    intent = detect_intent(question, context)

    if intent == "META":
        answer = answer_meta_question(question, allowed_tables, context)
        save_to_history(user.user_id, conversation_id, question, None, answer)
        return {"question": question, "answer": answer, "conversation_id": conversation_id}

    selected_tables = select_relevant_tables(question, allowed_tables)
    if not selected_tables:
        no_table_answer = "Je n'ai trouvé aucune table pertinente pour répondre à cette question."
        save_to_history(user.user_id, conversation_id, question, None, no_table_answer)
        return {
            "question": question,
            "error": "Aucune table autorisée pour répondre à cette question.",
            "answer": no_table_answer,
            "conversation_id": conversation_id
        }

    schema = get_schema(selected_tables)

    # ===== MÉMOIRE / RAG =====
    good_examples = get_similar_good_queries(question, limit=3)

    # ===== BOUCLE DE CORRECTION (Self-Correction) =====
    max_attempts = 3
    sql_query = None
    result = None
    last_error = None

    for attempt in range(max_attempts):
        if attempt == 0:
            sql_query = generate_sql_from_llm(question, schema, context, good_examples)


        else:
            # Demande de correction — on rappelle le VRAI schéma pour éviter que le modèle invente des colonnes
            schema_text = "\n\n".join(schema.values())
            correction_prompt = f"""La requête SQL suivante a échoué.
            Question originale: {question}
            SQL incorrect: {sql_query}
            Erreur: {last_error}

            Voici le schéma RÉEL des tables (les seuls noms de colonnes valides) :
            {schema_text}

            RÈGLES IMPORTANTES à respecter dans la correction :
            - Utilise UNIQUEMENT les colonnes listées ci-dessus.
            - Si tu agrèges/sommes un montant monétaire (Doc_TTTC, Doc_THT, etc.), tu DOIS le convertir en TND avec (Doc_TTTC * Doc_Devise_Cours). N'exclus JAMAIS des documents en filtrant sur Devise_Code pour éviter le problème — convertis toujours, ne filtre jamais les devises pour "simplifier".

            Corrige la requête. Retourne UNIQUEMENT le SQL corrigé, rien d'autre.
            """
            raw = ask_llm(correction_prompt)
            sql_query = clean_sql(raw)

        print(f"SQL GENERATED (tentative {attempt + 1}):", sql_query)

        if not validate_sql(sql_query):
            last_error = "Requête refusée (non-SELECT détectée)"
            continue

        result = execute_query(sql_query)

        if isinstance(result, dict) and "error" in result:
            last_error = result["error"]
            continue
        else:
            # Succès → on sauvegarde dans la mémoire
            save_good_query(question, sql_query)  # ===== MÉMOIRE =====
            break
    if isinstance(result, dict) and "error" in result:
        error_answer = "Je n'ai pas réussi à générer une requête valide pour répondre à cette question. Merci de reformuler ou de contacter l'administrateur."
        save_to_history(user.user_id, conversation_id, question, sql_query, error_answer)
        return {
            "question": question,
            "sql": sql_query,
            "data": result,
            "answer": error_answer,
            "conversation_id": conversation_id
        }

   

    answer = generate_natural_response(question, sql_query, result)
    save_to_history(user.user_id, conversation_id, question, sql_query, answer)

    return {
        "question": question,
        "sql": sql_query,
        "data": result,
        "answer": answer,
        "conversation_id": conversation_id
    }