import cv2
import csv
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision.core.image import Image, ImageFormat

# HandLandmarker 설정 (양손 인식)
base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2,
    min_hand_detection_confidence=0.5,
)
detector = vision.HandLandmarker.create_from_options(options)

cap = cv2.VideoCapture(0)
print("수어 동작을 취한 뒤 숫자 키(0: Hello, 1: ThankYou, 2: Help)를 누르세요. 종료: q")

with open("sign_data.csv", "a", newline="") as f:
    writer = csv.writer(f)
    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = Image(image_format=ImageFormat.SRGB, data=rgb)
        result = detector.detect(mp_image)

        coords = []
        if result.hand_landmarks:
            h, w, _ = frame.shape
            for hand_lms in result.hand_landmarks[:2]:
                for lm in hand_lms:
                    coords.extend([lm.x, lm.y, lm.z])
                    cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)
            # 한 손만 보일 때는 나머지 63개 좌표를 0으로 채움
            if len(coords) == 63:
                coords.extend([0.0] * 63)

        cv2.imshow("Collect Sign Data", frame)
        key = cv2.waitKey(1) & 0xFF

        if key in [ord('0'), ord('1'), ord('2')] and len(coords) == 126:
            label = int(chr(key))
            writer.writerow(coords + [label])
            print(f"Saved label: {label}")
        elif key == ord('q'):
            break

cap.release()
cv2.destroyAllWindows()