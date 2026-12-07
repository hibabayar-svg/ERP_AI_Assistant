import re
from app.llm.ollama_client import ask_llm
from app.utils.knowledge_loader import load_business_dictionary


def clean_sql(text: str) -> str:
    """
    Nettoie la réponse du LLM pour obtenir uniquement une requête SQL valide.
    Convertit également LIMIT N en SELECT TOP N pour SQL Server.
    """

    text = text.replace("```sql", "").replace("```", "").strip()

    match = re.search(r"LIMIT\s+(\d+)", text, re.IGNORECASE)

    if match:
        n = match.group(1)

        text = re.sub(
            r"\s*LIMIT\s+\d+\s*;?",
            "",
            text,
            flags=re.IGNORECASE
        ).strip()

        text = re.sub(
            r"^SELECT",
            f"SELECT TOP {n}",
            text,
            count=1,
            flags=re.IGNORECASE
        )

    return text.rstrip(";").strip()


def generate_sql_from_llm(
    question: str,
    schema: dict,
    context: str = "",
    good_examples: list = None
) -> str:
    """
    Génère une requête SQL Server à partir de la question utilisateur.
    """

    schema_text = "\n\n".join(schema.values())

    context_block = (
        f"\nConversation précédente:\n{context}\n"
        if context
        else ""
    )

    # ============================================================
    # FEW-SHOT
    # ============================================================

    few_shot = """
Exemples de bonnes requêtes :

Question: Quel est le montant total de tous les avoirs pendant le mois de janvier 2026 ?
SQL:
SELECT SUM(Document.Doc_TTTC * Document.Doc_Devise_Cours) AS MontantTotalAvoirsTND
FROM Document
WHERE Document.Doc_Type = 'AVC'
  AND Document.Doc_Date >= '2026-01-01'
  AND Document.Doc_Date < '2026-02-01'


Question: Qui est le meilleur client ?
SQL:
SELECT TOP 1
    Document.Tiers_code,
    Document.Doc_RS,
    SUM(Document.Doc_TTTC * Document.Doc_Devise_Cours) AS TotalCA
FROM Document
WHERE Document.Doc_Valide >= 1
GROUP BY
    Document.Tiers_code,
    Document.Doc_RS
ORDER BY TotalCA DESC


Question: Quels sont les articles les plus vendus ?
SQL:
SELECT TOP 10
    DocumentD.Art_Code,
    DocumentD.Art_Des,
    SUM(
        CASE
            WHEN Document.Doc_Type IN ('FACT','FACTL','FACTV','FACA13')
                THEN DocumentD.DocD_Q
            WHEN Document.Doc_Type = 'AVC'
                THEN -DocumentD.DocD_Q
            ELSE 0
        END
    ) AS QuantiteTotaleVendue
FROM DocumentD
INNER JOIN Document
    ON Document.Doc_Num = DocumentD.Doc_Num
WHERE Document.Doc_Valide >= 1
  AND Document.Doc_Type IN (
      'FACT',
      'FACTL',
      'FACTV',
      'FACA13',
      'AVC'
  )
GROUP BY
    DocumentD.Art_Code,
    DocumentD.Art_Des
ORDER BY QuantiteTotaleVendue DESC


Question: Liste des fournisseurs
SQL:
SELECT
    Tiers.Tiers_code,
    Tiers.Tiers_RS,
    Tiers.Tiers_Adresse,
    Tiers.Tiers_Ville
FROM Tiers
INNER JOIN TiersType
    ON Tiers.Tiers_Type = TiersType.Tiers_Type
WHERE
    TiersType.TiersType_Label LIKE '%Fournisseur%'
    OR Tiers.Tiers_Type = '02'
"""

    # ============================================================
    # MÉMOIRE / RAG
    # ============================================================

    memory_block = ""

    if good_examples:
        memory_block = "\nExemples similaires déjà réussis:\n"

        for ex in good_examples:
            memory_block += (
                f"Question: {ex['question']}\n"
                f"SQL:\n{ex['sql']}\n\n"
            )

    # ============================================================
    # PROMPT SQL
    # ============================================================

    prompt = f"""
You are a SQL Server (T-SQL) expert specialized in ERP systems.

Schéma des tables (avec descriptions et relations) :
{schema_text}

{few_shot}

{memory_block}

{context_block}

CRITICAL RULES:

- SQL Server does NOT support LIMIT.
  Use "SELECT TOP N ..." instead when a limit is explicitly requested.

- Only SELECT queries.

- Never invent tables or columns.

- ALWAYS prefix every column with its table name or alias when using JOIN.

- Use the exact join columns indicated in the "Relations" section.

- IMPORTANT:
  When summing/aggregating monetary amounts
  (Doc_TTTC, Doc_THT, etc.) across documents that may be
  in different currencies, ALWAYS convert to TND first using:

  (Doc_TTTC * Doc_Devise_Cours)

  Never sum raw amounts across different Devise_Code values
  without conversion.

- IMPORTANT:
  When calculating sales/revenue/quantities sold,
  ONLY include actual sales invoice types:

  Doc_Type IN ('FACT','FACTL','FACTV','FACA13')

  and SUBTRACT credit notes/avoirs:

  Doc_Type = 'AVC'

  NEVER include purchase orders (CMD), delivery notes (BLC),
  or other non-sales document types.

- NEVER generate a WHERE clause that excludes specific named
  values based on names mentioned in a previous natural-language answer.

- For follow-up requests like:
  "les autres",
  "the rest",
  "liste les X autres"

  generate the SAME base query as before without artificial exclusions.

- IMPORTANT:
  When the user asks for a COMPLETE/TOTAL list of:
  tiers, clients, fournisseurs or products,

  DO NOT add TOP.

  The SQL query MUST return ALL matching rows.

- Only use TOP when the user explicitly requests a limited number,
  for example:
  "les 10 meilleurs clients",
  "les 5 premiers fournisseurs",
  "top 10 produits".

- Do NOT limit the result just because the number of rows may be large.

- Return ONLY the SQL query.
- No explanation.
- No markdown.

Question:
{question}
"""

    raw_sql = ask_llm(prompt)

    return clean_sql(raw_sql)


def generate_natural_response(
    question: str,
    sql_query: str,
    data
) -> str:
    """
    Génère uniquement un message court concernant le résultat.

    IMPORTANT:
    Les données complètes ne doivent PAS être envoyées au LLM
    pour être résumées.
    Elles sont retournées séparément dans 'data' et doivent être
    affichées directement par le frontend.
    """

    if isinstance(data, list):
        row_count = len(data)

        if row_count == 0:
            return "Aucun résultat trouvé."

        return f"{row_count} résultat(s) trouvé(s)."

    if isinstance(data, dict) and "error" in data:
        return "Une erreur est survenue lors de l'exécution de la requête."

    return "Résultat obtenu."