"""Experimental nearest-example baseline. Thresholds require held-out calibration."""
import numpy as np
from isl_features import encode

def classify(sequence, examples, *, threshold, margin):
    if not np.isfinite([threshold, margin]).all() or threshold <= 0 or margin <= 0:
        raise ValueError("Positive finite calibrated thresholds required")
    query = encode(sequence)
    scores = {}
    for label, samples in examples.items():
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Invalid label")
        distances = []
        for sample in samples:
            feature = np.asarray(sample, dtype=np.float32)
            if feature.shape != query.shape or not np.isfinite(feature).all():
                raise ValueError("Invalid stored features")
            distances.append(float(np.sqrt(np.mean((query-feature)**2))))
        if distances:
            scores[label] = min(distances)
    ranked = sorted(scores.items(), key=lambda item: item[1])
    if len(ranked) < 2:
        return None
    if ranked[0][1] > threshold or ranked[1][1]-ranked[0][1] < margin:
        return None
    return ranked[0][0]
