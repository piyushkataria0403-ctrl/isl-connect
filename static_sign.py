"""Experimental static-sign classifier. No bundled or validated ISL vocabulary."""
import math

def features(points):
    if len(points) != 21 or any(len(p) != 3 for p in points):
        raise ValueError("Expected 21 three-dimensional hand landmarks")
    if not all(math.isfinite(v) for p in points for v in p):
        raise ValueError("Non-finite landmark")
    origin = points[0]
    centered = [[v-o for v,o in zip(p,origin)] for p in points]
    scale = max(math.sqrt(sum(v*v for v in p)) for p in centered)
    if scale < 1e-8:
        raise ValueError("Degenerate hand")
    return [v/scale for p in centered for v in p]

def predict(points, samples, max_distance=0.12, min_margin=0.025):
    """Nearest-example classifier with rejection; thresholds are uncalibrated."""
    query = features(points)
    scores = {}
    for sample in samples:
        label = sample["label"]
        vector = features(sample["points"])
        distance = math.sqrt(sum((a-b)**2 for a,b in zip(query,vector))/len(query))
        scores[label] = min(scores.get(label, float("inf")), distance)
    ranked = sorted(scores.items(), key=lambda item:item[1])
    if len(ranked) < 2:
        return None
    label, distance = ranked[0]
    if distance > max_distance or ranked[1][1]-distance < min_margin:
        return None
    return label
