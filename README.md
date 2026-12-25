# Mika

A private AI companion that runs on your own Windows laptop.

> Version 1 is an early version. Some features are still being tested.

## Features

- 3D character you can talk to by voice
- Understands Hindi and other languages, replies in English
- Voice lock for the owner
- Study mode, important dates and repeating reminders
- 2D chess with a clock, comments and a win/loss record
- Safe clicking: she asks before she clicks
- Morning exercise and night "go to sleep"
- "Stay quiet" command

## What you need

- Windows laptop (built and used with an RTX 4050)
- Python 3.15 and Python 3.11
- [Ollama](https://ollama.com)
- [VOICEVOX](https://voicevox.hiroshiba.jp)
- Microsoft Edge (Brave is optional)
- The `mika_3d_files` folder, a `mika.vrm` model and `speaker.onnx` (download it from https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/wespeaker_en_voxceleb_resnet34.onnx, rename it to speaker.onnx and put it next to mika3d.py. The model is by WeSpeaker)

## Setup

Open PowerShell in the Mika folder and run these one at a time.

```
ollama pull qwen3.5:4b
ollama pull nomic-embed-text
py -3.15 -m pip install ollama ddgs uiautomation
py -3.11 -m venv micenv
.\micenv\Scripts\python -m pip install numpy onnxruntime sounddevice faster-whisper
```

## Make yourself the owner

Double-click Mika.bat. She asks your name, then voice, password or both.
To start over, delete owner.json and my_voice.json.

The first run downloads the speech-to-text model, so it needs the internet.

## Copyright

© 2026 xfa3k. The Mika avatar (mika.vrm) and character art are mine.
Please ask me before using, copying or sharing them.
To ask, open an Issue on this repository.

The MIT licence covers the code only, not the avatar or character art.

The files in mika_3d_files/web/lib belong to their authors and keep their own licences.

## Start

Double-click `Mika.bat`.

## Privacy

Your memory, voice record, dates and reports are kept in local files. Do not upload them.
Web search and websites you ask Mika to open use the internet.

## Credits

Voice: VOICEVOX:中国うさぎ
