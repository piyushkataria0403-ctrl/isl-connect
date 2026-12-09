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
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        with mp.solutions.hands.Hands(max_num_hands=2, min_detection_confidence=0.7) as hands:
            while True:
                ok, frame = camera.read()
                if not ok:
                    break
                result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                detected = result.multi_hand_landmarks or []
                points = None
                for hand in detected:
                    mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
                if len(detected) == 1:
                    points = [[v.x,v.y,v.z] for v in detected[0].landmark]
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
