from model_integrity import verified_model
"""Experimental shape recognition using existing local samples."""
import argparse
import json
from pathlib import Path
from collections import deque
import time
from static_sign import features, predict
from dual_hand import stable
from tasks_hand_preview import CONNECTIONS

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("local_samples.json"))
    p.add_argument("--model", type=Path, default=Path("models/hand_landmarker.task"))
    args = p.parse_args()
    samples = json.loads(args.data.read_text(encoding="utf-8"))
    for sample in samples:
        features(sample["points"])
    if len({s["label"] for s in samples}) < 2:
        p.error("At least two sample classes required")
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=verified_model(args.model, "hand")),
        running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.6, min_tracking_confidence=0.6)
    history = {s: deque(maxlen=7) for s in ("Left", "Right")}
    camera = cv2.VideoCapture(0)
    previous = -1
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        with vision.HandLandmarker.create_from_options(options) as model:
            while True:
                ok, frame = camera.read()
                if not ok:
                    break
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                stamp = max(previous+1, time.monotonic_ns()//1000000)
                previous = stamp
                result = model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), stamp)
                h,w = frame.shape[:2]
                seen = set()
                for hand, categories in zip(result.hand_landmarks, result.handedness):
                    if not categories:
                        continue
                    raw = categories[0].category_name
                    if raw not in ("Left","Right"):
                        continue
                    # Candidate convention matching legacy unmirrored capture; verify live.
                    side = "Left" if raw == "Right" else "Right"
                    if side in seen:
                        history[side].clear()
                        continue
                    seen.add(side)
                    history[side].append(predict([[v.x,v.y,v.z] for v in hand],samples))
                    pts = [(int(v.x*w),int(v.y*h)) for v in hand]
                    for a,b in CONNECTIONS:
                        cv2.line(frame,pts[a],pts[b],(0,200,0),2)
                    for pt in pts:
                        cv2.circle(frame,pt,4,(0,255,255),-1)
                for i,side in enumerate(history):
                    if side not in seen:
                        history[side].clear()
                    label = stable(history[side]) if side in seen else "Not detected"
                    cv2.putText(frame,f"{side}: {label}",(10,30+30*i),cv2.FONT_HERSHEY_SIMPLEX,0.65,(0,255,0),2)
                cv2.imshow("ISL Connect - Tasks shape preview - Q to quit",frame)
                if cv2.waitKey(1)&255 == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
