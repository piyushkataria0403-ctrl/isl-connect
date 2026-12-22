"""Compare local multilingual Faster-Whisper models on short, paired clips."""
import argparse
import io
import json
import os
import sys
import wave
from pathlib import Path
from time import perf_counter

import numpy as np

from speech_metrics import MAX_CHARACTERS, score, tokens

RATE = 16000
MAX_FRAMES = 30 * RATE
MAX_CLIPS = 100


def load_model(folder):
    # Missing tokenizer files can trigger a remote fallback in some versions.
    for name in ("config.json", "model.bin", "tokenizer.json"):
        if not (folder / name).is_file():
            raise ValueError("Incomplete local model")
    if not any((folder / name).is_file() for name in ("vocabulary.txt", "vocabulary.json")):
        raise ValueError("Missing local vocabulary")
    os.environ["HF_HUB_OFFLINE"] = "1"
    from faster_whisper import WhisperModel

    return WhisperModel(model_size_or_path=str(folder.resolve()), device="cpu",
                        compute_type="int8", cpu_threads=4, local_files_only=True)


def read_bytes(path, limit):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file")
    with path.open("rb") as handle:
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ValueError("File too large")
    return data


def read_pair(path):
    reference = read_bytes(path.with_suffix(".txt"), 4 * MAX_CHARACTERS).decode("utf-8-sig")
    if not tokens(reference):
        raise ValueError("Empty reference")
    # Bound the entire container before parsing any WAV header or chunk.
    data = read_bytes(path, MAX_FRAMES * 2 + 65536)
    with wave.open(io.BytesIO(data)) as audio:
        frames = audio.getnframes()
        if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate()) != (1, 2, RATE):
            raise ValueError("Expected mono 16-bit PCM at 16 kHz")
        if not 0 < frames <= MAX_FRAMES:
            raise ValueError("Invalid duration")
        raw = audio.readframes(frames)
        if len(raw) != frames * 2:
            raise ValueError("Incomplete audio")
    return reference, np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def evaluate(model, folder, language):
    clips = []
    for path in folder.iterdir():
        if path.suffix.lower() == ".wav":
            clips.append(path)
            if len(clips) > MAX_CLIPS:
                raise ValueError("Too many clips")
    if not clips:
        raise ValueError("No WAV files")

    errors = words = scored = 0
    seconds = elapsed = 0.0
    for path in sorted(clips):
        try:
            reference, samples = read_pair(path)
        except (ValueError, OSError, EOFError, wave.Error):
            continue
        start = perf_counter()
        segments, _ = model.transcribe(
            samples, language=None if language == "auto" else language,
            beam_size=1, vad_filter=False,
        )
        # Inference is lazy. Include consumption of the iterator in the timer.
        hypothesis = "".join(segment.text for segment in segments)
        elapsed += perf_counter() - start
        seconds += len(samples) / RATE
        try:
            result = score(reference, hypothesis)
        except ValueError:
            continue
        errors += result["errors"]
        words += result["reference_words"]
        scored += 1

    return dict(scored=scored, rejected=len(clips) - scored, errors=errors,
                reference_words=words, wer=errors / words if words else None,
                audio_seconds=seconds, inference_seconds=elapsed,
                real_time_factor=elapsed / seconds if seconds else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("clips", type=Path)
    parser.add_argument("--language", choices=("en", "hi", "auto"), default="auto")
    args = parser.parse_args()
    try:
        model = load_model(args.model)
        report = evaluate(model, args.clips, args.language)
    except ImportError:
        sys.exit("Local Faster-Whisper runtime unavailable.")
    except (OSError, ValueError, RuntimeError):
        sys.exit("Check local model, clip folder and CPU compatibility.")
    print(json.dumps(report))
    return 1 if report["rejected"] else 0


if __name__ == "__main__":
    sys.exit(main())
