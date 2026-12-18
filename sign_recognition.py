import cv2
import time
import joblib
import requests
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision.core.image import Image, ImageFormat

# ========= Mobius 설정 (본인 Mobius 서버 IP 확인) =========
MOBIUS_URL = "http://192.168.0.13:7579/Mobius/AIOTS_Test/gesture"
HEADERS = {
    "Accept": "application/json",
    "X-M2M-RI": "ri-sign",
    "X-M2M-Origin": "SAIOTS_Test",
    "Content-Type": "application/vnd.onem2m-res+json; ty=4",
}

LABELS = {0: "Hello", 1: "ThankYou", 2: "Help"}
HOLD_TIME = 1.5  # 동작 유지 시간(초)

# ========= 모델 로드 =========
model = joblib.load("sign_model.pkl")

base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2,
    min_hand_detection_confidence=0.5,
)
detector = vision.HandLandmarker.create_from_options(options)

def send_to_mobius(label_str):
    payload = {"m2m:cin": {"con": label_str}}
    try:
        res = requests.post(MOBIUS_URL, headers=HEADERS, json=payload, timeout=3)
        print(f"[MOBIUS] Sent '{label_str}' -> HTTP {res.status_code}")
    except Exception as e:
        print(f"[MOBIUS-ERROR] {e}")

cap = cv2.VideoCapture(0)
last_label = None
start_time = 0
sent = False

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = Image(image_format=ImageFormat.SRGB, data=rgb)
    result = detector.detect(mp_image)

    if result.hand_landmarks:
        h, w, _ = frame.shape
        coords = []
        for hand_lms in result.hand_landmarks[:2]:
            for lm in hand_lms:
                coords.extend([lm.x, lm.y, lm.z])
                cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)
        if len(coords) == 63:
            coords.extend([0.0] * 63)

        pred = model.predict([coords])[0]
        label_str = LABELS.get(pred, "Unknown")

        cv2.putText(frame, f"Sign: {label_str}", (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)

        if label_str == last_label:
            if not sent and (time.time() - start_time >= HOLD_TIME):
                send_to_mobius(label_str)
                sent = True
        else:
            last_label = label_str
            start_time = time.time()
            sent = False
    else:
        last_label = None
        sent = False

    cv2.imshow("Sign Recognition", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()