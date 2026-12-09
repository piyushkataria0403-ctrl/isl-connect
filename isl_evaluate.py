"""Evaluate extracted features without loading executable model files."""
import numpy as np

def evaluate(features, metadata):
    x = np.asarray(features, dtype=np.float32)
    if x.shape != (len(metadata), 32, 300) or not np.isfinite(x).all():
        raise ValueError("Invalid feature archive")
    groups = {}
    for row in metadata:
        split = row["split"]
        if split not in ("train", "validation", "test"):
            raise ValueError("Invalid split")
        if row["signer"] in groups and groups[row["signer"]] != split:
            raise ValueError("Signer leakage")
        groups[row["signer"]] = split
    splits = {s: [i for i,r in enumerate(metadata) if r["split"] == s]
              for s in ("train", "validation", "test")}
    if not all(splits.values()):
        raise ValueError("Empty split")
    labels = sorted({metadata[i]["label"] for i in splits["train"]})
    if len(labels) < 2:
        raise ValueError("At least two training labels required")
    train = {label: x[[i for i in splits["train"] if metadata[i]["label"] == label]]
             for label in labels}
    def scores(indices):
        result = []
        for i in indices:
            distances = sorted((float(np.sqrt(np.mean((samples-x[i])**2, axis=(1,2))).min()), label)
                               for label,samples in train.items())
            result.append((metadata[i]["label"], distances[0][1], distances[0][0],
                           distances[1][0]-distances[0][0]))
        return result
    def metrics(rows, threshold, margin):
        truth = [a if a in train else None for a,_,_,_ in rows]
        pred = [b if d <= threshold and m >= margin else None for _,b,d,m in rows]
        classes = set(truth) | set(pred)
        f1 = []
        for c in classes:
            tp = sum(a == c and b == c for a,b in zip(truth,pred))
            denom = truth.count(c) + pred.count(c)
            f1.append(2*tp/denom)
        return {"accuracy": sum(a == b for a,b in zip(truth,pred))/len(rows),
                "macro_f1": sum(f1)/len(f1), "rejection_rate": pred.count(None)/len(rows),
                "unknown_examples": truth.count(None), "samples": len(rows)}
    val = scores(splits["validation"])
    candidates = [(t,m) for t in (0.05,0.1,0.2,0.4,0.8) for m in (0.005,0.01,0.025,0.05)]
    threshold,margin = max(candidates,key=lambda p: metrics(val,*p)["macro_f1"])
    return {"threshold":threshold,"margin":margin,"labels":labels,
            "validation":metrics(val,threshold,margin),
            "test":metrics(scores(splits["test"]),threshold,margin)}
