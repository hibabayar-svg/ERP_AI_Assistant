import requests


def ask_llm(prompt: str) -> str:

    try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "qwen3-coder:30b",
                "prompt": prompt,
                "stream": False,
            },
            timeout=180,
        )
        data = response.json()

    except requests.exceptions.ConnectionError:
        raise Exception("Ollama n'est pas lancé (localhost:11434 injoignable)")

    if "response" not in data:
        raise Exception(f"Erreur Ollama: {data}")

    return data["response"].strip() 