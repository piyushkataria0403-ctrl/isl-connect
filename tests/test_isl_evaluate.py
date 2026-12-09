import numpy as np
import pytest
from isl_evaluate import evaluate

def fixture():
    rows = [dict(label=label, signer=split, split=split)
            for split in ("train","validation","test") for label in ("a","b")]
    x = np.stack([np.full((32,300), i%2, dtype=np.float32) for i in range(6)])
    return x, rows

def test_separable():
    x, rows = fixture()
    assert evaluate(x, rows)["test"]["accuracy"] == 1

def test_leakage():
    x, rows = fixture()
    rows[4]["signer"] = "train"
    with pytest.raises(ValueError, match="Signer leakage"):
        evaluate(x, rows)

def test_bad_features():
    x, rows = fixture()
    x[0,0,0] = np.nan
    with pytest.raises(ValueError):
        evaluate(x, rows)
