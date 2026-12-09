from model_integrity import verified_model
"""Experimental motion recognition using local landmark sequences, not ISL."""
import argparse
import json
from pathlib import Path
from collections import deque
import time

def main():
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    import numpy as np
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["collect", "recognize"])
    p.add_argument("--label")
    p.add_argument("--data", type=Path, default=Path("motion_samples.json"))
    p.add_argument("--model", type=Path, default=Path("models/holistic_landmarker.task"))
    args = p.parse_args()
    if not args.model.is_file():
        p.error("Missing holistic model")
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
        options = vision.HolisticLandmarkerOptions(base_options=BaseOptions(model_asset_buffer=verified_model(args.model, "holistic")), running_mode=vision.RunningMode.VIDEO)
        previous = -1
        with vision.HolisticLandmarker.create_from_options(options) as model:
            while True:
                ok, frame = cam.read()
                if not ok:
                    break
                stamp = max(previous + 1, time.monotonic_ns() // 1000000)
                previous = stamp
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                r = model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), stamp)
                hand = r.right_hand_landmarks
                pose = r.pose_landmarks
                now = time.monotonic()
                point = None
                if hand and len(pose) >= 13:
                    a,b = pose[11], pose[12]
                    scale = ((a.x-b.x)**2+(a.y-b.y)**2)**0.5
                    if scale > 0.03 and min(a.visibility,b.visibility)>0.5:
                        w = hand[0]
                        point = [(w.x-(a.x+b.x)/2)/scale,(w.y-(a.y+b.y)/2)/scale]
                    h, w = frame.shape[:2]
                    for v in hand:
                        cv2.circle(frame, (int(v.x*w), int(v.y*h)), 3, (0,255,255), -1)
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
