---
name: audio-transcript
description: Transcribe voice/audio files (.ogg, .opus, .wav, .mp3, .flac, .m4a voice messages) to text locally with faster-whisper via uv, no cloud upload. Use when the user drops an audio file and wants a transcript, or wants a voice message "run as a prompt".
---

# Audio transcript (local Whisper)

Runs offline on this machine (Ubuntu, 4 CPU cores, no GPU, ~11 GB RAM). Audio never leaves the machine.

## Steps

1. **Ensure uv exists** (`~/.local/bin/uv`). If missing, install it: `curl -LsSf https://astral.sh/uv/install.sh | sh`. Never use pip.
2. **Run the bundled script** in the background (`run_in_background: true`). CPU inference is slow and a foreground call times out after 10 min:
   ```bash
   ~/.local/bin/uv run --python 3.12 ~/.claude/skills/audio-transcript/transcribe.py <audio> [--language sk] [--model large-v3-turbo] [--timestamps] > <scratchpad>/transcript.txt 2> <scratchpad>/transcript.log
   ```
   - The script uses PEP 723 inline deps, so uv sets up the environment itself.
   - Segments are printed and flushed as they finish, so you can Read `transcript.txt` to see partial progress.
   - stderr shows `# duration=` first, so you can estimate how long the run will take.
3. **Read the transcript**, show it to the user, and fix obvious mishearings using the project context.
4. If the user asked to "run it as a prompt", treat the transcript as their request. Apply normal judgment: confirm anything destructive or ambiguous before acting.

## Choosing a model

| Model | Speed on this CPU | Use when |
|---|---|---|
| `large-v3-turbo` (default) | roughly 1–2× real time | best quality; Slovak/Czech |
| `medium` | faster | long recordings where quality still matters |
| `small` | ~5× faster | quick drafts, English |

Pass `--language sk` (or `cs`/`en`) when you know the language. It skips autodetection and avoids picking the wrong language on short clips. Use `--beam-size 1` for roughly 2× speed at a small cost in accuracy.

## Known pitfalls (already handled in the script)

- **The current PyAV breaks faster-whisper** (`open() got an unexpected keyword argument 'metadata_errors'`). Pinning older `av` fails because it builds from source and needs pkg-config/ffmpeg dev libraries. The script avoids PyAV entirely by decoding with `soundfile` and resampling to 16 kHz with scipy.
- **System Python is 3.14**, and ctranslate2 wheels may lag behind it, so always pass `--python 3.12`.
- The first run downloads the model (~1.6 GB for turbo) to `~/.cache/huggingface`. Later runs reuse it.
- `.m4a`/`.aac` are not supported by libsndfile. If you need one, convert it first (ffmpeg is not installed, so ask the user, or use `uv run --with av` with PyAV ≥14 `av.open()` without the faster-whisper decode path).
