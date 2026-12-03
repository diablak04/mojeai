# mojeai

Osobisty asystent AI Wiktora Makowskiego. Jeden silnik (`answer()`), wymienne
skorupki: terminal i strona webowa. Wiedza w `facts.yaml`, model lokalny (Qwen
przez Ollamę) z Claude API jako kalibracją.

## Struktura
- `facts.yaml` — wiedza bota (poza repo, w `.gitignore`)
- `models.py`  — adapter modelu: Qwen (lokalnie) ↔ Claude (kalibracja)
- `engine.py`  — serce: buduje prompt + woła model (`answer()`)
- `cli.py`     — terminal (panel testowy)
- `app.py` + `static/` — strona webowa z czatem (FastAPI)
- `local_settings.py` — IP serwera Ollama + nazwa modelu (poza repo)

## Setup

**1. Model (na serwerze z Ollamą):**
```bash
ollama pull qwen2.5:7b-instruct
```

**2. Twoje fakty** (plik jest w `.gitignore`):
```bash
cp facts.example.yaml facts.yaml   # potem wypełnij prawdziwymi danymi
```

**3. Ustawienia lokalne** (IP serwera Ollama, nazwa modelu — plik poza repo):
```bash
cp local_settings.example.py local_settings.py   # wpisz adres swojego serwera
```

**4. Zależności:**
```bash
pip install -r requirements.txt
```

**5. (opcjonalnie) klucz do Claude — tylko do kalibracji:**
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

## Uruchomienie

**Terminal:**
```bash
python cli.py            # lokalny Qwen
python cli.py --claude   # ten sam silnik, ale Claude (wzorzec jakości)
```

**Strona webowa:**
```bash
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```
Potem otwórz w przeglądarce: http://localhost:8000

## Roadmapa (dwa tory, jeden silnik)
- **Track A — strona (profesjonalny bot "o mnie"):** terminal ✅, czat webowy ✅,
  dalej: wpięcie w pełną stronę, avatar, głos, hologram.
- **Track B — klon piszący w stylu Wiktora (Messenger):** persona/styl, osobowość,
  tryb manualny → auto. (później)
