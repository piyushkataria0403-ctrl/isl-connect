"""Inventory extracted dataset without decoding or modifying videos."""
import hashlib
import json
from pathlib import Path
from tkinter import Tk, filedialog

def inspect(root):
    groups = {}
    seen = {}
    duplicates = []
    other = []
    empty = []
    for p in sorted(root.rglob("*")):
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()):
            continue
        rel = p.relative_to(root).as_posix()
        if p.suffix.lower() not in {".mp4",".avi",".mov",".mkv",".webm",".mpeg",".mpg",".m4v"}:
            other.append(rel)
            continue
        size = p.stat().st_size
        if not size:
            empty.append(rel)
        h = hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda: f.read(1024*1024), b""):
                h.update(chunk)
        digest = h.hexdigest()
        if digest in seen:
            duplicates.append([seen[digest], rel])
        else:
            seen[digest] = rel
        groups.setdefault(rel.split("/")[0], []).append({"path":rel,"bytes":size})
    return {"video_count":sum(map(len,groups.values())), "folders":groups,
            "other_files":other,"empty_videos":empty,"duplicates":duplicates,
            "note":"Signer identity and video decodability are not verified."}

def main():
    window = Tk()
    window.withdraw()
    folder = filedialog.askdirectory(title="Select extracted sign project folder")
    window.destroy()
    if not folder:
        return
    print(json.dumps(inspect(Path(folder)), indent=2, ensure_ascii=True))

if __name__ == "__main__":
    main()
