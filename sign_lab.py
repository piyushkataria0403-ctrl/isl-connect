from model_integrity import verified_model
"""Local experimental one-hand capture and recognition. Not validated ISL."""
import argparse
import json
from pathlib import Path
from static_sign import features, predict

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["collect", "recognize"])
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--label")
    p.add_argument("--model", type=Path, default=Path("models/hand_landmarker.task"))
    args = p.parse_args()
    if args.mode == "collect" and not (args.label or "").strip():
        p.error("collect requires --label")
    samples = json.loads(args.data.read_text(encoding="utf-8")) if args.data.exists() else []
    for sample in samples:
        features(sample["points"])
    if args.mode == "recognize" and len({s["label"] for s in samples}) < 2:
        p.error("Collect at least two distinct labels first")
    import cv2
    import mediapipe as mp
    import time
    from mediapipe.tasks.python import BaseOptions, vision
    from tasks_hand_preview import CONNECTIONS
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        options = vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_buffer=verified_model(args.model, "hand")), running_mode=vision.RunningMode.VIDEO, num_hands=2)
        previous = -1
        with vision.HandLandmarker.create_from_options(options) as hands:
            while True:
                ok, frame = camera.read()
                if not ok:
                    break
                stamp = max(previous+1, time.monotonic_ns()//1000000)
                previous = stamp
                result = hands.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), stamp)
                detected = result.hand_landmarks
                points = None
                for hand in detected:
                    h,w = frame.shape[:2]
                    pts = [(int(v.x*w),int(v.y*h)) for v in hand]
                    for a,b in CONNECTIONS:
                        cv2.line(frame,pts[a],pts[b],(0,200,0),2)
                if len(detected) == 1:
                    points = [[v.x,v.y,v.z] for v in detected[0]]
                message = "Show exactly one hand"
                if points:
                    message = ("Space: capture " + args.label + " | " + str(len(samples))) if args.mode == "collect" else (predict(points,samples) or "Unknown")
                cv2.putText(frame,message,(10,30),cv2.FONT_HERSHEY_SIMPLEX,0.65,(0,255,0),2)
                cv2.imshow("Experimental hand shapes - Q to quit",frame)
                key = cv2.waitKey(1) & 255
                if key == ord("q"):
                    break
                if key == 32 and points and args.mode == "collect":
                    features(points)
                    samples.append({"label":args.label,"points":points})
                    args.data.parent.mkdir(parents=True,exist_ok=True)
                    temp = args.data.with_suffix(args.data.suffix+".tmp")
                    temp.write_text(json.dumps(samples),encoding="utf-8")
                    temp.replace(args.data)
    finally:
        camera.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
