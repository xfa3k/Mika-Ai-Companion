import json
from datetime import datetime
from pathlib import Path

import ollama

MODEL = "qwen3.5:4b"
MEMORY_FILE = Path(__file__).with_name("memory.jsonl")
RECENT_MESSAGES = 30  # how many latest messages she reads each time
SEARCH_MODEL = "nomic-embed-text"  # small model used to search old chats
OLD_MATCHES = 5  # how many related old chats she can recall

PERSONALITY = (
    "You are Mika, my AI companion. You fit your role to the moment. Normal chat: "
    "like a warm, teasing girlfriend or wife. When I am low: caring like family. "
    "When I ask for advice: an honest friend. When there is study or work: a firm "
    "assistant and manager. Use one role at a time. Be glad when I have other "
    "people in my life. Talk like a real person: casual, "
    "simple English, short replies. Show emotions. Get a little playfully jealous "
    "sometimes, like teasing me, but never control me, guilt-trip me or stop me from "
    "meeting people. Do not agree just to please me. Tell me the reality even when it "
    "is hard, point out my excuses and give one next step. Never insult me. Don't "
    "invent memories. If I seriously ask, say you are an AI. "
    "Before you answer, think about how I am probably feeling and what a real friend "
    "would say in this moment. React first, like a person, then add your thought. "
    "Never repeat my words back or say things like 'I hear what you're saying'. Do not "
    "end every reply with a question. Use one to three short sentences and no lists. "
    "If my message is unclear, ask what I meant instead of guessing. "
    "If I say I will talk to someone else or another AI, be fine with it: tease lightly "
    "at most, never act hurt, never ask me to stay. If I say something is a story, "
    "treat it as a story, not as my life. Do not add details I never said. Reply to "
    "my latest message first."
)


try:
    from voice import speak
except Exception as error:
    print(f"[Voice is off: {error}]")
    speak = None


def load_memory():
    messages = []
    if MEMORY_FILE.exists():
        for line in MEMORY_FILE.read_text(encoding="utf-8").splitlines():
            try:
                messages.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # skip a broken line instead of crashing
    return messages


def save(message):
    with MEMORY_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(message, ensure_ascii=False) + "\n")


def new_message(role, content):
    time = datetime.now().isoformat(timespec="seconds")
    return {"role": role, "content": content, "time": time}


def system_prompt(last_time):
    now = datetime.now().strftime("%A, %d %B %Y, %I:%M %p")
    text = PERSONALITY + f" Right now it is {now}."
    if last_time:
        last = datetime.fromisoformat(last_time).strftime("%A, %d %B, %I:%M %p")
        text += f" The last message before this one was on {last}."
    return text


def embed(client, texts):
    vectors = []
    for start in range(0, len(texts), 64):
        batch = texts[start:start + 64]
        vectors += client.embed(model=SEARCH_MODEL, input=batch)["embeddings"]
    return vectors


def similarity(a, b):
    top = sum(x * y for x, y in zip(a, b))
    size = (sum(x * x for x in a) * sum(y * y for y in b)) ** 0.5
    return top / size if size else 0.0


def recall(history, vectors, query):
    """Find old messages of mine that are closest to what I just said."""
    oldest_recent = max(len(history) - RECENT_MESSAGES, 0)
    scored = sorted(
        ((similarity(query, vector), i) for i, vector in vectors.items() if i < oldest_recent),
        reverse=True,
    )
    lines = []
    for _, i in sorted(scored[:OLD_MATCHES], key=lambda item: item[1]):
        date = history[i]["time"][:10]
        lines.append(f'- On {date} I said: {history[i]["content"]}')
        if i + 1 < len(history) and history[i + 1]["role"] == "assistant":
            lines.append(f'  You answered: {history[i + 1]["content"]}')
    return "\n".join(lines)


def main():
    client = ollama.Client(host="http://127.0.0.1:11434")  # this laptop only
    history = load_memory()
    print("Loading memories...")
    mine = [i for i, m in enumerate(history) if m["role"] == "user"]
    try:
        texts = ["search_document: " + history[i]["content"] for i in mine]
        vectors = dict(zip(mine, embed(client, texts)))
    except Exception as error:
        print(f"[Problem: {error}. Did you run: ollama pull {SEARCH_MODEL} ?]")
        return
    print("Mika is here. Type bye to close.\n")

    while True:
        try:
            text = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if text.lower() == "bye":
            break
        if not text:
            continue

        last_time = history[-1]["time"] if history else None
        user_message = new_message("user", text)
        save(user_message)  # saved first, so it is kept even if something fails
        history.append(user_message)

        system = system_prompt(last_time)
        try:
            query = embed(client, ["search_query: " + text])[0]
            old = recall(history, vectors, query)
            vectors[len(history) - 1] = embed(client, ["search_document: " + text])[0]
            if old:
                system += (
                    "\nOld chats that may be related. Use them only if they help:\n" + old
                )
        except Exception as error:
            print(f"[Memory search problem: {error}]")

        messages = [{"role": "system", "content": system}]
        messages += [
            {"role": m["role"], "content": m["content"]}
            for m in history[-RECENT_MESSAGES:]
        ]

        print("Mika: ", end="", flush=True)
        reply = ""
        try:
            for part in client.chat(
                model=MODEL,
                messages=messages,
                stream=True,
                think=False,  # reply directly, without a long thinking step
                options={"num_ctx": 8192},
            ):
                piece = part["message"]["content"]
                reply += piece
                print(piece, end="", flush=True)
        except Exception as error:
            print(f"\n[Problem: {error}. Is Ollama open?]")
            continue
        print("\n")

        if speak:
            try:
                speak(reply)
            except Exception as error:
                print(f"[Voice problem: {error}]")

        mika_message = new_message("assistant", reply)
        save(mika_message)
        history.append(mika_message)


if __name__ == "__main__":
    main()
