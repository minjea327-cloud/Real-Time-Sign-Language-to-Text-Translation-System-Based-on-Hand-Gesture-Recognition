import cv2        # 웹캠 화면 읽기 및 표시
import time        # 동작 유지 시간 계산
import joblib        # 저장해 둔 학습 모델 불러오기
import requests    # Mobius 서버로 데이터 전송(HTTP 통신)
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe.tasks.python.vision.core.image import Image, ImageFormat

# ========= Mobius 설정 (본인 Mobius 서버 IP 확인) =========
MOBIUS_URL = "http://192.168.0.13:7579/Mobius/AIOTS_Test/gesture"    # 데이터를 보낼 서버 주소
HEADERS = {
    "Accept": "application/json",                # 응답을 JSON 형식으로 받기
    "X-M2M-RI": "ri-sign",                        # 요청 구분용 이름(ID)
    "X-M2M-Origin": "SAIOTS_Test",                # 데이터를 보내는 기기 이름
    "Content-Type": "application/vnd.onem2m-res+json; ty=4",  # JSON으로 새 데이터(ty=4) 저장
}

LABELS = {0: "Hello", 1: "ThankYou", 2: "Help"}        # 숫자 결과를 수어 이름으로 변환하는 표
HOLD_TIME = 1.5  # 동작 유지 시간(초) - 잠깐 스친 오인식은 무시

# ========= 모델 로드 =========
model = joblib.load("sign_model.pkl")        # 학습해 둔 수어 분류 모델(KNN) 불러오기

# 양손의 관절(랜드마크)을 찾는 MediaPipe 설정
base_options = python.BaseOptions(model_asset_path="hand_landmarker.task")
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2,                # 최대 양손(2개) 인식
    min_hand_detection_confidence=0.5, # 손 인식 최소 기준(50%)
)
detector = vision.HandLandmarker.create_from_options(options)

# 인식한 수어 단어를 Mobius 서버로 보내는 함수
def send_to_mobius(label_str):
    payload = {"m2m:cin": {"con": label_str}}    # oneM2M 형식에 맞춰 보낼 데이터 포장
    try:
        # 서버에 데이터 전송 (3초 안에 답 없으면 중단)
        res = requests.post(MOBIUS_URL, headers=HEADERS, json=payload, timeout=3)
        print(f"[MOBIUS] Sent '{label_str}' -> HTTP {res.status_code}")
    except Exception as e:
        print(f"[MOBIUS-ERROR] {e}") # 연결 실패 등 오류 발생 시 멈추지 않고 출력만 함

cap = cv2.VideoCapture(0) # 기본 웹캠 열기
last_label = None        # 직전에 인식된 수어
start_time = 0            # 같은 동작을 시작한 시각
sent = False            # 현재 동작을 이미 서버에 보냈는지 여부

# 웹캠이 열려 있는 동안 계속 반복
while cap.isOpened():
    ret, frame = cap.read()        # 카메라에서 한 장면(프레임) 가져오기
    if not ret:                # 실패하면 종료
        break
        
    # 화면을 거울처럼 좌우 반전 후, MediaPipe용 색상(RGB)으로 변환
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = Image(image_format=ImageFormat.SRGB, data=rgb)
    result = detector.detect(mp_image) # 화면에서 손 관절 위치 찾기

    if result.hand_landmarks: # 손이 보이면 실행
        h, w, _ = frame.shape
        coords = []        # 손 좌표를 한 줄로 모을 리스트

        # 최대 2개의 손에서 관절 좌표(x, y, z) 추출 및 화면에 초록 점 찍기
        for hand_lms in result.hand_landmarks[:2]:
            for lm in hand_lms:
                coords.extend([lm.x, lm.y, lm.z])
                cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)

        # 한 손만 보이면 나머지 한 손 자리(63개)를 0으로 채워 총 126개 맞추기
        if len(coords) == 63:
            coords.extend([0.0] * 63)

        # 좌표로 수어 예측 후 숫자를 글자 이름으로 변환 (없으면 "Unknown")
        pred = model.predict([coords])[0]
        label_str = LABELS.get(pred, "Unknown")

        # 웹캠 화면 왼쪽 위에 인식된 수어 이름 표시
        cv2.putText(frame, f"Sign: {label_str}", (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)

        # 1.5초 동안 같은 동작을 유지했을 때 한 번만 전송
        if label_str == last_label:
            if not sent and (time.time() - start_time >= HOLD_TIME):
                send_to_mobius(label_str)
                sent = True # 같은 동작이 계속 전송되지 않도록 잠금
        else:
            # 다른 동작으로 바뀌면 시간 다시 측정하고 전송 잠금 해제
            last_label = label_str
            start_time = time.time()
            sent = False
    else:
        # 손이 안 보이면 상태 초기화
        last_label = None
        sent = False

    cv2.imshow("Sign Recognition", frame) # 화면 창 띄우기
    if cv2.waitKey(1) & 0xFF == ord('q'): # 'q' 키를 누르면 종료
        break
        
# 사용 끝난 웹캠과 창 정리
cap.release()
cv2.destroyAllWindows()
