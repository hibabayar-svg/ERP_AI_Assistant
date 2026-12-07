"""
Frontend Streamlit — Assistant Conversationnel ERP

Communique uniquement avec le backend FastAPI
(aucun accès direct à SQL Server, Redis ou Ollama).
"""

import streamlit as st
import requests


# ============================================================
# CONFIGURATION
# ============================================================

BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="ERP AI Assistant",
    page_icon="💬",
    layout="wide"
)


# ============================================================
# STYLE
# ============================================================

st.markdown("""
<style>
    /* Bulle de question utilisateur */
    .user-bubble {
        background-color: #caf0f8;
        color: #000000;
        padding: 12px 16px;
        border-radius: 12px;
        margin: 8px 0;
        max-width: 80%;
        margin-left: auto;
        text-align: left;
    }

    /* Bulle de réponse assistant */
    .bot-bubble {
        background-color: #ffffff;
        color: #000000;
        padding: 12px 16px;
        border-radius: 12px;
        margin: 8px 0;
        max-width: 80%;
        border: 1px solid #e0e0e0;
        text-align: left;
    }

    /* Boutons en gris */
    div.stButton > button,
    div.stFormSubmitButton > button {
        background-color: #d3d3d3;
        color: #000000;
        border: none;
    }

    div.stButton > button:hover,
    div.stFormSubmitButton > button:hover {
        background-color: #b8b8b8;
        color: #000000;
    }

    .conv-title {
        font-size: 14px;
        font-weight: 500;
    }
</style>
""", unsafe_allow_html=True)


# ============================================================
# ETAT DE SESSION
# ============================================================

def init_session_state():

    defaults = {
        "token": None,
        "user_id": None,
        "service": None,
        "conversation_id": None,
        "messages": [],
        "conversations": []
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


init_session_state()


# ============================================================
# APPELS API
# ============================================================

def api_login(user_id: str, password: str):

    r = requests.post(
        f"{BASE_URL}/login",
        json={
            "user_id": user_id,
            "password": password
        }
    )

    if r.status_code != 200:
        raise Exception(
            r.json().get(
                "detail",
                "Erreur de connexion"
            )
        )

    return r.json()


def auth_headers():

    return {
        "Authorization": f"Bearer {st.session_state.token}"
    }


def api_chat(
    question: str,
    conversation_id: str | None
):

    payload = {
        "question": question
    }

    if conversation_id:
        payload["conversation_id"] = conversation_id

    r = requests.post(
        f"{BASE_URL}/chat",
        json=payload,
        headers=auth_headers()
    )

    if r.status_code != 200:
        raise Exception(
            r.json().get(
                "detail",
                "Erreur lors de la question"
            )
        )

    return r.json()


def api_list_conversations():

    r = requests.get(
        f"{BASE_URL}/conversations",
        headers=auth_headers()
    )

    if r.status_code != 200:
        return []

    return r.json().get(
        "conversations",
        []
    )


def api_get_conversation_messages(
    conversation_id: str
):

    r = requests.get(
        f"{BASE_URL}/conversations/{conversation_id}",
        headers=auth_headers()
    )

    if r.status_code != 200:
        return []

    return r.json().get(
        "messages",
        []
    )


def api_delete_conversation(
    conversation_id: str
):

    requests.delete(
        f"{BASE_URL}/conversations/{conversation_id}",
        headers=auth_headers()
    )


def api_toggle_important(
    conversation_id: str
):

    requests.patch(
        f"{BASE_URL}/conversations/{conversation_id}/important",
        headers=auth_headers()
    )


def refresh_conversations():

    st.session_state.conversations = (
        api_list_conversations()
    )


# ============================================================
# PAGE 1 — AUTHENTIFICATION
# ============================================================

def render_login_page():

    st.markdown(
        "<h2 style='text-align:center;'>S'authentifier</h2>",
        unsafe_allow_html=True
    )

    _, col, _ = st.columns(
        [1, 1.2, 1]
    )

    with col:

        with st.form("login_form"):

            user_id = st.text_input(
                "User id"
            )

            password = st.text_input(
                "User PW",
                type="password"
            )

            submitted = st.form_submit_button(
                "Se connecter",
                use_container_width=True
            )

            if submitted:

                if not user_id or not password:

                    st.error(
                        "Identifiant et mot de passe requis."
                    )

                else:

                    try:

                        data = api_login(
                            user_id,
                            password
                        )

                        st.session_state.token = data["token"]

                        st.session_state.user_id = data["user_id"]

                        st.session_state.service = data["service"]

                        st.session_state.conversation_id = None

                        st.session_state.messages = []

                        refresh_conversations()

                        st.rerun()

                    except Exception as e:

                        st.error(str(e))


# ============================================================
# SIDEBAR — HISTORIQUE
# ============================================================

def render_sidebar():

    with st.sidebar:

        st.markdown(
            f"**{st.session_state.user_id}**  \n"
            f"*{st.session_state.service}*"
        )

        # Nouvelle conversation
        if st.button(
            "+ Nouvelle conversation",
            use_container_width=True
        ):

            st.session_state.conversation_id = None

            st.session_state.messages = []

            st.rerun()

        st.markdown("---")

        st.markdown("### Historique")

        conversations = (
            st.session_state.conversations
        )

        if not conversations:

            st.caption(
                "Aucune conversation pour le moment."
            )

        for conv in conversations:

            conv_id = conv["id"]

            title = conv["title"]

            is_important = conv.get(
                "is_important",
                False
            )

            row = st.columns(
                [5, 1]
            )

            # Ouvrir conversation
            with row[0]:

                label = (
                    f"⭐ {title}"
                    if is_important
                    else title
                )

                if st.button(
                    label,
                    key=f"open_{conv_id}",
                    use_container_width=True
                ):

                    st.session_state.conversation_id = conv_id

                    st.session_state.messages = (
                        api_get_conversation_messages(
                            conv_id
                        )
                    )

                    st.rerun()

            # Menu contextuel
            with row[1]:

                with st.popover("⋮"):

                    important_label = (
                        "Retirer important"
                        if is_important
                        else "Important"
                    )

                    if st.button(
                        important_label,
                        key=f"important_{conv_id}",
                        use_container_width=True
                    ):

                        api_toggle_important(
                            conv_id
                        )

                        refresh_conversations()

                        st.rerun()

                    if st.button(
                        "Supprimer",
                        key=f"delete_{conv_id}",
                        use_container_width=True
                    ):

                        api_delete_conversation(
                            conv_id
                        )

                        # Si on supprime la conversation active
                        if (
                            st.session_state.conversation_id
                            == conv_id
                        ):

                            st.session_state.conversation_id = None

                            st.session_state.messages = []

                        refresh_conversations()

                        st.rerun()

        st.markdown("---")

        # Déconnexion
        if st.button(
            "Se déconnecter",
            use_container_width=True
        ):

            for key in [
                "token",
                "user_id",
                "service",
                "conversation_id",
                "messages",
                "conversations"
            ]:

                if key in [
                    "messages",
                    "conversations"
                ]:

                    st.session_state[key] = []

                else:

                    st.session_state[key] = None

            st.rerun()


# ============================================================
# AFFICHAGE DES DONNÉES SQL
# ============================================================

def render_data(data):

    """
    Affiche toutes les lignes retournées par le backend.

    IMPORTANT :
    Aucun [:5], [:10], head(), etc.
    Toutes les lignes sont affichées.
    """

    if not data:
        return

    if isinstance(data, list):

        st.dataframe(
            data,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# ZONE DE CHAT PRINCIPALE
# ============================================================

def render_chat_area():

    # ========================================================
    # ACCUEIL
    # ========================================================

    if (
        st.session_state.conversation_id is None
        and not st.session_state.messages
    ):

        st.markdown(
            f"""
            <h2 style='text-align:center; margin-top:80px;'>
                Hello {st.session_state.user_id} !
            </h2>
            """,
            unsafe_allow_html=True
        )

    else:

        # ====================================================
        # HISTORIQUE DES MESSAGES
        # ====================================================

        for msg in st.session_state.messages:

            # Question utilisateur
            st.markdown(
                f"""
                <div class='user-bubble'>
                    {msg['question']}
                </div>
                """,
                unsafe_allow_html=True
            )

            # Réponse assistant
            st.markdown(
                f"""
                <div class='bot-bubble'>
                    {msg['answer']}
                </div>
                """,
                unsafe_allow_html=True
            )

            # =================================================
            # AFFICHER LES DONNÉES COMPLÈTES
            # =================================================

            if msg.get("data"):

                render_data(
                    msg["data"]
                )


    # ========================================================
    # ZONE DE SAISIE
    # ========================================================

    question = st.chat_input(
        "Posez votre question..."
    )


    # ========================================================
    # TRAITEMENT DE LA QUESTION
    # ========================================================

    if question:

        # Affichage immédiat de la question
        st.markdown(
            f"""
            <div class='user-bubble'>
                {question}
            </div>
            """,
            unsafe_allow_html=True
        )


        with st.spinner(
            "Réflexion en cours..."
        ):

            try:

                response = api_chat(
                    question,
                    st.session_state.conversation_id
                )

            except Exception as e:

                st.error(str(e))

                return


        # ====================================================
        # RÉCUPÉRER L'ID DE CONVERSATION
        # ====================================================

        st.session_state.conversation_id = (
            response.get("conversation_id")
        )


        # ====================================================
        # RÉCUPÉRER LA RÉPONSE
        # ====================================================

        answer = (
            response.get("answer")
            or response.get("error")
            or "Aucune réponse."
        )


        # ====================================================
        # RÉCUPÉRER TOUTES LES DONNÉES
        # ====================================================

        data = response.get(
            "data",
            []
        )


        # ====================================================
        # SAUVEGARDER LE MESSAGE COMPLET
        # ====================================================

        st.session_state.messages.append(
            {
                "question": question,
                "answer": answer,
                "data": data
            }
        )


        # ====================================================
        # ACTUALISER L'HISTORIQUE
        # ====================================================

        refresh_conversations()


        # Recharger l'interface
        st.rerun()


# ============================================================
# ROUTAGE PRINCIPAL
# ============================================================

if not st.session_state.token:

    render_login_page()

else:

    render_sidebar()

    render_chat_area()