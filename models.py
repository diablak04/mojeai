"""Adapter na model - to jest 'wymienna skorupka' na mózg.
Dzięki temu silnik nie wie, czy gada z lokalnym Qwenem, czy z Claude'em.
Dokładasz tu kolejny model = dopisujesz jedną funkcję.

Każda funkcja przyjmuje LISTĘ wiadomości [{"role","content"}, ...] (z rolą
system/user/assistant) i zwraca tekst odpowiedzi. To daje pamięć rozmowy:
model widzi całą dotychczasową wymianę, nie tylko ostatnie pytanie."""

import os
import requests

# Ollama dziala na osobnej maszynie. Prawdziwe IP trzymamy LOKALNIE w local_settings.py
# (jest w .gitignore), zeby NIE trafilo do publicznego repo. Tutaj bezpieczny domyslny.
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
QWEN_MODEL = "qwen2.5:7b-instruct"
CLAUDE_MODEL = "claude-opus-4-8"   # mocny model = wzorzec kalibracyjny

# Lokalne nadpisania (IP serwera, nazwa modelu) - plik poza repo. Jesli nie istnieje, uzywamy domyslnych.
try:
    import local_settings
    OLLAMA_URL = getattr(local_settings, "OLLAMA_URL", OLLAMA_URL)
    QWEN_MODEL = getattr(local_settings, "QWEN_MODEL", QWEN_MODEL)
except ImportError:
    pass

# Endpoint czatu (messages) - wyliczamy z OLLAMA_URL niezaleznie od tego,
# czy w local_settings jest .../api/generate czy sam host.
OLLAMA_CHAT_URL = OLLAMA_URL.split("/api/")[0] + "/api/chat"


def qwen(messages: list) -> str:
    """Lokalny Qwen przez Ollamę (/api/chat - przyjmuje historię rozmowy)."""
    r = requests.post(
        OLLAMA_CHAT_URL,
        json={"model": QWEN_MODEL, "messages": messages, "stream": False},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


def claude(messages: list) -> str:
    """Claude API - do kalibracji. Claude trzyma 'system' osobno, nie w liście messages.
    Wymaga: pip install anthropic oraz zmiennej środowiskowej ANTHROPIC_API_KEY."""
    from anthropic import Anthropic
    client = Anthropic()
    system = "\n".join(m["content"] for m in messages if m["role"] == "system")
    convo = [m for m in messages if m["role"] != "system"]
    msg = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=500,
        system=system,
        messages=convo,
    )
    return msg.content[0].text


# rejestr - silnik woła po nazwie
MODELS = {"qwen": qwen, "claude": claude}
