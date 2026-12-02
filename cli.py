"""Terminal - pierwsza 'skorupka' nad silnikiem. Twój panel testowy.
To jest cienka warstwa: cała logika jest w engine.py, tu tylko input/print.

Użycie:
    python cli.py            # lokalny Qwen (domyślnie)
    python cli.py --claude   # kalibracja Claude'em
"""

import sys
from engine import answer


def main():
    model = "claude" if "--claude" in sys.argv else "qwen"
    print(f"=== mojeai [model: {model}] ===")
    print("Zadaj pytanie jak odwiedzający stronę. Ctrl+C aby wyjść.\n")
    try:
        while True:
            q = input("Odwiedzający: ").strip()
            if not q:
                continue
            print("mojeai:", answer(q, model=model), "\n")
    except (KeyboardInterrupt, EOFError):
        print("\nPa!")


if __name__ == "__main__":
    main()
