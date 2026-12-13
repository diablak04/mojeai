"""Trwały zapis rozmów (SQLite) - potrzebny do 'takeover' (wejścia Wiktora w czat).
Serwer staje się źródłem prawdy o historii: odwiedzający i Wiktor patrzą na tę samą
rozmowę. Tryb rozmowy: 'bot' (bot odpowiada) lub 'human' (odpowiada Wiktor, bot milczy).

Token operatora = HMAC(secret, conv_id) - link w mailu działa bez logowania, a nie
da się zgadnąć cudzej rozmowy."""

import os
import time
import secrets
import sqlite3
import hmac
import hashlib

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "data", "mojeai.db"))
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def _op_secret() -> str:
    v = os.environ.get("OPERATOR_SECRET")
    if v:
        return v
    try:
        import local_settings
        return getattr(local_settings, "OPERATOR_SECRET", "")
    except ImportError:
        return ""


def _conn():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


def init():
    with _conn() as c:
        c.execute("CREATE TABLE IF NOT EXISTS conversations "
                  "(id TEXT PRIMARY KEY, mode TEXT, created REAL, last REAL)")
        c.execute("CREATE TABLE IF NOT EXISTS messages "
                  "(id INTEGER PRIMARY KEY AUTOINCREMENT, conv_id TEXT, role TEXT, content TEXT, ts REAL)")
        c.execute("CREATE INDEX IF NOT EXISTS idx_msg_conv ON messages(conv_id, id)")
        c.execute("CREATE TABLE IF NOT EXISTS visits (day TEXT PRIMARY KEY)")


def new_conversation() -> str:
    cid = secrets.token_hex(8)
    now = time.time()
    with _conn() as c:
        c.execute("INSERT INTO conversations (id,mode,created,last) VALUES (?,?,?,?)", (cid, "bot", now, now))
    return cid


def conv_exists(cid: str) -> bool:
    with _conn() as c:
        return c.execute("SELECT 1 FROM conversations WHERE id=?", (cid,)).fetchone() is not None


def get_mode(cid: str):
    with _conn() as c:
        r = c.execute("SELECT mode FROM conversations WHERE id=?", (cid,)).fetchone()
    return r["mode"] if r else None


def set_mode(cid: str, mode: str):
    with _conn() as c:
        c.execute("UPDATE conversations SET mode=?, last=? WHERE id=?", (mode, time.time(), cid))


def add_message(cid: str, role: str, content: str) -> int:
    now = time.time()
    with _conn() as c:
        cur = c.execute("INSERT INTO messages (conv_id,role,content,ts) VALUES (?,?,?,?)",
                        (cid, role, content, now))
        c.execute("UPDATE conversations SET last=? WHERE id=?", (now, cid))
        return cur.lastrowid


def history(cid: str, limit: int = 20):
    """Historia dla modelu - rola 'wiktor' mapowana na 'assistant' (dla LLM to ta sama strona)."""
    with _conn() as c:
        rows = c.execute("SELECT role,content FROM messages WHERE conv_id=? ORDER BY id DESC LIMIT ?",
                         (cid, limit)).fetchall()
    rows = list(reversed(rows))
    return [{"role": ("assistant" if r["role"] == "wiktor" else r["role"]), "content": r["content"]} for r in rows]


def messages_after(cid: str, after: int):
    """Nowe wiadomości (id > after) - do pollingu po stronie odwiedzającego i operatora."""
    with _conn() as c:
        rows = c.execute("SELECT id,role,content,ts FROM messages WHERE conv_id=? AND id>? ORDER BY id",
                         (cid, after)).fetchall()
    return [dict(r) for r in rows]


def recent_conversations(limit: int = 30):
    with _conn() as c:
        rows = c.execute("SELECT id,mode,last FROM conversations ORDER BY last DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def unanswered_questions(limit: int = 60):
    """Pytania, na które bot odpowiedział 'Nie wiem...' (kandydaci do douczenia)."""
    with _conn() as c:
        rows = c.execute(
            "SELECT id, conv_id FROM messages WHERE role='assistant' "
            "AND (content LIKE '%Nie wiem, przeka%' OR content LIKE '%pass your question to Wiktor%') "
            "ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            u = c.execute(
                "SELECT content, ts FROM messages WHERE conv_id=? AND id<? AND role='user' "
                "ORDER BY id DESC LIMIT 1", (r["conv_id"], r["id"])
            ).fetchone()
            if u:
                out.append({"question": u["content"], "ts": u["ts"]})
    seen, res = set(), []
    for o in out:
        k = o["question"].strip().lower()
        if k and k not in seen:
            seen.add(k)
            res.append(o)
    return res


# --- świetlik: dni w miesiącu, gdy ktoś był na stronie ---
def record_visit():
    today = time.strftime("%Y-%m-%d")
    with _conn() as c:
        c.execute("INSERT OR IGNORE INTO visits(day) VALUES (?)", (today,))


def visit_month():
    import calendar
    ym = time.strftime("%Y-%m")
    y, m = int(time.strftime("%Y")), int(time.strftime("%m"))
    with _conn() as c:
        rows = c.execute("SELECT day FROM visits WHERE day LIKE ?", (ym + "%",)).fetchall()
    days = sorted(int(r["day"][8:10]) for r in rows)
    return {"year": y, "month": m, "days": days, "count": len(days),
            "days_in_month": calendar.monthrange(y, m)[1]}


# --- token admina (globalny panel 'uczenia') ---
def admin_token() -> str:
    return op_token("__admin__")


def check_admin(token: str) -> bool:
    return check_op("__admin__", token)


# --- token operatora ---
def op_token(cid: str) -> str:
    sec = _op_secret()
    if not sec:
        return ""
    return hmac.new(sec.encode(), cid.encode(), hashlib.sha256).hexdigest()[:16]


def check_op(cid: str, token: str) -> bool:
    expected = op_token(cid)
    return bool(expected) and bool(token) and hmac.compare_digest(expected, token)
