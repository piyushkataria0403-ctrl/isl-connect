def start_camera():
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
                frame = cv2.flip(frame, 1)
                result = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                for landmarks in result.multi_hand_landmarks or []:
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame, landmarks, mp.solutions.hands.HAND_CONNECTIONS)
                cv2.imshow("ISL Connect - landmarks only (Q to quit)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
    finally:
        camera.release()
        cv2.destroyAllWindows()
