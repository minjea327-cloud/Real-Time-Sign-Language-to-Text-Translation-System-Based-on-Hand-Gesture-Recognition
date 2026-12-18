import cv2 # 웹캠 제어, 이미지 처리, 화면 출력을 위한 OpenCV 라이브러리
import csv # 추출한 손 좌표 데이터를 CSV 파일로 저장하기 위한 모듈
from mediapipe.tasks import python # MediaPipe Tasks 기본 옵션 설정용
from mediapipe.tasks.python import vision # HandLandmarker 등 비전 작업 모듈
from mediapipe.tasks.python.vision.core.image import Image, ImageFormat # MediaPipe 전용 이미지 객체 및 포맷

# HandLandmarker 설정 (양손 인식)
base_options = python.BaseOptions(model_asset_path="hand_landmarker.task") # 사전 학습된 손 랜드마크 모델 파일 경로
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2, # 최대 2개(양손)까지 동시 인식
    min_hand_detection_confidence=0.5, # 손 검출 최소 신뢰도 임계값 (50%)
)
detector = vision.HandLandmarker.create_from_options(options) # 설정을 반영해 탐지기 생성

# 2. 웹캠 연결 및 안내 문구 출력
cap = cv2.VideoCapture(0) # 시스템 기본 웹캠(인덱스 0) 열기
print("수어 동작을 취한 뒤 숫자 키(0: Hello, 1: ThankYou, 2: Help)를 누르세요. 종료: q")

# 3. CSV 파일 열기 ('a': 기존 내용 뒤에 추가 저장, newline="": 빈 줄 삽입 방지)
with open("sign_data.csv", "a", newline="") as f:
    writer = csv.writer(f)
    # 웹캠이 열려 있는 동안 프레임 단위로 반복 처리
    while cap.isOpened():
        ret, frame = cap.read() # 카메라에서 한 프레임 읽기 (성공 여부, 이미지 배열)
        if not ret: # 프레임을 제대로 읽지 못하면 루프 종료
            break
        # 4. 이미지 전처리 및 손 랜드마크 추론
        frame = cv2.flip(frame, 1) # 좌우 반전 (거울처럼 보이도록 처리)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB) # OpenCV(BGR) 색 공간을 MediaPipe용(RGB)으로 변환
        mp_image = Image(image_format=ImageFormat.SRGB, data=rgb) # MediaPipe 입력 이미지 객체로 래핑
        result = detector.detect(mp_image) # 현재 프레임에서 손 랜드마크 검출 수행

        # 5. 검출된 손 좌표 수집 및 화면 시각화
        coords = [] # 현재 프레임의 좌표값을 일렬로 담을 리스트 (최대 126개)
        if result.hand_landmarks: # 손이 1개 이상 인식된 경우
            h, w, _ = frame.shape # 정규화 좌표를 픽셀 좌표로 바꾸기 위해 화면 높이(h), 너비(w) 추출
            
            # 최대 2개의 손만 순회 (한 손당 21개 관절 * x, y, z 3축 = 63개 값)
            for hand_lms in result.hand_landmarks[:2]:
                for lm in hand_lms:
                    coords.extend([lm.x, lm.y, lm.z]) # 정규화된 3D 좌표(x, y, z) 추가
                    # 추출된 랜드마크 위치에 반지름 4px의 채워진(-1) 초록색 점 표시
                    cv2.circle(frame, (int(lm.x * w), int(lm.y * h)), 4, (0, 255, 0), -1)
                    
            # 한 손만 보일 때는 나머지 63개 좌표를 0으로 채움
            if len(coords) == 63:
                coords.extend([0.0] * 63)

        # 6. 화면 출력 및 키 입력 대기
        cv2.imshow("Collect Sign Data", frame) # 결과 프레임 창에 표시
        key = cv2.waitKey(1) & 0xFF # 1ms 동안 키 입력 대기 (하위 8비트 마스크로 OS 간 키 코드 호환성 유지)

        # 숫자 키(0, 1, 2)가 눌렸고 양손 분량 좌표(126개)가 모두 준비되었을 때 저장
        if key in [ord('0'), ord('1'), ord('2')] and len(coords) == 126:
            label = int(chr(key)) # 입력된 키의 ASCII 코드를 문자 -> 정수 라벨로 변환
            writer.writerow(coords + [label]) # 좌표 126개 + 마지막 열 라벨 1개 (총 127개 열) 기록
            print(f"Saved label: {label}")
        elif key == ord('q'): # 'q' 키를 누르면 수집 루프 종료
            break

# 7. 사용이 끝난 웹캠과 창 자원 해제
cap.release()
cv2.destroyAllWindows()
