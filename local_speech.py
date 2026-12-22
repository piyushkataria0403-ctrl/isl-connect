"""Single-user loopback speech service. No history or automatic confirmation."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import sys
import unicodedata

import numpy as np

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from speech_benchmark import MAX_FRAMES, RATE, load_model
from speech_metrics import tokens

MAX_TEXT = 4000
LANGUAGES = {"auto": None, "hi": "hi", "en": "en", "hinglish": None}


def inspect_text(text):
    if len(text) > MAX_TEXT:
        raise ValueError("Draft too long")
    text = text.strip()
    if not any(c.isalnum() for c in text):
        return {"draft": "", "warnings": ["no_speech"]}
    warnings = []
    try:
        words = tokens(text)
    except ValueError:
        warnings.append("check_script")
        words = text.casefold().split()
    # Flag four consecutive copies of a short phrase or six repeated subword units.
    repeated = any(words[i:i+4*n] == words[i:i+n]*4
                   for n in range(1, 6) for i in range(len(words)-4*n+1))
    if repeated or re.search(r"(\S{1,8})\1{5}", unicodedata.normalize("NFC", text)):
        warnings.append("repetition")
    return {"draft": text, "warnings": warnings}


class Backend:
    def __init__(self, folders, loader=load_model):
        self.folders = folders
        self.loader = loader
        self.models = {}

    def transcribe(self, key, samples, language):
        if key not in self.models:
            self.models[key] = self.loader(self.folders[key])
        return self.models[key].transcribe(
            samples, language=language, task="transcribe", beam_size=1,
            temperature=0, vad_filter=True, condition_on_previous_text=False,
        )

    def recognize(self, mode, samples):
        if (mode not in LANGUAGES or not isinstance(samples, np.ndarray)
                or samples.ndim != 1 or not 0 < samples.size <= MAX_FRAMES
                or samples.dtype.kind != "f" or not np.isfinite(samples).all()
                or np.max(np.abs(samples)) > 1):
            raise ValueError("Invalid input")
        samples = samples.astype(np.float32, copy=False)
        uncertain = False
        if mode == "auto":
            # Small identifies the dominant language before lazy decoding.
            segments, info = self.transcribe("en", samples, None)
            detected = info.language
            uncertain = detected not in ("hi", "en") or info.language_probability < 0.65
            if detected in ("hi", "ur"):
                # Hindi speech was sometimes classified as Urdu in the pilot.
                segments, _ = self.transcribe("hi", samples, "hi")
        else:
            key = "en" if mode == "en" else "hi"
            segments, _ = self.transcribe(key, samples, LANGUAGES[mode])
        text = ""
        for segment in segments:
            if len(text) + len(segment.text) > MAX_TEXT:
                raise ValueError("Draft too long")
            text += segment.text
        result = inspect_text(text)
        if uncertain and result["draft"]:
            result["warnings"].append("uncertain")
        return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Requests and transcripts stay out of access logs.

    def allowed(self):
        return self.headers.get_all("Host") == [self.server.host]

    def reply(self, code, body, mime="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; "
                         "style-src 'self' 'unsafe-inline'; media-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        pages = {"/": ("web/v5.html", "text/html; charset=utf-8"),
                 "/v5.css": ("web/v5.css", "text/css; charset=utf-8"),
                 "/v5.js": ("web/v5.js", "text/javascript; charset=utf-8"),
                 "/check": ("speech_check.html", "text/html; charset=utf-8"),
                 "/check.js": ("speech_check.js", "text/javascript; charset=utf-8")}
        if not self.allowed() or self.path not in pages:
            return self.reply(404, {})
        name, mime = pages[self.path]
        self.reply(200, (ROOT / name).read_bytes(), mime)

    def do_POST(self):
        if (not self.allowed() or self.headers.get_all("Origin") != ["http://" + self.server.host]
                or self.headers.get("Content-Type") != "application/octet-stream"
                or self.headers.get("Transfer-Encoding") is not None):
            return self.reply(403, {})
        mode = self.path.removeprefix("/speech/")
        if self.path != "/speech/" + mode or mode not in LANGUAGES:
            return self.reply(404, {})
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch("[0-9]{1,6}", lengths[0]):
            return self.reply(400, {})
        size = int(lengths[0])
        if size % 2 or not 0 < size <= MAX_FRAMES * 2:
            return self.reply(413, {})
        data = self.rfile.read(size)
        if len(data) != size:
            return self.reply(400, {})
        samples = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768
        try:
            result = self.server.backend.recognize(mode, samples)
        except Exception:
            return self.reply(503, {"error": "Check the local model or try a shorter clip."})
        self.reply(200, result)


class LocalServer(HTTPServer):
    def __init__(self, backend):
        super().__init__(("127.0.0.1", 0), Handler)
        self.host = "127.0.0.1:" + str(self.server_port)
        self.backend = backend

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hindi", type=Path, default=Path.home() / "Downloads/Collabora-Hindi")
    parser.add_argument("--english", type=Path)
    args = parser.parse_args()
    english = args.english
    if english is None:
        cache = Path.home() / ".cache/huggingface/hub/models--Systran--faster-whisper-small/snapshots"
        candidates = [p.parent for p in cache.glob("*/model.bin")]
        if len(candidates) != 1:
            parser.error("Specify the local Small snapshot directory with --english")
        english = candidates[0]
    with LocalServer(Backend({"en": english, "hi": args.hindi})) as server:
        print("Open http://" + server.host + " in Chrome. Ctrl+C stops the server.", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
