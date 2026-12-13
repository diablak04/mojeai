"""Wiedza 'douczona' przez Wiktora z panelu - zatwierdzana ręcznie (bezpieczne,
bez auto-zatruwania). Trzymana w trwałym wolumenie (/app/data/learned.yaml), więc
przeżywa restart/rebuild. Dokładana do faktów przy KAŻDYM pytaniu (zbiór jest mały
i zaufany), więc bot zna nową odpowiedź natychmiast - bez przebudowy indeksu RAG."""

import os
import yaml

DATA_DIR = os.path.dirname(
    os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "data", "mojeai.db"))
)
LEARNED_PATH = os.path.join(DATA_DIR, "learned.yaml")


def load():
    if not os.path.exists(LEARNED_PATH):
        return []
    try:
        data = yaml.safe_load(open(LEARNED_PATH, encoding="utf-8")) or []
        return [x for x in data if isinstance(x, dict) and x.get("pytanie") and x.get("odpowiedz")]
    except Exception:
        return []


def add(pytanie: str, odpowiedz: str) -> int:
    items = load()
    items.append({"pytanie": pytanie.strip(), "odpowiedz": odpowiedz.strip()})
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(LEARNED_PATH, "w", encoding="utf-8") as f:
        yaml.safe_dump(items, f, allow_unicode=True, sort_keys=False)
    return len(items)


def delete(index: int) -> bool:
    items = load()
    if 0 <= index < len(items):
        items.pop(index)
        with open(LEARNED_PATH, "w", encoding="utf-8") as f:
            yaml.safe_dump(items, f, allow_unicode=True, sort_keys=False)
        return True
    return False


def as_facts() -> str:
    """Nauczone Q&A w formacie faktów (doklejane do promptu)."""
    return "\n".join(f"- {x['pytanie']} => {x['odpowiedz']}" for x in load())
