"""Whisper transcription wrapper."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import whisper


@dataclass(frozen=True)
class TranscribedWord:
    text: str
    start: float
    end: float


def transcribe_words(video_path: Path, model_name: str = "base") -> list[TranscribedWord]:
    """Transcribe a video and return word-level timestamps.

    Whisper shells out to ffmpeg under the hood, so the install script checks
    that ffmpeg is available before launching Streamlit.
    """

    model = _load_model(model_name)
    result: dict[str, Any] = model.transcribe(
        str(video_path),
        fp16=False,
        word_timestamps=True,
        verbose=False,
    )

    words: list[TranscribedWord] = []
    for segment in result.get("segments", []):
        for word in segment.get("words", []):
            text = str(word.get("word", "")).strip()
            start = float(word.get("start", segment.get("start", 0.0)))
            end = float(word.get("end", segment.get("end", start)))
            if text and end > start:
                words.append(TranscribedWord(text=text, start=start, end=end))

    return words


@lru_cache(maxsize=3)
def _load_model(model_name: str):
    return whisper.load_model(model_name)
