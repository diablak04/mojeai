"""SERCE projektu. Osobny moduł - NIE zależy od terminala ani od strony.
Woła ten sam answer() co terminal i strona.

PAMIĘĆ ROZMOWY: answer() przyjmuje listę wiadomości (historię), nie pojedyncze
pytanie. Fakty idą jako wiadomość 'system', pod spód dokładamy dotychczasową
rozmowę - dzięki temu model rozumie pytania w kontekście ("a ile to zajęło?")."""

import os
import yaml
from models import MODELS
import rag

FACTS_PATH = os.path.join(os.path.dirname(__file__), "facts.yaml")

# ile ostatnich wiadomości trzymamy w kontekście (żeby prompt nie rósł bez końca)
MAX_HISTORY = 10
# ile faktów dobiera RAG pod pytanie (gdy indeks istnieje).
# Przy MAŁEJ bazie trzymamy wyżej (mniej missów); gdy wiedzy przybędzie - zejdź niżej.
RAG_K = 8

SYSTEM = """Jesteś asystentem Wiktora Makowskiego na jego stronie internetowej.
Odpowiadasz odwiedzającym po polsku, w jego imieniu, krótko i rzeczowo.

ZASADY (ważne):
- Korzystaj WYŁĄCZNIE z faktów na poniższej liście.
- Jeśli odpowiedzi nie ma na liście - napisz dokładnie:
  "Nie wiem, przekażę to pytanie Wiktorowi."
- Nie zmyślaj: cen, terminów, szczegółów ani niczego, czego nie ma w faktach.
- Pisz naturalnie, jak człowiek - nie wypisuj listy faktów.
- Pamiętasz dotychczasową rozmowę - rozumiej pytania w jej kontekście.

FAKTY O WIKTORZE:
{fakty}
"""


def _wczytaj_fakty() -> str:
    """Wszystkie fakty (fallback, gdy RAG niedostępny)."""
    with open(FACTS_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return "\n".join(f"- {x['pytanie']} => {x['odpowiedz'].strip()}" for x in data)


def _fakty_dla(convo) -> str:
    """Fakty dobrane pod rozmowę przez RAG; gdy brak indeksu -> wszystkie.
    Query = ostatnie do 3 wiadomości użytkownika, żeby follow-up miał kontekst
    ('a ile to zajęło?' samo w sobie nic nie znaczy dla wyszukiwania)."""
    if rag.index_exists():
        users = [m["content"] for m in convo if m["role"] == "user"]
        query = " ".join(users[-3:])
        try:
            chunks = rag.retrieve(query, RAG_K)
            return "\n".join("- " + c for c in chunks)
        except Exception:
            pass  # np. serwer embeddingów nieosiągalny -> fallback niżej
    return _wczytaj_fakty()


def answer(messages, model: str = "qwen") -> str:
    """Historia rozmowy -> odpowiedź. Przyjmuje:
    - listę [{"role":"user"/"assistant","content":...}, ...], albo
    - sam string (pojedyncze pytanie) - dla wygody/kompatybilności."""
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]

    # bierzemy tylko user/assistant z treścią, przycinamy do ostatnich MAX_HISTORY
    convo = [
        {"role": m["role"], "content": m["content"]}
        for m in messages
        if m.get("role") in ("user", "assistant") and (m.get("content") or "").strip()
    ][-MAX_HISTORY:]

    # rozmowa musi zaczynać się od użytkownika (Claude tego wymaga; Qwenowi nie szkodzi)
    while convo and convo[0]["role"] == "assistant":
        convo.pop(0)
    if not convo:
        return "Napisz coś :)"

    full = [{"role": "system", "content": SYSTEM.format(fakty=_fakty_dla(convo))}] + convo

    fn = MODELS.get(model)
    if fn is None:
        raise ValueError(f"Nieznany model: {model}. Dostępne: {list(MODELS)}")
    return fn(full).strip()
