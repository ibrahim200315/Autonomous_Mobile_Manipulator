import os
import time
import socket
import math
import cv2
import mediapipe as mp

MODEL_PATH = os.path.expanduser("~/hand_landmarker.task")
CAMERA_INDEX = 0   # change to 1 if the wrong camera opens

BaseOptions = mp.tasks.BaseOptions
HandLandmarker = mp.tasks.vision.HandLandmarker
HandLandmarkerOptions = mp.tasks.vision.HandLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

options = HandLandmarkerOptions(
    base_options=BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=RunningMode.VIDEO,
    num_hands=1,
)

cap = cv2.VideoCapture(CAMERA_INDEX)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
ROS_ADDRESS = ("127.0.0.1", 5005)
start = time.time()

with HandLandmarker.create_from_options(options) as landmarker:
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.flip(frame, 1)                       # mirror view
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp_ms = int((time.time() - start) * 1000)
        result = landmarker.detect_for_video(image, timestamp_ms)

        if result.hand_landmarks:
            hand = result.hand_landmarks[0]
            h, w, _ = frame.shape
            for p in hand:                               # draw the 21 points
                cv2.circle(frame, (int(p.x * w), int(p.y * h)), 4, (0, 255, 0), -1)
            tip = hand[8] 
            thumb = hand[4] 
            palm = hand[9]
            wrist = hand[0]                              # 8 = index fingertip
            print(f"x={tip.x:.2f}  y={tip.y:.2f}")
            pinch = math.hypot(thumb.x - tip.x, thumb.y - tip.y)
            print(f"pinch={pinch:.3f}")
            sock.sendto(f"{wrist.x:.3f},{wrist.y:.3f},{pinch:.3f}".encode(), ROS_ADDRESS)

        cv2.imshow("hand test", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

cap.release()
cv2.destroyAllWindows()
