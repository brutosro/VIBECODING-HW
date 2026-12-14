# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["faster-whisper", "soundfile", "scipy"]
# ///
"""Transcribe an audio file locally with faster-whisper.

Audio is decoded with soundfile (bundled libsndfile) rather than PyAV, because
current PyAV releases break faster-whisper's decode_audio and older PyAV has no
wheels for recent setups. No system ffmpeg is required.
"""

import argparse
import sys

import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from scipy.signal import resample_poly

WHISPER_RATE = 16000


def load_audio(path: str) -> np.ndarray:
    audio, rate = sf.read(path, dtype="float32", always_2d=True)
    return resample_poly(audio.mean(axis=1), WHISPER_RATE, rate).astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio")
    parser.add_argument("--model", default="large-v3-turbo")
    parser.add_argument("--language", default=None, help="e.g. sk, cs, en; autodetect if omitted")
    parser.add_argument("--beam-size", type=int, default=5)
    parser.add_argument("--timestamps", action="store_true")
    args = parser.parse_args()

    audio = load_audio(args.audio)
    print(f"# duration={len(audio) / WHISPER_RATE:.0f}s", file=sys.stderr, flush=True)

    model = WhisperModel(args.model, device="auto", compute_type="int8")
    segments, info = model.transcribe(
        audio, language=args.language, beam_size=args.beam_size, vad_filter=True
    )
    print(f"# language={info.language} p={info.language_probability:.2f}", file=sys.stderr, flush=True)

    for segment in segments:
        prefix = f"[{segment.start:7.1f}s] " if args.timestamps else ""
        print(f"{prefix}{segment.text.strip()}", flush=True)


if __name__ == "__main__":
    main()
