from model_integrity import verified_model
"""Experimental Tasks API migration preview; no recording or sign translation."""
import argparse
from pathlib import Path
import time

CONNECTIONS = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,6),(6,7),(7,8),
               (5,9),(9,10),(10,11),(11,12),(9,13),(13,14),(14,15),
               (15,16),(13,17),(0,17),(17,18),(18,19),(19,20)]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=Path("models/hand_landmarker.task"))
    args = parser.parse_args()
    if not args.model.is_file():
        parser.error("Missing hand landmarker model; obtain the official model first.")
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import vision, BaseOptions
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=verified_model(args.model, "hand")),
        running_mode=vision.RunningMode.VIDEO, num_hands=2,
        min_hand_detection_confidence=0.6, min_tracking_confidence=0.6)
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
                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                stamp = max(previous + 1, time.monotonic_ns() // 1000000)
                previous = stamp
                result = model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), stamp)
                h, w = frame.shape[:2]
                for hand in result.hand_landmarks:
                    points = [(int(p.x*w), int(p.y*h)) for p in hand]
                    for a,b in CONNECTIONS:
                        cv2.line(frame, points[a], points[b], (0,200,0), 2)
                    for point in points:
                        cv2.circle(frame, point, 4, (0,255,255), -1)
                cv2.putText(frame, f"Hands: {len(result.hand_landmarks)} | Q: quit", (10,30),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)
                cv2.imshow("ISL Connect - Tasks API preview", frame)
                if cv2.waitKey(1) & 255 == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
