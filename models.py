"""Adapter na model - to jest 'wymienna skorupka' na mózg.
Dzięki temu silnik nie wie, czy gada z lokalnym Qwenem, czy z Claude'em.
Dokładasz tu kolejny model = dopisujesz jedną funkcję."""

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
QWEN_MODEL = "qwen2.5:7b-instruct"
CLAUDE_MODEL = "claude-opus-4-8"   # mocny model = wzorzec kalibracyjny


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
