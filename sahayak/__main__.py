import argparse
import os
import re
from getpass import getpass
from pathlib import Path

from .rides import WELCOME, reply
from .telegram import run


def load_env(path):
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, sep, value = line.partition("=")
        name = name.strip()
        if sep and name in {"TELEGRAM_BOT_TOKEN", "GROQ_API_KEY", "UBER_SERVER_TOKEN"}:
            os.environ.setdefault(name, value.strip().strip("\"'"))


def main():
    parser = argparse.ArgumentParser(description="Sahayak ride demo")
    parser.add_argument("--demo", action="store_true", help="Chat offline in the terminal")
    if parser.parse_args().demo:
        sessions = {}
        print(WELCOME)
        while True:
            print(reply(sessions, 1, input("> ")))
    load_env(Path(__file__).resolve().parents[1] / ".env")
    token = os.getenv("TELEGRAM_BOT_TOKEN") or getpass("Telegram bot token: ")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        raise SystemExit("Invalid token format. Check your BotFather token.")
    key = os.getenv("GROQ_API_KEY") or getpass("Groq API key (Enter for text only): ")
    run(token, key.strip())


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("Stopped.")
