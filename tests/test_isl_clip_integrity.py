import hashlib
import pytest
from isl_clip_integrity import verify_clip

def test_valid(tmp_path):
    data = b"synthetic clip"
    path = tmp_path / "clip.mp4"
    path.write_bytes(data)
    assert verify_clip(tmp_path, {"path": path.name, "sha256": hashlib.sha256(data).hexdigest()}) == path

def test_mismatch(tmp_path):
    (tmp_path / "clip.mp4").write_bytes(b"test")
    with pytest.raises(ValueError):
        verify_clip(tmp_path, {"path": "clip.mp4", "sha256": "0"*64})

def test_size(tmp_path):
    (tmp_path / "clip.mp4").write_bytes(b"test")
    with pytest.raises(ValueError):
        verify_clip(tmp_path, {"path": "clip.mp4", "sha256": "0"*64}, max_bytes=2)

def test_escape(tmp_path):
    root = tmp_path / "dataset"
    root.mkdir()
    (tmp_path / "outside.mp4").write_bytes(b"test")
    with pytest.raises(ValueError):
        verify_clip(root, {"path": "../outside.mp4", "sha256": "0"*64})
