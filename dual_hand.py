"""Experimental independent two-hand shape recognition, not ISL translation."""
import argparse
import json
from collections import Counter, deque
from pathlib import Path
from static_sign import features, predict

def stable(history):
    if len(history) < 5 or history[-1] is None:
        return "Unknown"
    label, count = Counter(history).most_common(1)[0]
    return label if label is not None and count >= 5 and label == history[-1] else "Unknown"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=Path("local_samples.json"))
    args = p.parse_args()
    samples = json.loads(args.data.read_text(encoding="utf-8"))
    for sample in samples:
        features(sample["points"])
    if len({s["label"] for s in samples}) < 2:
        p.error("Collect at least two labels with sign_lab.py")
    import cv2
    import mediapipe as mp
    history = {side: deque(maxlen=7) for side in ("Left", "Right")}
    camera = cv2.VideoCapture(0)
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        with mp.solutions.hands.Hands(max_num_hands=2, min_detection_confidence=0.7, min_tracking_confidence=0.6) as hands:
            while True:
                ok, frame = camera.read()
                if not ok:
                    break
                result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                seen = set()
                for hand, handedness in zip(result.multi_hand_landmarks or [], result.multi_handedness or []):
                    # MediaPipe assumes mirrored input; our capture is unmirrored.
                    side = "Left" if handedness.classification[0].label == "Right" else "Right"
                    if side in seen:
                        history[side].clear()
                        continue
                    seen.add(side)
                    points = [[v.x, v.y, v.z] for v in hand.landmark]
                    history[side].append(predict(points, samples))
                    mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp.solutions.hands.HAND_CONNECTIONS)
                for i, side in enumerate(("Left", "Right")):
                    if side not in seen:
                        history[side].clear()
                    label = stable(history[side]) if side in seen else "Not detected"
                    cv2.putText(frame, f"{side}: {label}", (10, 30 + 30*i), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0,255,0), 2)
                cv2.imshow("ISL Connect - experimental shapes - Q to quit", frame)
                if cv2.waitKey(1) & 255 == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
