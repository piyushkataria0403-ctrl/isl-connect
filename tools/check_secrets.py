"""Limited credential pattern guard; not a comprehensive secret scanner."""
import re
import subprocess
from pathlib import Path

PATTERNS = [
    re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    re.compile(rb"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(rb"github_pat_[A-Za-z0-9_]{50,}"),
    re.compile(rb"AKIA[A-Z0-9]{16}"),
]
def main():
    paths = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
    flagged = []
    for raw in paths:
        if not raw:
            continue
        path = Path(raw.decode("utf-8"))
        if path.resolve() == Path(__file__).resolve():
            continue
        if path.is_symlink() or not path.is_file():
            continue
        if any(p.search(path.read_bytes()) for p in PATTERNS):
            flagged.append(str(path))
    for name in flagged:
        print("Potential credential in:", name)
    return int(bool(flagged))

if __name__ == "__main__":
    raise SystemExit(main())
