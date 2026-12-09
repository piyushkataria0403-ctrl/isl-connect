"""Integrity baseline independently matched against versioned Google downloads."""
import hashlib
from pathlib import Path

HASHES = {
    "hand": "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1",
    "holistic": "e2dab61191e2dcd0a15f943d8e3ed1dce13c82dfa597b9dd39f562975a50c3f8",
}

def verified_model(path, kind):
    try:
        with Path(path).open("rb") as file:
            data = file.read(64 * 1024 * 1024 + 1)
    except OSError as exc:
        raise SystemExit(f"Cannot read model: {exc}") from exc
    if len(data) > 64 * 1024 * 1024 or hashlib.sha256(data).hexdigest() != HASHES[kind]:
        raise SystemExit("Model integrity check failed. Obtain the verified version from the documented source.")
    return data
