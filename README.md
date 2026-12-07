# ERP AI Assistant

Assistant conversationnel intelligent permettant d'interroger une base de données ERP en langage naturel.  
Le système combine un backend **FastAPI**, une interface **Streamlit** et des modèles **Ollama** exécutés localement pour générer des requêtes SQL sécurisées, les exécuter sur **SQL Server** et restituer des réponses claires en français.

## Fonctionnalités principales

- **Text-to-SQL sécurisé** : génération de requêtes SQL à partir de questions en langage naturel, avec validation stricte en lecture seule (`SELECT` uniquement, blocage des instructions destructrices).
- **Boucle d'auto-correction** : en cas d'erreur d'exécution ou de syntaxe, le modèle corrige automatiquement la requête (jusqu'à 3 tentatives).
- **Mémoire & RAG sémantique** : mémorisation des requêtes validées dans **Redis** avec embeddings locaux (`nomic-embed-text`) et recherche par similarité cosinus pour réutiliser les meilleurs exemples.
- **Détection d'intention (`META` vs données)** : répond directement aux questions sur la structure des tables et colonnes à l'aide du dictionnaire métier (`business_dictionary.json`, `table_summary.json`).
- **Sécurité & contrôle d'accès par rôle (RBAC)** : authentification par token (`Bearer`) et filtrage des tables autorisées selon le rôle/service de l'utilisateur (`role_access.json`).
- **Gestion multi-conversations** : création, historique, reprise et mise en favoris des conversations.

## Stack technique

- **Backend** : Python, FastAPI ([app/main.py](app/main.py))
- **Frontend** : Streamlit ([frontend/streamlit_app.py](frontend/streamlit_app.py))
- **LLM & Embeddings** : Ollama en local (`qwen3-coder:30b` pour la génération, `nomic-embed-text` pour les embeddings)
- **Base de données ERP** : Microsoft SQL Server (`pyodbc` / ODBC Driver 18)
- **Cache, historique & mémoire RAG** : Redis

## Structure du projet

```text
ERP_AI_Assistant/
├── app/
│   ├── controllers/        # Endpoints FastAPI (/login, /chat, /conversations...)
│   ├── db/                 # Connexions SQL Server et Redis
│   ├── knowledge/          # Dictionnaire métier, résumés de tables et accès par rôle
│   ├── llm/                # Client Ollama local
│   ├── models/             # Modèles utilisateurs
│   ├── repositories/       # Exécution des requêtes SQL
│   ├── services/           # Logique métier (intent, schéma, RAG, validation, chat)
│   └── utils/              # Extraction de schéma et chargement des connaissances
├── frontend/
│   └── streamlit_app.py    # Interface utilisateur conversationnelle
├── full_schema.json
└── requirements.txt
```

## Prérequis

- Python 3.10+
- **Ollama** lancé en local (`http://localhost:11434`) avec les modèles `qwen3-coder:30b` et `nomic-embed-text`
- **Redis** actif
- **SQL Server** accessible avec `ODBC Driver 18 for SQL Server`

## Lancement rapide

1. **Installer les dépendances** :
   ```bash
   pip install -r requirements.txt
   ```
2. **Configurer les variables d'environnement** dans un fichier `.env`.
3. **Lancer le backend FastAPI** :
   ```bash
   uvicorn app.main:app --reload
   ```
4. **Lancer l'interface Streamlit** :
   ```bash
   streamlit run frontend/streamlit_app.py
   ```