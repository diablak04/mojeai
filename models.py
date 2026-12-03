"""Adapter na model - to jest 'wymienna skorupka' na mózg.
Dzięki temu silnik nie wie, czy gada z lokalnym Qwenem, czy z Claude'em.
Dokładasz tu kolejny model = dopisujesz jedną funkcję."""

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


def qwen(prompt: str) -> str:
    """Lokalny Qwen przez Ollamę (serwer z P2000)."""
    r = requests.post(
        OLLAMA_URL,
        json={"model": QWEN_MODEL, "prompt": prompt, "stream": False},
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["response"]


def claude(prompt: str) -> str:
    """Claude API - używany do kalibracji ('czy problem jest w modelu, czy w promptcie?').
    Wymaga: pip install anthropic  oraz zmiennej środowiskowej ANTHROPIC_API_KEY."""
    from anthropic import Anthropic
    client = Anthropic()
    msg = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return msg.content[0].text


# rejestr - silnik woła po nazwie
MODELS = {"qwen": qwen, "claude": claude}
