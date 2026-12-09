from inspect_dataset import inspect

def test_inventory(tmp_path):
    folder = tmp_path / "1.bird"
    folder.mkdir()
    (folder / "a.mp4").write_bytes(b"sample")
    (folder / "b.mp4").write_bytes(b"sample")
    (folder / "empty.mp4").touch()
    (tmp_path / "notes.txt").touch()
    result = inspect(tmp_path)
    assert result["video_count"] == 3
    assert len(result["duplicates"]) == 1
    assert result["empty_videos"] == ["1.bird/empty.mp4"]
    assert result["other_files"] == ["notes.txt"]
