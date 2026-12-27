"""Local OpenHands INCLUDE LSTM. Only read pinned float arrays, never unpickle."""
import csv
import hashlib
import io
from pathlib import Path
import zipfile

import numpy as np

WEIGHTS = "22e3b923fa066dd37c7ae44899fe00dacc737df61f00c730853b77f7ab58018d"
METADATA = "f4d229aaf56cc85266feb9d8526407513382113294dbe75fc3772f881d0fc6e3"
FRAME_BYTES = 54 * 4
MAX_BYTES = 160 * FRAME_BYTES


def checked_zip(path, digest, limit=20_000_000):
    with path.open("rb") as stream:
        raw = stream.read(limit+1)
    if len(raw) > limit or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Unexpected model archive")
    return zipfile.ZipFile(io.BytesIO(raw))


def prepare(raw):
    if not 10 * FRAME_BYTES <= len(raw) <= MAX_BYTES or len(raw) % FRAME_BYTES:
        raise ValueError("Invalid clip size")
    points = np.frombuffer(raw, "<f4").reshape(-1, 27, 2)
    if not np.isfinite(points).all() or np.abs(points).max() > 2:
        raise ValueError("Invalid landmark")
    shoulders = points[:, 3:5]
    widths = np.linalg.norm(shoulders[:, 0] - shoulders[:, 1], axis=1)
    if widths.min() < .045 or widths.max() > 1 or widths.max() > 2 * widths.min():
        return None
    hands = points[:, 7:].reshape(len(points), 2, 10, 2)
    seen = np.any(hands != 0, axis=(2, 3))
    if seen.any(axis=1).mean() < .7:
        return None
    # Normalize across the entire clip, preserving motion relative to the body.
    xy = (points - shoulders.mean(axis=(0, 1))) / widths.mean()
    pair = seen[1:] & seen[:-1]
    delta = np.diff(xy[:, 7:].reshape(hands.shape), axis=0)
    if np.count_nonzero((np.linalg.norm(delta, axis=-1).mean(axis=-1) > .025) & pair) < 3:
        return None
    return xy.transpose(0, 2, 1).reshape(len(points), 54)


def softmax(x):
    exp = np.exp(x - x.max())
    return exp / exp.sum()


def sigmoid(x):
    return 1 / (1 + np.exp(-np.clip(x, -80, 80)))


def decision(scores, labels):
    if scores.shape != (263,) or not np.isfinite(scores).all():
        return None
    if scores.min() < 0 or scores.max() > 1 or not np.isclose(scores.sum(), 1, atol=1e-5):
        return None
    first, second = scores.argsort()[-2:][::-1]
    # Experimental abstention thresholds pending held-out calibration.
    if scores[first] < .85 or scores[first] - scores[second] < .75:
        return None
    return labels[first]


class SignModel:
    def __init__(self, folder):
        folder = Path(folder)
        self.labels = load_labels(folder)
        with checked_zip(folder / 'include_lstm.zip', WEIGHTS) as archive:
            data = archive.read('include/lstm/epoch=294-step=63719.ckpt')
        with zipfile.ZipFile(io.BytesIO(data)) as ckpt:
            w, self.query, self.pool, self.out, self.bias = [
                np.frombuffer(ckpt.read(f'archive/data/{i}'), '<f4') for i in range(5)]
        # This exact checkpoint packs all recurrent matrices before the biases.
        self.layers = []
        cursor = 0
        for index, width in enumerate([54, 54] + [256] * 6):
            mid = cursor + 512 * width
            end = mid + 512 * 128
            b = 1366016 + index * 1024
            self.layers.append((w[cursor:mid].reshape(512, width),
                                w[mid:end].reshape(512, 128),
                                w[b:b+512] + w[b+512:b+1024]))
            cursor = end

    @staticmethod
    def single_step(x, weights):
        # OpenHands RNNClassifier passes (1,T,F) into a time-first LSTM.
        # At batch size one, every frame is a separate one-step sequence.
        # Reproduce upstream inference without mixing independent clips.
        inputs, _, bias = weights
        i, _, g, o = np.split(x @ inputs.T + bias, 4, axis=1)
        return sigmoid(o) * np.tanh(sigmoid(i) * np.tanh(g))

    def predict(self, x):
        for i in range(0, 8, 2):
            x = np.concatenate([self.single_step(x, layer)
                                for layer in self.layers[i:i+2]], axis=1)
        last = x[-1]
        context = softmax(x @ self.query.reshape(256, 256).T @ last) @ x
        pooled = np.tanh(self.pool.reshape(256, 512) @ np.r_[context, last])
        return softmax(self.out.reshape(263, 256) @ pooled + self.bias)

    def recognize(self, raw):
        clip = prepare(raw)
        return None if clip is None else decision(self.predict(clip), self.labels)


def load_labels(folder):
    with checked_zip(folder / 'include_metadata.zip', METADATA) as metadata:
        with metadata.open('Train_Test_Split/test_include.csv') as stream:
            names = sorted({row['Word'] for row in csv.DictReader(io.TextIOWrapper(stream))})
            return [name.split('.', 1)[-1].strip() for name in names]
