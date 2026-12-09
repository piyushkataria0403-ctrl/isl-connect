"""Extract verified local clips to a new feature archive; never upload data."""
import argparse
import json
from pathlib import Path
import numpy as np
from isl_manifest import load
from isl_video_features import extract

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--model", type=Path, default=Path("models/holistic_landmarker.task"))
    args = p.parse_args()
    rows = load(args.manifest)
    if len(rows) > 2000:
        p.error("Process at most 2000 clips per batch")
    if args.output.exists():
        p.error("Output already exists")
    features = []
    for i, row in enumerate(rows):
        try:
            features.append(extract(args.root, row, args.model))
        except (ValueError, OSError, RuntimeError) as exc:
            raise SystemExit(f"Clip {i+1} failed: {exc}") from exc
        print(f"Processed {i+1}/{len(rows)}", flush=True)
    metadata = [{k: r[k] for k in ("label", "signer", "split", "source", "licence", "sha256")} for r in rows]
    with args.output.open("xb") as stream:
        np.savez_compressed(stream, features=np.stack(features),
                            metadata=np.array(json.dumps(metadata)))
if __name__ == "__main__":
    main()
