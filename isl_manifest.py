"""Validate metadata before any dataset processing. Does not verify legal rights."""
import json
from pathlib import PurePosixPath

def validate(records):
    if not isinstance(records, list) or not records:
        raise ValueError("Nonempty record list required")
    signers, paths, digests = {}, set(), set()
    for row in records:
        if not isinstance(row, dict):
            raise ValueError("Invalid record")
        for key in ("path", "label", "signer", "split", "source", "licence", "sha256"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Missing {key}")
        path = PurePosixPath(row["path"])
        if path.is_absolute() or ".." in path.parts or "\\" in row["path"] or ":" in row["path"]:
            raise ValueError("Unsafe relative path")
        digest = row["sha256"].lower()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ValueError("Invalid digest")
        if path in paths or digest in digests:
            raise ValueError("Duplicate clip")
        paths.add(path)
        digests.add(digest)
        split = row["split"]
        if split not in {"train", "validation", "test"}:
            raise ValueError("Invalid split")
        signer = row["signer"]
        if signer in signers and signers[signer] != split:
            raise ValueError("Signer leakage between splits")
        signers[signer] = split
    if set(signers.values()) != {"train", "validation", "test"}:
        raise ValueError("All three splits required")
    return records

def load(path):
    with open(path, encoding="utf-8") as file:
        return validate(json.load(file))
