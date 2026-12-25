"""Mika's Japanese voice, using VOICEVOX running on this laptop."""
import atexit
import json
import subprocess
import sys
import urllib.parse
import urllib.request
import winsound
from pathlib import Path

import ollama

ENGINE = "http://127.0.0.1:50021"  # VOICEVOX, this laptop only
VOICE_NAME = "中国うさぎ"  # any name from the VOICEVOX app
STYLE = "ノーマル"  # mood of that voice
SPEED = 0.95
TRANSLATOR = "qwen3.5:4b"

client = ollama.Client(host="http://127.0.0.1:11434")


FOLDER = Path(__file__).parent
TALKING = FOLDER / "talking.flag"
TALKING.unlink(missing_ok=True)

# open her window, and close it when Mika closes
if (FOLDER / "face.py").exists():
    face = subprocess.Popen([sys.executable, str(FOLDER / "face.py")])
    atexit.register(face.terminate)


def to_japanese(text):
    answer = client.chat(
        model=TRANSLATOR,
        think=False,
        options={"num_ctx": 8192},
        messages=[
            {
                "role": "system",
                "content": "Translate into natural spoken Japanese, as a shy, calm young "
                "woman talking to someone close. Output only the Japanese. No emojis.",
            },
            {"role": "user", "content": text},
        ],
    )
    return answer["message"]["content"].strip()


def post(path, params, body=None):
    url = f"{ENGINE}{path}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url, data=body or b"", headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def find_speaker():
    with urllib.request.urlopen(f"{ENGINE}/speakers", timeout=30) as response:
        for person in json.loads(response.read()):
            if person["name"] == VOICE_NAME:
                for style in person["styles"]:
                    if style["name"] == STYLE:
                        return style["id"]
    raise ValueError(f"VOICEVOX has no voice called {VOICE_NAME} ({STYLE})")


def speak(text):
    SPEAKER = find_speaker()
    japanese = to_japanese(text)
    query = json.loads(post("/audio_query", {"text": japanese, "speaker": SPEAKER}))
    query["speedScale"] = SPEED
    audio = post("/synthesis", {"speaker": SPEAKER}, json.dumps(query).encode())
    wav = Path(__file__).with_name("last_reply.wav")
    wav.write_bytes(audio)
    TALKING.touch()  # her mouth starts moving
    try:
        winsound.PlaySound(str(wav), winsound.SND_FILENAME)
    finally:
        TALKING.unlink(missing_ok=True)
    wav.unlink()
