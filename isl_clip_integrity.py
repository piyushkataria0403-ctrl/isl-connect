"""Local clip verification; no downloads or decoding."""
import hashlib
from pathlib import Path

def verify_clip(root, record, max_bytes=256*1024*1024):
    root = Path(root).resolve(strict=True)
    path = (root / record["path"]).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Clip outside dataset root or not a regular file")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b""):
            size += len(chunk)
            if size > max_bytes:
                raise ValueError("Clip exceeds size limit")
            digest.update(chunk)
    if not size or digest.hexdigest() != record["sha256"].lower():
        raise ValueError("Clip integrity mismatch")
    return path
