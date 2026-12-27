"""Verify the active V5 environment without loading user data or devices."""
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def check():
    if sys.prefix == sys.base_prefix:
        raise SystemExit("Use a separate V5 virtual environment.")
    legacy = [name for name in ("PIL", "mediapipe", "cv2", "matplotlib", "pyaudio",
                                "speech_recognition") if find_spec(name) is not None]
    if legacy:
        raise SystemExit("Unexpected legacy modules in V5: " + ", ".join(legacy))

    def run(*args):
        subprocess.run(args, cwd=ROOT, check=True)

    run(sys.executable, "-m", "pip", "check")
    run(sys.executable, "-c", "from faster_whisper import WhisperModel; import local_speech")
    run(sys.executable, "-m", "unittest", "test_local_speech", "test_speech_metrics",
        "test_speech_benchmark", "test_sign")
    for test in ("quality", "sample", "sign", "sign_ui"):
        run("node", f"tests/{test}.mjs")


if __name__ == "__main__":
    check()
