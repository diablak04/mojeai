"""Terminal - pierwsza 'skorupka' nad silnikiem. Twój panel testowy.
To jest cienka warstwa: cała logika jest w engine.py, tu tylko input/print.

Trzyma historię rozmowy, więc działają pytania w kontekście
("opowiedz o SmartGuard" -> "a ile to zajęło?").

Użycie:
    python cli.py            # lokalny Qwen (domyślnie)
    python cli.py --claude   # kalibracja Claude'em
"""

import sys
from engine import answer


def main():
    model = "claude" if "--claude" in sys.argv else "qwen"
    print(f"=== mojeai [model: {model}] ===")
    print("Rozmawiaj jak odwiedzający stronę. Ctrl+C aby wyjść.\n")
    history = []
    try:
        while True:
            q = input("Odwiedzający: ").strip()
            if not q:
                continue
            history.append({"role": "user", "content": q})
            reply = answer(history, model=model)
            print("mojeai:", reply, "\n")
            history.append({"role": "assistant", "content": reply})
    except (KeyboardInterrupt, EOFError):
        print("\nPa!")


if __name__ == "__main__":
    main()
