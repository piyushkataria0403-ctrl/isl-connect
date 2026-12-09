import numpy as np
import pytest
from isl_features import encode

def sample():
    a = np.zeros((10, 75, 3), dtype=np.float32)
    a[:, 11, 0] = 0.2
    a[:, 12, 0] = 0.6
    return a

def test_shape():
    assert encode(sample()).shape == (32, 300)

def test_translation_invariance():
    a = sample()
    np.testing.assert_allclose(encode(a), encode(a + 0.1), atol=1e-6)

def test_missing_hands():
    a = sample()
    a[:, 33:] = np.nan
    with pytest.raises(ValueError):
        encode(a)

def test_missing_shoulders():
    a = sample()
    a[:, 11] = np.nan
    with pytest.raises(ValueError):
        encode(a)
