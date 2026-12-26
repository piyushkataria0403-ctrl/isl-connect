"""Offline paired evaluation on BSenseLab ISL-Connect whole-body arrays."""
import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from sign_model import SignModel, prepare, decision
from slgcn import GraphModel, PILOT, pilot_decision

GROUPS = {'pilot': ('001','005','009','012','015'), 'held': ('002','006','010')}
KNOWN = PILOT
OUTSIDE = ('Absent','Zoo')
FINGERS = np.array([0,4,5,8,9,12,13,16,17,20])


def convert(pose):
    if (pose.ndim != 3 or pose.shape[1:] != (133,3) or not 10 <= len(pose) <= 600
            or not np.isfinite(pose).all()):
        raise ValueError('Invalid whole-body array')
    # COCO WholeBody. Approximate Holistic eye anchors with COCO eye centers.
    idx = np.r_[0,1,2,5,6,7,8,91+FINGERS,112+FINGERS]
    points = pose[:,idx,:2].astype('<f4')
    # Use the recording aspect ratio. Absolute scale cancels in shoulder normalization.
    points /= [2560,1440]
    for offset, wrist in [(7,91),(17,112)]:
        points[pose[:,wrist,2]<.3,offset:offset+10] = 0
    valid = np.flatnonzero(np.any(points[:,7:]!=0,axis=(1,2)))
    if len(valid)<10:
        return None
    # Trim idle ends only and preserve interior dropouts.
    points = points[valid[0]:valid[-1]+1]
    if len(points)>160:
        points = points[np.linspace(0,len(points)-1,160).round().astype(int)]
    return prepare(points.tobytes())


def evaluate(folder, group):
    models = [SignModel('models'), GraphModel('models')]
    labels = models[0].labels
    vocabulary = {x.casefold() for x in labels}
    if any(w.casefold() not in vocabulary for w in KNOWN) or any(w.casefold() in vocabulary for w in OUTSIDE):
        raise ValueError('Check vocabulary')
    totals = Counter()
    stats = {name:Counter(correct=0,wrong=0,false_accept=0) for name in ['lstm','slgcn','agreement','restricted']}
    times = [[],[]]
    for user in GROUPS[group]:
        for word in KNOWN+OUTSIDE:
            matches = sorted(folder.glob(f'Pose-user{user}-{word}__*.npy'))
            if not matches:
                raise ValueError(f'Missing {user} {word}')
            path = matches[0]
            if path.is_symlink() or path.stat().st_size>2_000_000:
                raise ValueError('Invalid input file')
            pose = np.load(path,allow_pickle=False,mmap_mode='r')
            x = convert(pose)
            known = word in KNOWN
            totals['known' if known else 'outside'] += 1
            if x is None:
                totals['quality_reject_known' if known else 'quality_reject_outside'] += 1
                continue
            choices = []
            for model, name, durations in zip(models,['lstm','slgcn'],times):
                start = perf_counter()
                scores = model.predict(x)
                durations.append((perf_counter()-start)*1000)
                if not np.isfinite(scores).all():
                    raise ValueError('Invalid model output')
                correct = labels[scores.argmax()].casefold()==word.casefold()
                stats[name]['raw_correct'] += int(correct and known)
                choices.append(decision(scores,labels))
            choices.append(choices[0] if choices[0]==choices[1] else None)
            choices.append(pilot_decision(scores,labels))
            for name,label in zip(stats,choices):
                if label is None:
                    continue
                metric = ('correct' if label.casefold()==word.casefold() else 'wrong') if known else 'false_accept'
                stats[name][metric] += 1
    for row in stats.values():
        row["known_rejected"] = totals["known"] - row["correct"] - row["wrong"]
    return dict(totals=totals,results=stats,median_cpu_ms=[round(float(np.median(t)),1) if t else None for t in times])


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--group',choices=GROUPS,default='pilot')
    args=parser.parse_args()
    print(json.dumps(evaluate(args.folder,args.group)))
