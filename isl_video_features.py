"""Offline extraction for verified, licensed local clips only."""
import math
import numpy as np
from isl_features import encode
from isl_clip_integrity import verify_clip
from model_integrity import verified_model

def landmarks(result):
    output = np.full((75, 3), np.nan, dtype=np.float32)
    for start, count, points in ((0, 33, result.pose_landmarks),
                                 (33, 21, result.left_hand_landmarks),
                                 (54, 21, result.right_hand_landmarks)):
        if len(points) == count:
            for i, point in enumerate(points):
                if count == 33 and getattr(point, "visibility", 1) < 0.5:
                    continue
                output[start+i] = [point.x, point.y, point.z]
    return output

def extract(root, record, model_path):
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision
    path = verify_clip(root, record)
    options = vision.HolisticLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=verified_model(model_path, "holistic")),
        running_mode=vision.RunningMode.VIDEO)
    cap = cv2.VideoCapture(str(path))
    frames = []
    try:
        if not cap.isOpened():
            raise ValueError("Cannot open clip")
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not math.isfinite(fps) or not 1 <= fps <= 120:
            raise ValueError("Invalid video frame rate")
        with vision.HolisticLandmarker.create_from_options(options) as model:
            for i in range(1801):
                ok, frame = cap.read()
                if not ok:
                    break
                if i == 1800 or i/fps > 60 or frame.shape[0]*frame.shape[1] > 3840*2160:
                    raise ValueError("Clip exceeds processing limits")
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                result = model.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), round(i*1000/fps))
                frames.append(landmarks(result))
        return encode(frames)
    finally:
        cap.release()
