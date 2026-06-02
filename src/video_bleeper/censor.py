"""Video profanity censoring pipeline."""

from __future__ import annotations

import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

try:  # MoviePy 2.x
    from moviepy import VideoFileClip
except ImportError:  # MoviePy 1.x fallback
    from moviepy.editor import VideoFileClip

from moviepy.audio.AudioClip import AudioArrayClip

from video_bleeper.profanity import DEFAULT_PROFANITY, ProfanityMatcher
from video_bleeper.transcriber import TranscribedWord, transcribe_words


@dataclass(frozen=True)
class CensoredWord:
    text: str
    start: float
    end: float


@dataclass(frozen=True)
class CensoringResult:
    output_path: Path
    detected_words: list[CensoredWord]
    transcript_words: list[TranscribedWord]

    @property
    def censored_count(self) -> int:
        return len(self.detected_words)


def censor_video(
    input_path: Path,
    output_dir: Path,
    *,
    blocked_words: set[str] | None = None,
    model_name: str = "base",
    padding_seconds: float = 0.06,
    sample_rate: int = 44_100,
    tone_hz: float = 1_000.0,
    beep_volume: float = 0.8,
) -> CensoringResult:
    """Censor profane words from a video and write a new MP4.

    This first-pass implementation loads the video's audio into memory, which
    keeps the pipeline simple for short uploads while the app is being built.
    """

    input_path = Path(input_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    matcher = ProfanityMatcher.from_words(DEFAULT_PROFANITY if blocked_words is None else blocked_words)
    transcript_words = transcribe_words(input_path, model_name=model_name)
    detected_words = [
        CensoredWord(text=word.text, start=word.start, end=word.end)
        for word in transcript_words
        if matcher.is_profane(word.text)
    ]

    output_path = output_dir / f"{input_path.stem}_bleeped.mp4"
    if not detected_words:
        shutil.copy2(input_path, output_path)
        return CensoringResult(
            output_path=output_path,
            detected_words=[],
            transcript_words=transcript_words,
        )

    intervals = _merge_intervals(
        ((word.start, word.end) for word in detected_words),
        padding_seconds=padding_seconds,
    )
    _write_censored_video(
        input_path=input_path,
        output_path=output_path,
        intervals=intervals,
        sample_rate=sample_rate,
        tone_hz=tone_hz,
        beep_volume=beep_volume,
    )

    return CensoringResult(
        output_path=output_path,
        detected_words=detected_words,
        transcript_words=transcript_words,
    )


def _merge_intervals(
    intervals: Iterable[tuple[float, float]],
    *,
    padding_seconds: float,
) -> list[tuple[float, float]]:
    padded = sorted(
        (
            max(0.0, min(start, end) - padding_seconds),
            max(start, end) + padding_seconds,
        )
        for start, end in intervals
    )
    if not padded:
        return []

    merged = [padded[0]]
    for start, end in padded[1:]:
        previous_start, previous_end = merged[-1]
        if start <= previous_end:
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))
    return merged


def _write_censored_video(
    *,
    input_path: Path,
    output_path: Path,
    intervals: list[tuple[float, float]],
    sample_rate: int,
    tone_hz: float,
    beep_volume: float,
) -> None:
    video_clip = VideoFileClip(str(input_path))
    audio_clip = None
    output_clip = None

    try:
        if video_clip.audio is None:
            raise ValueError("Uploaded video does not contain an audio track.")

        audio = video_clip.audio.to_soundarray(fps=sample_rate)
        if audio.ndim == 1:
            audio = audio[:, np.newaxis]

        censored_audio = audio.copy()
        for start, end in intervals:
            start_sample = max(0, int(start * sample_rate))
            end_sample = min(censored_audio.shape[0], int(end * sample_rate))
            if end_sample <= start_sample:
                continue

            censored_audio[start_sample:end_sample] = _make_beep(
                sample_count=end_sample - start_sample,
                channels=censored_audio.shape[1],
                sample_rate=sample_rate,
                tone_hz=tone_hz,
                volume=beep_volume,
            )

        audio_clip = AudioArrayClip(censored_audio, fps=sample_rate)
        output_clip = _replace_audio(video_clip, audio_clip)
        output_clip.write_videofile(
            str(output_path),
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
    finally:
        for clip in (output_clip, audio_clip, video_clip):
            if clip is not None:
                clip.close()


def _make_beep(
    *,
    sample_count: int,
    channels: int,
    sample_rate: int,
    tone_hz: float,
    volume: float,
) -> np.ndarray:
    timestamps = np.arange(sample_count) / sample_rate
    wave = volume * np.sin(2 * np.pi * tone_hz * timestamps)
    return np.repeat(wave[:, np.newaxis], channels, axis=1)


def _replace_audio(video_clip, audio_clip):
    if hasattr(video_clip, "with_audio"):
        return video_clip.with_audio(audio_clip)
    return video_clip.set_audio(audio_clip)
