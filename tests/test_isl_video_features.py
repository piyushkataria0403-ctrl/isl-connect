from types import SimpleNamespace
import numpy as np
from isl_video_features import landmarks

def point(visibility=1):
    return SimpleNamespace(x=0.2, y=0.3, z=0.4, visibility=visibility)

def test_mapping():
    result = SimpleNamespace(pose_landmarks=[point()]*33,
        left_hand_landmarks=[point()]*21, right_hand_landmarks=[])
    a = landmarks(result)
    assert a.shape == (75, 3)
    assert np.isfinite(a[:54]).all()
    assert np.isnan(a[54:]).all()

def test_visibility():
    result = SimpleNamespace(pose_landmarks=[point(0.1)]*33,
        left_hand_landmarks=[], right_hand_landmarks=[])
    assert np.isnan(landmarks(result)).all()
