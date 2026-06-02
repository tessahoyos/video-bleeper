from __future__ import annotations

import sys
import uuid
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from video_bleeper import censor_video
from video_bleeper.profanity import DEFAULT_PROFANITY, parse_custom_words

UPLOAD_DIR = PROJECT_ROOT / "uploads"
OUTPUT_DIR = PROJECT_ROOT / "outputs"
SUPPORTED_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


st.set_page_config(page_title="Video Bleeper", page_icon=":movie_camera:", layout="centered")
st.title("Video Bleeper")
st.write(
    "Upload a video, transcribe it with OpenAI Whisper, and replace detected "
    "profanity with a beep tone. This scaffold is intended for short clips while "
    "the processing pipeline is being refined."
)

with st.sidebar:
    st.header("Censoring options")
    model_name = st.selectbox(
        "Whisper model",
        options=["tiny", "base", "small", "medium"],
        index=1,
        help="Larger models are more accurate but slower and require more memory.",
    )
    include_defaults = st.checkbox("Use default profanity list", value=True)
    custom_words = st.text_area(
        "Additional words to bleep",
        placeholder="comma, newline, or both separated",
    )
    padding_seconds = st.slider(
        "Padding around detected words (seconds)",
        min_value=0.0,
        max_value=0.30,
        value=0.06,
        step=0.01,
    )
    tone_hz = st.slider("Beep tone frequency (Hz)", 400, 1800, 1000, 50)
    beep_volume = st.slider("Beep volume", 0.1, 1.0, 0.8, 0.05)

uploaded_file = st.file_uploader(
    "Choose a video file",
    type=[extension.lstrip(".") for extension in sorted(SUPPORTED_EXTENSIONS)],
)

if uploaded_file is not None:
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        st.error(f"Unsupported video type: {suffix or 'unknown'}")
        st.stop()

    st.video(uploaded_file)

    if st.button("Bleep profanity", type="primary"):
        UPLOAD_DIR.mkdir(exist_ok=True)
        OUTPUT_DIR.mkdir(exist_ok=True)

        input_path = UPLOAD_DIR / f"{uuid.uuid4().hex}{suffix}"
        input_path.write_bytes(uploaded_file.getbuffer())

        blocked_words = set(DEFAULT_PROFANITY) if include_defaults else set()
        blocked_words.update(parse_custom_words(custom_words))

        if not blocked_words:
            st.warning("Add at least one word to bleep.")
            st.stop()

        with st.spinner("Transcribing and censoring video..."):
            result = censor_video(
                input_path,
                OUTPUT_DIR,
                blocked_words=blocked_words,
                model_name=model_name,
                padding_seconds=padding_seconds,
                tone_hz=float(tone_hz),
                beep_volume=float(beep_volume),
            )

        st.success(f"Finished. Bleeped {result.censored_count} word(s).")
        if result.detected_words:
            st.subheader("Detected profanity")
            st.dataframe(
                [
                    {"word": word.text, "start": round(word.start, 2), "end": round(word.end, 2)}
                    for word in result.detected_words
                ],
                hide_index=True,
                use_container_width=True,
            )
        else:
            st.info("No blocked words were detected in the transcript.")

        st.subheader("Censored video")
        st.video(str(result.output_path))
        st.download_button(
            "Download censored video",
            data=result.output_path.read_bytes(),
            file_name=result.output_path.name,
            mime="video/mp4",
        )
