"""First start: asks your name and how to lock Mika. Exit code 10 = password was right."""
import getpass
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
OWNER = FOLDER / "owner.json"          # private: never upload this
VOICE = FOLDER / "my_voice.json"       # private: never upload this
UNLOCKED = 10


def scramble(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000).hex()


def new_password():
    while True:
        print("Type a password. Nothing shows while you type.")
        first = getpass.getpass("Password: ")
        if len(first) < 6:
            print("Use at least 6 characters.")
        elif first != getpass.getpass("Type it again: "):
            print("They do not match. Try again.")
        else:
            salt = os.urandom(16)
            return {"salt": salt.hex(), "hash": scramble(first, salt)}


def record_voice():
    python = FOLDER / "micenv" / "Scripts" / "python.exe"
    if not python.exists():
        print("micenv is missing. Do the Setup steps in README.md first.")
        return False
    subprocess.run([str(python), str(FOLDER / "ears.py"), "enroll"])
    return VOICE.exists()


def setup():
    print("\nMika: Hi! I don't know you yet.")
    name = ""
    while not name:
        name = input("Mika: What's your name? ").strip()[:30]
    print(f"\nMika: Nice to meet you, {name}. How should I know it's you?")
    print("  1 = my voice\n  2 = a password\n  3 = both")
    choice = ""
    while choice not in ("1", "2", "3"):
        choice = input("Type 1, 2 or 3: ").strip()
    owner = {"name": name}
    if choice in ("2", "3"):
        owner.update(new_password())
    if choice in ("1", "3"):
        if VOICE.exists():
            print("Your voice is already saved.")
        elif not record_voice():
            print("Voice was not saved. Open Mika again to retry.")
            return 1
    OWNER.write_text(json.dumps(owner), encoding="utf-8")
    print(f"\nMika: All set, {name}!")
    return UNLOCKED if "hash" in owner else 0


def unlock(owner):
    for _ in range(3):
        password = getpass.getpass(f"Password for {owner['name']} (Enter to skip): ")
        if not password:
            break
        if scramble(password, bytes.fromhex(owner["salt"])) == owner["hash"]:
            return UNLOCKED
        print("Wrong password.")
    return 0


def main():
    if not OWNER.exists():
        return setup()
    try:
        owner = json.loads(OWNER.read_text(encoding="utf-8"))
        return unlock(owner) if "hash" in owner else 0
    except (OSError, ValueError, KeyError):
        print("owner.json is damaged. Delete it and open Mika again.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
