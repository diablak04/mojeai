# mojeai — v1 (silnik + terminal)

Bot "o mnie" na stronę Wiktora. v1: pytanie w terminalu → odpowiedź z faktów.

## Struktura
- `facts.yaml` — Twoja wiedza (JEDYNE, co utrzymujesz ręcznie)
- `models.py`  — adapter modelu: Qwen (lokalnie) ↔ Claude (kalibracja)
- `engine.py`  — serce: buduje prompt + woła model (`answer()`)
- `cli.py`     — terminal (panel testowy)

## Setup

**1. Model lokalny (na serwerze z P2000, Linux):**
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:7b-instruct
```
Jeśli Ollama działa na innej maszynie niż ten kod — zmień `OLLAMA_URL` w `models.py`
na adres serwera, np. `http://192.168.x.x:11434/api/generate`.

**2. Twoje fakty** (plik `facts.yaml` jest w `.gitignore`, nie ma go w repo):
```bash
cp facts.example.yaml facts.yaml   # potem wypełnij prawdziwymi danymi
```

**3. Zależności Pythona:**
```bash
pip install requests pyyaml anthropic
```

**3. (opcjonalnie) klucz do Claude — tylko do kalibracji:**
```powershell
# Windows PowerShell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

## Uruchomienie
```bash
python cli.py            # lokalny Qwen
python cli.py --claude   # ten sam silnik, ale Claude (wzorzec jakości)
```

## Co dalej (zgodnie z planem)
- v2: styl (brzmi jak Ty) + czat na stronie (FastAPI woła tę samą `answer()`)
- v3: głos (TTS) + animowany avatar
- v4: hologram Pepper's ghost
