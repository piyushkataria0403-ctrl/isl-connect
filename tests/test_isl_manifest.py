import pytest
from isl_manifest import validate

def records():
    return [dict(path=f"{i}.mp4", label="example", signer=str(i), split=s,
                 source="synthetic", licence="test-only", sha256=str(i)*64)
            for i, s in enumerate(("train", "validation", "test"))]

def test_valid():
    assert len(validate(records())) == 3

@pytest.mark.parametrize("key,value", [("signer","0"),("path","../bad.mp4"),("sha256","0"*64),("licence","")])
def test_invalid(key,value):
    rows = records()
    rows[1][key] = value
    with pytest.raises(ValueError):
        validate(rows)
