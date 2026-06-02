"""Profanity word matching helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass


DEFAULT_PROFANITY = {
    "ass",
    "asshole",
    "bastard",
    "bitch",
    "bullshit",
    "crap",
    "cunt",
    "damn",
    "dick",
    "fuck",
    "fucker",
    "fucking",
    "motherfucker",
    "piss",
    "prick",
    "shit",
    "slut",
    "twat",
}


@dataclass(frozen=True)
class ProfanityMatcher:
    """Normalizes Whisper words before checking them against a blocklist."""

    blocked_words: frozenset[str]

    @classmethod
    def from_words(cls, words: set[str] | list[str] | tuple[str, ...]) -> "ProfanityMatcher":
        normalized = frozenset(filter(None, (normalize_word(word) for word in words)))
        return cls(blocked_words=normalized)

    def is_profane(self, word: str) -> bool:
        return normalize_word(word) in self.blocked_words


def normalize_word(word: str) -> str:
    """Reduce punctuation and casing differences in transcribed tokens."""

    return re.sub(r"[^a-z0-9']", "", word.lower()).strip("'")


def parse_custom_words(raw_words: str) -> set[str]:
    """Parse comma- or newline-separated words from the Streamlit form."""

    if not raw_words.strip():
        return set()

    parts = re.split(r"[,\n]", raw_words)
    return {normalized for word in parts if (normalized := normalize_word(word.strip()))}
