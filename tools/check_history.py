"""Scan reachable Git blobs for common credential patterns; limited coverage."""
import subprocess
from check_secrets import PATTERNS

def main():
    objects = subprocess.check_output(["git", "rev-list", "--objects", "--all"]).splitlines()
    ids = [line.split(b" ", 1)[0] for line in objects]
    metadata = subprocess.check_output(["git", "cat-file", "--batch-check"], input=b"\n".join(ids)+b"\n")
    flagged = []
    for line in metadata.splitlines():
        oid, kind, size = line.split()
        if kind != b"blob":
            continue
        if int(size) > 10_000_000:
            print("Large blob requires separate review:", oid.decode())
            flagged.append(oid)
            continue
        data = subprocess.check_output(["git", "cat-file", "blob", oid.decode()])
        if any(pattern.search(data) for pattern in PATTERNS):
            print("Potential credential in blob:", oid.decode())
            flagged.append(oid)
    return int(bool(flagged))

if __name__ == "__main__":
    raise SystemExit(main())
