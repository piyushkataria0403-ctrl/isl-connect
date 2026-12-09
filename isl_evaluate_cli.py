import argparse
import json
from pathlib import Path
import numpy as np
from isl_evaluate import evaluate

def main():
    p = argparse.ArgumentParser(description="Evaluate trusted locally generated ISL features")
    p.add_argument("archive", type=Path)
    args = p.parse_args()
    with np.load(args.archive, allow_pickle=False) as data:
        result = evaluate(data["features"], json.loads(data["metadata"].item()))
    print(json.dumps(result, indent=2, allow_nan=False))

if __name__ == "__main__":
    main()
