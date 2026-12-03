"""Backend webowy - cienka skorupka nad silnikiem (TRACK A: strona).
Woła DOKŁADNIE ten sam engine.answer() co terminal. Zero logiki AI tutaj.

Uruchomienie (z katalogu mojeai):
    pip install fastapi uvicorn
    uvicorn app:app --reload --host 0.0.0.0 --port 8000
Potem otwórz w przeglądarce: http://localhost:8000
"""

import os
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine import answer

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")

app = FastAPI(title="mojeai")

# Pozwala stronie serwowanej z innego adresu (osobne repo strony) wolac /chat.
# Na dev: wszystkie origins. Na produkcji zawez do domeny swojej strony.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatIn(BaseModel):
    message: str
    model: str = "qwen"   # "qwen" (lokalny) albo "claude" (kalibracja)


@app.post("/chat")
def chat(inp: ChatIn):
    msg = (inp.message or "").strip()
    if not msg:
        return {"reply": "Napisz coś :)"}
    try:
        return {"reply": answer(msg, model=inp.model)}
    except Exception as e:
        # np. serwer Ollama nieosiągalny albo brak klucza do Claude
        return {"reply": f"[błąd silnika: {e}]"}


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))
