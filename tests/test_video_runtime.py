import hashlib
from pathlib import Path
import numpy as np
import pytest
from isl_video_features import extract

def test_blank_video_rejected(tmp_path):
    model = Path("models/holistic_landmarker.task")
    if not model.is_file():
        pytest.skip("Verified model not available")
    import cv2
    path = tmp_path / "blank.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (320, 240))
    try:
        assert writer.isOpened(), "Synthetic video writer unavailable"
        for _ in range(10):
            writer.write(np.zeros((240, 320, 3), dtype=np.uint8))
    finally:
        writer.release()
    record = {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    with pytest.raises(ValueError, match="Insufficient shoulder tracking"):
        extract(tmp_path, record, model)
