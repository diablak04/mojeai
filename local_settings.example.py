# SZABLON. Skopiuj do local_settings.py i wpisz swoje wartosci:
#     cp local_settings.example.py local_settings.py
# local_settings.py jest w .gitignore - nie trafia do repo (trzyma IP serwera itp.).

# Adres maszyny z Ollama (endpoint /api/generate):
OLLAMA_URL = "http://localhost:11434/api/generate"

# Nazwa modelu w Ollamie (sprawdz: `ollama list`):
QWEN_MODEL = "qwen2.5:7b-instruct"

# (opcjonalnie) Model embeddingowy do RAG:
# EMBED_MODEL = "nomic-embed-text"

# (opcjonalnie) Powiadomienia mailowe o nowych pytaniach (Gmail SMTP).
# Wymaga Gmail App Password (2FA wlaczone -> https://myaccount.google.com/apppasswords).
# SMTP_USER = "twoj@gmail.com"
# SMTP_PASS = "xxxx xxxx xxxx xxxx"   # App Password, NIE zwykle haslo
# NOTIFY_TO = "twoj@gmail.com"        # dokad wysylac (domyslnie = SMTP_USER)
# SMTP_HOST = "smtp.gmail.com"        # domyslne
# SMTP_PORT = 465                     # domyslne (SSL)

# (opcjonalnie) Limity antyspamowe - domyslne wartosci ponizej:
# RATE_PER_MIN = 15     # zapytan/min z jednego IP
# RATE_PER_HOUR = 120   # zapytan/godz z jednego IP
# EMAIL_PER_HOUR = 30   # maili/godz globalnie
