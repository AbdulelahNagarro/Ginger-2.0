"""Interactive CLI chat for the Ginger Smart Chat Assistant."""

import sys

from ginger_assistant.agent import GingerAgent
from ginger_assistant.config import NEBIUS_API_KEY, NEBIUS_MODEL


def main() -> int:
    if not NEBIUS_API_KEY:
        print("ERROR: NEBIUS_API_KEY is not set. Copy .env.example to .env and fill it in.")
        return 1

    print(f"Ginger Smart Chat Assistant — model: {NEBIUS_MODEL}")
    print("Type your message in English or Arabic. Ctrl+C or 'exit' to quit.\n")

    agent = GingerAgent()
    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", ":q"}:
            return 0

        try:
            reply = agent.chat(user_input)
        except Exception as e:
            print(f"[error] {e}")
            continue

        print(f"bot> {reply}\n")


if __name__ == "__main__":
    sys.exit(main())
