"""SERCE projektu. Osobny moduł - NIE zależy od terminala ani od strony.
W v2 stronę (FastAPI) podłączysz tak, że zawoła tę samą funkcję answer().
Cała 'inteligencja' v1 siedzi w tym, jak budujemy prompt poniżej."""

import os
import yaml
from models import MODELS

FACTS_PATH = os.path.join(os.path.dirname(__file__), "facts.yaml")

SYSTEM = """Jesteś asystentem Wiktora Makowskiego na jego stronie internetowej.
Odpowiadasz odwiedzającym po polsku, w jego imieniu, krótko i rzeczowo.

ZASADY (ważne):
- Korzystaj WYŁĄCZNIE z faktów na poniższej liście.
- Jeśli odpowiedzi nie ma na liście - napisz dokładnie:
  "Nie wiem, przekażę to pytanie Wiktorowi."
- Nie zmyślaj: cen, terminów, szczegółów ani niczego, czego nie ma w faktach.
- Pisz naturalnie, jak człowiek - nie wypisuj listy faktów.

FAKTY O WIKTORZE:
{fakty}
"""


def _wczytaj_fakty() -> str:
    with open(FACTS_PATH, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return "\n".join(f"- {x['pytanie']} => {x['odpowiedz'].strip()}" for x in data)


def answer(pytanie: str, model: str = "qwen") -> str:
    """Pytanie w tekście -> odpowiedź w tekście. To jest całe API silnika."""
    prompt = (
        SYSTEM.format(fakty=_wczytaj_fakty())
        + f"\n\nPYTANIE ODWIEDZAJĄCEGO: {pytanie}\nODPOWIEDŹ:"
    )
    fn = MODELS.get(model)
    if fn is None:
        raise ValueError(f"Nieznany model: {model}. Dostępne: {list(MODELS)}")
    return fn(prompt).strip()
