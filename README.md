# video-bleeper

A Streamlit app scaffold for automatically bleeping profanity from uploaded videos. It uses OpenAI Whisper for word-level transcription and MoviePy to replace profane audio spans with a generated beep tone.

## Features

- Upload common video formats through a Streamlit UI.
- Choose a Whisper model size for transcription.
- Use a default profanity list and add custom words.
- Replace detected word intervals with a configurable beep tone.
- Download the generated censored MP4.

## Project structure

```text
.
├── app.py                         # Streamlit web UI
├── install.sh                     # Local setup helper
├── requirements.txt               # Runtime dependencies
├── pyproject.toml                 # Editable package metadata
├── src/video_bleeper/
│   ├── censor.py                  # MoviePy censoring pipeline
│   ├── profanity.py               # Profanity normalization/blocklist helpers
│   └── transcriber.py             # Whisper transcription wrapper
├── uploads/                       # Runtime upload directory (gitignored)
└── outputs/                       # Runtime output directory (gitignored)
```

## Prerequisites

- Python 3.10+
- `ffmpeg` available on `PATH`

On Debian/Ubuntu, install ffmpeg with:

```bash
sudo apt-get update && sudo apt-get install -y ffmpeg
```

## Install and run

```bash
./install.sh
source .venv/bin/activate
streamlit run app.py
```

The first run downloads the selected Whisper model. Larger models can be slow and memory-intensive, so start with `tiny` or `base` while testing.

## Notes

This scaffold loads each video's audio track into memory before writing the censored output, which is simplest for short uploads. For long videos, replace the in-memory audio-array step with a streaming ffmpeg/MoviePy workflow.
