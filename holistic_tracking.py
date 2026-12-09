"""Holistic landmark preview. Local processing; no recording or ISL translation."""
import argparse

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    args = parser.parse_args()
    import cv2
    import mediapipe as mp
    holistic = mp.solutions.holistic
    drawing = mp.solutions.drawing_utils
    styles = mp.solutions.drawing_styles
    camera = cv2.VideoCapture(args.camera)
    show_face = True
    try:
        if not camera.isOpened():
            raise RuntimeError("Camera unavailable")
        with holistic.Holistic(model_complexity=1, refine_face_landmarks=False,
                               min_detection_confidence=0.6,
                               min_tracking_confidence=0.6) as model:
            while True:
                ok, frame = camera.read()
                if not ok:
                    break
                result = model.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                drawing.draw_landmarks(frame, result.pose_landmarks, holistic.POSE_CONNECTIONS,
                                       landmark_drawing_spec=styles.get_default_pose_landmarks_style())
                for hand in (result.left_hand_landmarks, result.right_hand_landmarks):
                    drawing.draw_landmarks(frame, hand, holistic.HAND_CONNECTIONS,
                                           styles.get_default_hand_landmarks_style(),
                                           styles.get_default_hand_connections_style())
                if show_face:
                    drawing.draw_landmarks(frame, result.face_landmarks, holistic.FACEMESH_CONTOURS,
                                           landmark_drawing_spec=None,
                                           connection_drawing_spec=styles.get_default_face_mesh_contours_style())
                groups = (("Pose", result.pose_landmarks), ("Face", result.face_landmarks),
                          ("Left hand", result.left_hand_landmarks), ("Right hand", result.right_hand_landmarks))
                cv2.rectangle(frame, (0,0), (min(frame.shape[1], 360), 140), (20,20,20), -1)
                for i, (name, landmarks) in enumerate(groups):
                    count = len(landmarks.landmark) if landmarks else 0
                    cv2.putText(frame, f"{name}: {count}", (10, 24+26*i),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0) if count else (180,180,180), 2)
                cv2.putText(frame, "Q: quit | F: toggle face overlay", (10,130),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255,255,255), 1)
                cv2.imshow("ISL Connect - holistic tracking preview", frame)
                key = cv2.waitKey(1) & 255
                if key == ord("q"):
                    break
                if key == ord("f"):
                    show_face = not show_face
    finally:
        camera.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
