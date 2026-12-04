"""Backend webowy - cienka skorupka nad silnikiem (TRACK A: strona).
Woła DOKŁADNIE ten sam engine.answer() co terminal. Zero logiki AI tutaj.

Uruchomienie (z katalogu mojeai):
    pip install -r requirements.txt
    uvicorn app:app --reload --host 0.0.0.0 --port 8000
Potem otwórz w przeglądarce: http://localhost:8000

Pamięć rozmowy: frontend wysyła całą historię w polu `messages`
([{"role":"user"/"assistant","content":...}, ...]). Backend zostaje bezstanowy.
"""

import os
from fastapi import FastAPI, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine import answer
import notify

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


class Message(BaseModel):
    role: str
    content: str


class ChatIn(BaseModel):
    messages: list[Message] | None = None   # cała historia rozmowy (zalecane)
    message: str | None = None              # pojedyncze pytanie (kompatybilność)
    model: str = "qwen"                     # "qwen" (lokalny) albo "claude" (kalibracja)


def _powiadom(pytanie: str, odpowiedz: str):
    """Mail z pytaniem i odpowiedzią - w tle, błąd nie może wywalić czatu."""
    try:
        notify.send(
            "mojeai: nowe pytanie na stronie",
            f"PYTANIE ODWIEDZAJĄCEGO:\n{pytanie}\n\nODPOWIEDŹ BOTA:\n{odpowiedz}",
        )
    except Exception:
        pass


@app.post("/chat")
def chat(inp: ChatIn, bg: BackgroundTasks):
    if inp.messages:
        convo = [{"role": m.role, "content": m.content} for m in inp.messages]
    elif inp.message and inp.message.strip():
        convo = [{"role": "user", "content": inp.message.strip()}]
    else:
        return {"reply": "Napisz coś :)"}
    try:
        reply = answer(convo, model=inp.model)
    except Exception as e:
        # np. serwer Ollama nieosiągalny albo brak klucza do Claude
        return {"reply": f"[błąd silnika: {e}]"}

    # powiadomienie mailowe w tle (tylko jeśli skonfigurowane w local_settings)
    if notify.enabled():
        last_q = next((m["content"] for m in reversed(convo) if m["role"] == "user"), "")
        bg.add_task(_powiadom, last_q, reply)

    return {"reply": reply}


app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))
