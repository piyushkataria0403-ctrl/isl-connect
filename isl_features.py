"""Experimental fixed-length features for isolated signs, not a trained translator."""
import numpy as np

def encode(sequence, frames=32):
    """Input: T x 75 x 3, pose then left and right hands; missing points NaN."""
    a = np.asarray(sequence, dtype=np.float32)
    if a.ndim != 3 or a.shape[1:] != (75, 3) or not 2 <= len(a) <= 1800:
        raise ValueError("Expected 2 to 1800 frames of 75 xyz landmarks")
    if frames != 32:
        raise ValueError("Feature format requires 32 frames")
    shoulders = a[:, [11, 12], :]
    valid = np.isfinite(shoulders).all(axis=(1, 2))
    scale = np.linalg.norm(shoulders[:, 0, :2] - shoulders[:, 1, :2], axis=1)
    valid &= scale > 0.01
    if valid.sum() < max(2, len(a) * 0.7):
        raise ValueError("Insufficient shoulder tracking")
    a = a[valid]
    scale = scale[valid]
    center = shoulders[valid].mean(axis=1)
    mask = np.isfinite(a).all(axis=2)
    if not mask[:, 33:].any():
        raise ValueError("No tracked hands")
    normalized = (a - center[:, None, :]) / scale[:, None, None]
    normalized = np.where(mask[:, :, None], normalized, 0)
    indices = np.rint(np.linspace(0, len(a)-1, frames)).astype(int)
    return np.concatenate([normalized[indices].reshape(frames, -1), mask[indices]], axis=1).astype(np.float32)
