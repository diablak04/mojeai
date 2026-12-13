"""Backend webowy - cienka skorupka nad silnikiem + trwałe rozmowy (takeover).

Rozmowa żyje w SQLite (db.py). Tryb 'bot' = bot odpowiada; 'human' = odpowiada
Wiktor (bot milczy). Odwiedzający i operator odpytują /conv i /op o nowe wiadomości.

Uruchomienie:  uvicorn app:app --host 0.0.0.0 --port 8000
"""

import os
from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from engine import answer
import notify
import ratelimit
import db
import learn
import stats

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")

db.init()

app = FastAPI(title="mojeai")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


def _cfg(name, default):
    v = os.environ.get(name)
    if v is not None:
        return v
    try:
        import local_settings
        return getattr(local_settings, name, default)
    except ImportError:
        return default


def _cfg_int(name, default):
    try:
        return int(_cfg(name, default))
    except (TypeError, ValueError):
        return default


RATE_LIMIT = _cfg_int("RATE_LIMIT", 20)
RATE_WINDOW_SEC = _cfg_int("RATE_WINDOW_SEC", 300)
PUBLIC_BASE_URL = _cfg("PUBLIC_BASE_URL", "http://100.67.152.25:8090")


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "?"


def _op_link(cid: str) -> str:
    tok = db.op_token(cid)
    return f"{PUBLIC_BASE_URL}/op?c={cid}&t={tok}" if tok else ""


def _powiadom(cid: str, pytanie: str, odpowiedz: str):
    """Mail z pytaniem, odpowiedzią bota i linkiem do wejścia w rozmowę."""
    try:
        link = _op_link(cid)
        body = f"PYTANIE:\n{pytanie}\n\nODPOWIEDŹ BOTA:\n{odpowiedz}\n"
        if link:
            body += f"\nWejdź i odpowiedz na żywo:\n{link}\n"
        notify.send("mojeai: nowe pytanie na stronie", body)
    except Exception:
        pass


# ---------------- ODWIEDZAJĄCY ----------------

class ChatIn(BaseModel):
    message: str
    conv_id: str | None = None
    model: str = "qwen"


@app.post("/chat")
def chat(inp: ChatIn, bg: BackgroundTasks, request: Request):
    if not ratelimit.allow(_client_ip(request), RATE_LIMIT, RATE_WINDOW_SEC):
        return {"error": "rate_limited",
                "reply": "Za dużo wiadomości w krótkim czasie — daj mi chwilę i napisz ponownie. 🙂"}

    msg = (inp.message or "").strip()
    if not msg:
        return {"error": "empty"}

    cid = inp.conv_id if (inp.conv_id and db.conv_exists(inp.conv_id)) else db.new_conversation()
    user_mid = db.add_message(cid, "user", msg)

    mode = db.get_mode(cid)
    if mode == "human":
        # Wiktor przejął - bot milczy, tylko powiadamiamy
        if notify.enabled():
            bg.add_task(_powiadom, cid, msg, "[tryb: czekam, aż odpiszesz na żywo]")
        return {"conv_id": cid, "user_mid": user_mid, "human": True}

    # tryb bot: odpowiada model (z pamięcią z bazy)
    try:
        reply = answer(db.history(cid), model=inp.model)
    except Exception as e:
        return {"conv_id": cid, "user_mid": user_mid, "reply": f"[błąd silnika: {e}]"}
    db.add_message(cid, "assistant", reply)

    if notify.enabled():
        bg.add_task(_powiadom, cid, msg, reply)

    return {"conv_id": cid, "user_mid": user_mid, "reply": reply}


@app.get("/visit")
def visit():
    try:
        db.record_visit()
    except Exception:
        pass
    return db.visit_month()


@app.get("/stats")
def server_stats():
    try:
        return stats.collect()
    except Exception as e:
        return {"error": str(e)}


@app.get("/conv/{cid}/messages")
def conv_messages(cid: str, after: int = 0):
    if not db.conv_exists(cid):
        return {"messages": [], "mode": None}
    return {"messages": db.messages_after(cid, after), "mode": db.get_mode(cid)}


# ---------------- OPERATOR (Wiktor) ----------------

class OpReply(BaseModel):
    token: str
    content: str


class OpToken(BaseModel):
    token: str


@app.get("/op/{cid}/messages")
def op_messages(cid: str, t: str = "", after: int = 0, response=None):
    from fastapi.responses import JSONResponse
    if not db.check_op(cid, t):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return {"messages": db.messages_after(cid, after), "mode": db.get_mode(cid)}


@app.post("/op/{cid}/reply")
def op_reply(cid: str, inp: OpReply):
    from fastapi.responses import JSONResponse
    if not db.check_op(cid, inp.token):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    content = (inp.content or "").strip()
    if not content:
        return {"ok": False}
    db.set_mode(cid, "human")   # wejście Wiktora wycisza bota
    mid = db.add_message(cid, "wiktor", content)
    return {"ok": True, "mid": mid}


@app.post("/op/{cid}/release")
def op_release(cid: str, inp: OpToken):
    from fastapi.responses import JSONResponse
    if not db.check_op(cid, inp.token):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    db.set_mode(cid, "bot")
    return {"ok": True}


# ---------------- PANEL UCZENIA (Wiktor) ----------------

class LearnIn(BaseModel):
    token: str
    question: str
    answer: str


class ForgetIn(BaseModel):
    token: str
    index: int


@app.get("/admin/data")
def admin_data(t: str = ""):
    from fastapi.responses import JSONResponse
    if not db.check_admin(t):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return {"unanswered": db.unanswered_questions(), "learned": learn.load()}


@app.post("/admin/learn")
def admin_learn(inp: LearnIn):
    from fastapi.responses import JSONResponse
    if not db.check_admin(inp.token):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    q, a = (inp.question or "").strip(), (inp.answer or "").strip()
    if not q or not a:
        return {"ok": False}
    return {"ok": True, "count": learn.add(q, a)}


@app.post("/admin/forget")
def admin_forget(inp: ForgetIn):
    from fastapi.responses import JSONResponse
    if not db.check_admin(inp.token):
        return JSONResponse({"error": "forbidden"}, status_code=403)
    return {"ok": learn.delete(inp.index)}


# ---------------- STRONY ----------------

app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/op")
def op_page():
    return FileResponse(os.path.join(STATIC, "op.html"))


@app.get("/admin")
def admin_page():
    return FileResponse(os.path.join(STATIC, "admin.html"))


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))
