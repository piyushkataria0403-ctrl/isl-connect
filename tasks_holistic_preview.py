from model_integrity import verified_model
"""Local holistic landmark preview, not ISL translation."""
import argparse
from pathlib import Path
import time
from tasks_hand_preview import CONNECTIONS

POSE = [(11,12),(11,13),(13,15),(12,14),(14,16),(11,23),(12,24),(23,24),(23,25),(25,27),(24,26),(26,28),(27,29),(28,30),(29,31),(30,32)]
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", type=Path, default=Path("models/holistic_landmarker.task"))
    args = p.parse_args()
    if not args.model.is_file():
        p.error("Missing holistic model")
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    options = vision.HolisticLandmarkerOptions(base_options=BaseOptions(model_asset_buffer=verified_model(args.model, "holistic")), running_mode=vision.RunningMode.VIDEO)
    cam = cv2.VideoCapture(0)
    previous = -1
    show_face = True
    try:
        if not cam.isOpened():
            raise RuntimeError("Camera unavailable")
        with vision.HolisticLandmarker.create_from_options(options) as model:
            while True:
                ok, frame = cam.read()
                if not ok:
                    break
                stamp = max(previous+1,time.monotonic_ns()//1000000)
                previous = stamp
                rgb = cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
                r = model.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),stamp)
                h,w = frame.shape[:2]
                groups = [("Pose",r.pose_landmarks,POSE),("Left hand",r.left_hand_landmarks,CONNECTIONS),("Right hand",r.right_hand_landmarks,CONNECTIONS),("Face",r.face_landmarks,[])]
                for i,(name,landmarks,edges) in enumerate(groups):
                    pts = [(int(v.x*w),int(v.y*h)) for v in landmarks]
                    if name != "Face" or show_face:
                        for a,b in edges:
                            if max(a,b)<len(pts):
                                cv2.line(frame,pts[a],pts[b],(0,200,0),2)
                        for pt in pts:
                            cv2.circle(frame,pt,1 if name=="Face" else 3,(0,255,255),-1)
                    cv2.putText(frame,f"{name}: {len(pts)}",(10,25+25*i),cv2.FONT_HERSHEY_SIMPLEX,0.6,(0,255,0),2)
                cv2.imshow("ISL Connect holistic Tasks - Q quit F face",frame)
                key = cv2.waitKey(1)&255
                if key == ord("q"):
                    break
                if key == ord("f"):
                    show_face = not show_face
    finally:
        cam.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
