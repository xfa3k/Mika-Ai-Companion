"""Mika's ears. Runs with micenv (Python 3.11). Hindi or English in, English text out."""
import base64
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np
import onnxruntime
import sounddevice as sd
from faster_whisper import WhisperModel

RATE, BLOCK = 16000, 1600          # 0.1 second blocks
sys.stdout.reconfigure(encoding="utf-8")
model = None if "check" in sys.argv else WhisperModel("small", device="cpu", compute_type="int8")
print("Ears ready.", file=sys.stderr, flush=True)


def loudness(block):
    return float(np.sqrt(np.mean(block ** 2)))


def log(*words):
    print(*words, file=sys.stderr, flush=True)


FOLDER = Path(__file__).resolve().parent
MY_VOICE = FOLDER / "my_voice.json"
MATCH = 0.40      # higher = stricter. Lower it if she often ignores you
CUT_MATCH = 0.30  # used while she is talking, when your voice is harder to check
speaker = onnxruntime.InferenceSession(str(FOLDER / "speaker.onnx"),
                                       providers=["CPUExecutionProvider"])


def mel(f): return 1127.0 * np.log(1.0 + f / 700.0)

def features(sound):
    """The 80-band sound picture the voice model expects."""
    x = sound.astype(np.float64) * 32768
    n = 1 + (len(x) - 400) // 160
    f = np.stack([x[i*160:i*160+400] for i in range(n)])
    f -= f.mean(axis=1, keepdims=True)
    f = np.concatenate([f[:, :1] * 0.03, f[:, 1:] - 0.97 * f[:, :-1]], axis=1)
    power = np.abs(np.fft.rfft(f * np.hamming(400), 512)) ** 2
    edges = np.linspace(mel(20), mel(8000), 82)
    bins = mel(np.arange(257) * 16000 / 512)
    bank = np.stack([np.maximum(0, np.minimum((bins - l) / (c - l), (r - bins) / (r - c)))
                     for l, c, r in zip(edges[:-2], edges[1:-1], edges[2:])])
    out = np.log(np.maximum(power @ bank.T, 1.19e-7))
    return (out - out.mean(axis=0)).astype(np.float32)


def fingerprint(sound):
    v = speaker.run(None, {"feats": features(sound)[None]})[0][0]
    return v / np.linalg.norm(v)


def is_me(sound):
    if not MY_VOICE.exists():
        log("No voice saved yet. Close Mika and run: ears.py enroll")
        return False
    score = float(fingerprint(sound) @ np.array(json.loads(MY_VOICE.read_text())))
    log(f"Voice match {score:.2f} (needs {MATCH})")
    return score >= MATCH


def enroll():
    prints = []
    while len(prints) < 6:
        print(f"\nSentence {len(prints) + 1} of 6: talk for about 4 seconds, then stop.", flush=True)
        sound = record()
        if len(sound) < RATE * 3:
            print("Too short, try again.")
            continue
        prints.append(fingerprint(sound))
    mean = np.mean(prints, axis=0)
    MY_VOICE.write_text(json.dumps((mean / np.linalg.norm(mean)).tolist()))
    print("Your voice is saved.")


def record():
    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK) as mic:
        for _ in range(3):                 # mic is still starting, skip
            mic.read(BLOCK)
        first = [mic.read(BLOCK)[0][:, 0].copy() for _ in range(5)]
        noise = float(np.median([loudness(b) for b in first]))
        limit = min(max(noise * 2.5, 0.0008), 0.008)
        before = collections.deque(first, maxlen=5)
        speech, quiet, top = [], 0, 0.0
        log(f"Listening. room noise {noise:.4f}, needs more than {limit:.4f}")
        peak, count = 0.0, 0
        while True:
            block = mic.read(BLOCK)[0][:, 0].copy()
            level = loudness(block)
            if speech:
                top = max(top, level)
            loud = level > max(limit, top * 0.15)   # quiet compared to your voice = stopped
            peak, count = max(peak, level), count + 1
            if not speech and count % 30 == 0:     # report every 3 seconds
                log(f"  loudest in last 3s: {peak:.4f}")
                peak = 0.0
            if not speech:
                before.append(block)
                if loud:
                    speech = list(before)
                continue
            speech.append(block)
            quiet = 0 if loud else quiet + 1
            if quiet >= 6 or len(speech) >= 250:   # 0.9 s silence, or 25 s
                log(f"Heard you ({len(speech) / 10:.1f}s of sound), working it out...")
                sound = np.concatenate(speech)
                return sound * (0.7 / max(float(np.abs(sound).max()), 0.01))  # boost quiet mics


if "enroll" in sys.argv:
    enroll()
    raise SystemExit

if "check" in sys.argv:            # one line of sound in = is it me?
    saved = np.array(json.loads(MY_VOICE.read_text())) if MY_VOICE.exists() else None
    for line in sys.stdin:
        answer = "NO"
        try:
            sound = np.frombuffer(base64.b64decode(line), dtype=np.float32)
            if saved is not None:
                score = float(fingerprint(sound) @ saved)
                log(f"Cut-in voice match {score:.2f} (needs {CUT_MATCH})")
                if score >= CUT_MATCH:
                    answer = "YES"
        except Exception as error:
            log("Cut-in problem:", error)
        print(answer, flush=True)
    raise SystemExit

for _ in sys.stdin:                # one line in = listen once
    text, kind = "", "TEXT:"
    try:
        while not text:
            sound = record()
            start = time.time()
            mine = is_me(sound)
            log(f"TIME voice check: {time.time() - start:.1f}s")
            start = time.time()
            kind = "TEXT:" if mine else "GUEST:"
            parts, _info = model.transcribe(sound, task="translate", vad_filter=True, beam_size=1,
                                            condition_on_previous_text=False)
            if not mine:          # be careful: room noise can look like words
                parts = [p for p in parts if p.no_speech_prob < 0.5]
            text = " ".join(p.text.strip() for p in parts).strip()
            if not mine and text.lower().strip(" .!?") in ("", "you", "thank you", "thanks for watching"):
                text = ""
            log(f"TIME speech to text: {time.time() - start:.1f}s")
            log("Got:", repr(text))
    except Exception as error:
        print("Mic problem:", error, file=sys.stderr, flush=True)
    print(kind + text, flush=True)
