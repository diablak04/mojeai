# SZABLON. Skopiuj do local_settings.py i wpisz swoje wartosci:
#     cp local_settings.example.py local_settings.py
# local_settings.py jest w .gitignore - nie trafia do repo (trzyma IP serwera itp.).

# Adres maszyny z Ollama (endpoint /api/generate):
OLLAMA_URL = "http://localhost:11434/api/generate"

# Nazwa modelu w Ollamie (sprawdz: `ollama list`):
QWEN_MODEL = "qwen2.5:7b-instruct"
