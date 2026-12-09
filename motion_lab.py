"""Experimental motion recognition using local landmark sequences, not ISL."""
import argparse
import json
from pathlib import Path
from collections import deque
import time

def main():
    import cv2
    import mediapipe as mp
    import numpy as np
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["collect", "recognize"])
    p.add_argument("--label")
    p.add_argument("--data", type=Path, default=Path("motion_samples.json"))
    args = p.parse_args()
    if args.mode == "collect" and not args.label:
        p.error("Provide --label")
    samples = json.loads(args.data.read_text()) if args.data.exists() else []
    if args.mode == "recognize" and len({s["label"] for s in samples}) < 2:
        p.error("Collect at least two motion classes")
    def vector(seq):
        a = np.asarray(seq, dtype=float)
        # Compare motion range, travel and net direction rather than frame alignment.
        delta = np.diff(a, axis=0)
        span = np.ptp(a, axis=0)
        travel = np.sum(np.abs(delta), axis=0)
        net = a[-1] - a[0]
        return np.array([span[0], span[1], travel[0]*0.5,
                         travel[1]*0.5, abs(net[0]), net[1]])
    bank = [(s["label"], vector(s["sequence"])) for s in samples]
    cam = cv2.VideoCapture(0)
    frames = deque(maxlen=20)
    recording = False
    last = 0.0
    message = "Space: start recording" if args.mode == "collect" else "Show one hand"
    try:
        if not cam.isOpened():
            raise RuntimeError("Camera unavailable")
        with mp.solutions.holistic.Holistic(model_complexity=0, min_detection_confidence=0.6, min_tracking_confidence=0.6) as model:
            while True:
                ok, frame = cam.read()
                if not ok:
                    break
                r = model.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                hand = r.right_hand_landmarks
                pose = r.pose_landmarks
                now = time.monotonic()
                point = None
                if hand and pose:
                    a,b = pose.landmark[11], pose.landmark[12]
                    scale = ((a.x-b.x)**2+(a.y-b.y)**2)**0.5
                    if scale > 0.03 and min(a.visibility,b.visibility)>0.5:
                        w = hand.landmark[0]
                        point = [(w.x-(a.x+b.x)/2)/scale,(w.y-(a.y+b.y)/2)/scale]
                    mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.holistic.HAND_CONNECTIONS)
                if point is None:
                    frames.clear()
                    recording = False
                    message = "Show right hand and both shoulders"
                elif now-last >= 0.1:
                    last = now
                    if recording or args.mode == "recognize":
                        frames.append(point)
                    if recording:
                        message = f"Recording {len(frames)}/20"
                        if len(frames)==20:
                            samples.append({"label":args.label,"sequence":list(frames)})
                            tmp=args.data.with_suffix(".tmp")
                            tmp.write_text(json.dumps(samples))
                            tmp.replace(args.data)
                            recording=False
                            frames.clear()
                            message=f"Saved {len(samples)} total. Space: next"
                    elif args.mode=="recognize" and len(frames)==20:
                        q=vector(frames)
                        scores={}
                        for label,v in bank:
                            d=float(np.sqrt(np.mean((q-v)**2)))
                            scores[label]=min(scores.get(label,float("inf")),d)
                        ranked=sorted(scores.items(),key=lambda x:x[1])
                        message=ranked[0][0] if ranked[0][1]<0.35 and ranked[1][1]-ranked[0][1]>0.035 else "Unknown"
                cv2.putText(frame,message,(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,0),2)
                cv2.imshow("ISL Connect motion lab - Q to quit",frame)
                key=cv2.waitKey(1)&255
                if key==ord("q"):
                    break
                if key==32 and args.mode=="collect" and point is not None and not recording:
                    frames.clear()
                    recording=True
                    last=0.0
    finally:
        cam.release()
        cv2.destroyAllWindows()

if __name__=="__main__":
    main()
