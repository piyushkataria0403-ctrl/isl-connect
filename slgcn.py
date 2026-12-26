"""Inference-only OpenHands INCLUDE SL-GCN. T,V,C internally, one clip at a time."""
import io
from pathlib import Path
import zipfile
import numpy as np
from sign_model import checked_zip, load_labels, sigmoid, softmax, prepare, decision

DIGEST = '0aa8eb27091dff71e5ae721a648a7410abb827c495731d3da43c55f195757a52'
# First persisted buffer of each graph block in this exact checkpoint.
START = (5,42,72,102,132,176,206,236,280,310)


def convolution(x, weights, bias, stride=1):
    """Same-padded correlation over axis zero. Weights are output,input,kernel."""
    width = weights.shape[-1]
    padding = [(width//2, width//2)] + [(0, 0)]*(x.ndim-1)
    frames = np.pad(x, padding)
    windows = np.lib.stride_tricks.sliding_window_view(frames, width, axis=0)[::stride]
    return windows.reshape(*windows.shape[:-2], -1) @ weights.reshape(len(bias), -1).T + bias


# Experimental vocabulary fixed to the paired evaluation list.
PILOT = ('Friend','Student','Dog','Car','Bus','Morning','Evening','Loud','School','Camera','Computer')


def pilot_decision(scores, labels):
    # Rank over all 263 outputs before filtering to avoid inflating scores.
    label = decision(scores, labels)
    if label and scores.max() >= .99 and label.casefold() in {v.casefold() for v in PILOT}:
        return label
    return None


class GraphModel:
    def __init__(self, folder):
        folder = Path(folder)
        self.labels = load_labels(folder)
        with checked_zip(folder/'include_slgcn.zip', DIGEST, 41_000_000) as z:
            data = z.read('include/sl_gcn/epoch=112-step=12203.ckpt')
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            # Read only the numbered state buffers. No pickle or optimizer state.
            self.weights = [np.frombuffer(archive.read(f'archive/data/{i}'), '<f4')
                            for i in range(342)]

    def bn(self, x, i):
        scale, bias, mean, var = self.weights[i:i+4]
        return (x-mean)*(scale/np.sqrt(var+1e-5)) + bias

    def attention(self, y, i):
        w = self.weights
        channels = y.shape[-1]
        for axis, start in [(0,i+2), (1,i)]:
            kernel = w[start].reshape(1, channels, -1)
            gate = sigmoid(convolution(y.mean(axis=axis), kernel, w[start+1]))
            y = y * (1 + np.expand_dims(gate, axis))
        hidden = np.maximum(0, w[i+4].reshape(-1,channels) @ y.mean(axis=(0,1)) + w[i+5])
        return y * (1 + sigmoid(w[i+6].reshape(channels,-1) @ hidden + w[i+7]))

    def block(self, x, level):
        w = self.weights
        base = START[level]
        channels = len(w[base+3])//3
        project = channels != x.shape[-1]
        stride = 2 if level in (4,7) else 1
        adj = w[base+1].reshape(3,8,27,27)
        adj = adj / (adj.sum(axis=2,keepdims=True)+.001)
        y = x @ w[base+2].reshape(x.shape[-1],-1) + w[base+3]
        down = x
        i = base+5
        if project:
            down = self.bn(x @ w[i].reshape(channels,-1).T+w[i+1], i+2)
            i += 7
        # Channel group repeats modulo eight, matching repeat() in OpenHands.
        y = self.bn(y,i).reshape(len(x),27,3,channels//8,8)
        y = graph_mix(y, adj)
        y = np.maximum(self.bn(y,i+5)+down,0)
        temporal = i+10
        attention = temporal+7
        skip = x if level else 0
        if stride==2:
            skip = self.bn(x[::2] @ w[attention].reshape(channels,-1).T+w[attention+1], attention+2)
            attention += 7
        y = self.attention(y,attention)
        y = convolution(y,w[temporal].reshape(channels,channels,9),w[temporal+1],stride)
        return np.maximum(self.bn(y,temporal+2)+skip,0)

    def predict(self, clip):
        x = clip.reshape(-1,2,27).transpose(0,2,1)
        x = self.bn(x.reshape(-1,54),0).reshape(-1,27,2)
        for level in range(10):
            x = self.block(x,level)
        return softmax(self.weights[340].reshape(263,256) @ x.mean(axis=(0,1))+self.weights[341])

    def recognize(self, raw):
        x = prepare(raw)
        return None if x is None else pilot_decision(self.predict(x), self.labels)


def graph_mix(y, adj):
    # Group the channels into eight banks for batched matrix multiplication.
    t, v, k, c, g = y.shape
    bank = y.transpose(2,4,0,3,1).reshape(k,g,t*c,v)
    mixed = (bank @ adj).sum(axis=0)
    return mixed.reshape(g,t,c,v).transpose(1,3,2,0).reshape(t,v,c*g)
