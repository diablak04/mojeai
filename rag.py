"""RAG - wyszukiwanie faktów po ZNACZENIU (embeddingi) zamiast wklejania wszystkich.

Dwie fazy:
  FAZA 1 (build, raz): facts.yaml -> embedding każdego faktu -> rag_index.json
  FAZA 2 (retrieve):   pytanie -> embedding -> K najbliższych faktów znaczeniowo

Model embeddingowy działa w Ollamie. Najpierw na serwerze:
    ollama pull nomic-embed-text
Potem zbuduj indeks (po każdej zmianie facts.yaml uruchom ponownie):
    python rag.py build

Przy małej/średniej bazie NIE potrzeba bazy wektorowej - lista + cosine w czystym
Pythonie wystarcza. Gdy chunków będą tysiące -> Chroma / FAISS / sqlite-vec.
"""

import os
import json
import math
import requests
import yaml

from models import OLLAMA_URL  # żeby wziąć ten sam host co model czatowy

EMBED_MODEL = "nomic-embed-text"
try:
    import local_settings
    EMBED_MODEL = getattr(local_settings, "EMBED_MODEL", EMBED_MODEL)
except ImportError:
    pass

OLLAMA_EMBED_URL = OLLAMA_URL.split("/api/")[0] + "/api/embeddings"
HERE = os.path.dirname(os.path.abspath(__file__))
FACTS_PATH = os.path.join(HERE, "facts.yaml")
INDEX_PATH = os.path.join(HERE, "rag_index.json")


def embed(text: str):
    r = requests.post(
        OLLAMA_EMBED_URL,
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embedding"]


def _facts_as_chunks():
    data = yaml.safe_load(open(FACTS_PATH, encoding="utf-8"))
    # każdy fakt = jeden chunk "pytanie => odpowiedź"
    return [f"{x['pytanie']} => {x['odpowiedz'].strip()}" for x in data]


def build():
    """FAZA 1 - zbuduj indeks embeddingów z facts.yaml."""
    chunks = _facts_as_chunks()
    index = [{"text": c, "vec": embed(c)} for c in chunks]
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(index, f)
    print(f"RAG index zbudowany: {len(index)} chunków -> {INDEX_PATH}")


def _cos(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


_INDEX = None


def _load():
    global _INDEX
    if _INDEX is None:
        with open(INDEX_PATH, encoding="utf-8") as f:
            _INDEX = json.load(f)
    return _INDEX


def index_exists() -> bool:
    return os.path.exists(INDEX_PATH)


def retrieve(query: str, k: int = 5):
    """FAZA 2 - zwróć K najbardziej pasujących faktów (teksty)."""
    index = _load()
    qv = embed(query)
    ranked = sorted(index, key=lambda it: _cos(qv, it["vec"]), reverse=True)
    return [it["text"] for it in ranked[:k]]


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "build":
        build()
    else:
        print("Użycie: python rag.py build")
