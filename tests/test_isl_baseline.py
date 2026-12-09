import numpy as np
from isl_features import encode
from isl_baseline import classify

def sequence(offset=0):
    a = np.zeros((10, 75, 3), dtype=np.float32)
    a[:, 11, 0] = 0.2
    a[:, 12, 0] = 0.6
    a[:, 33:, 1] = offset
    return a

def test_matching():
    examples = {"a": [encode(sequence())], "b": [encode(sequence(0.4))]}
    assert classify(sequence(), examples, threshold=0.1, margin=0.01) == "a"

def test_ambiguous():
    feature = encode(sequence())
    assert classify(sequence(), {"a": [feature], "b": [feature]}, threshold=0.1, margin=0.01) is None

def test_unknown():
    examples = {"a": [encode(sequence())], "b": [encode(sequence(0.4))]}
    assert classify(sequence(0.9), examples, threshold=0.1, margin=0.01) is None
