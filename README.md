# 손 제스처 인식 기반 실시간 수어 텍스트 번역 시스템
**Real-Time Sign Language-to-Text Translation System Based on Hand Gesture Recognition**

---

## 1. 개요

본 프로젝트는 물리 공간에서 사용자의 양손 수어 제스처를 실시간으로 인식하고, oneM2M 표준 IoT 플랫폼을 거쳐 가상 공간(디지털 트윈)에 자막으로 출력하는 AIoT 시스템이다.

라즈베리파이5 기반 AIoT 디바이스에서 MediaPipe와 경량 머신러닝(KNN) 모델로 수어를 분류하고, Mobius 서버 및 Mosquitto MQTT 브로커를 통해 PC로 데이터를 중계한 뒤, 마인크래프트(Minecraft) 채팅창에 번역된 텍스트를 실시간으로 시각화한다. 전체 시스템은 **AIoT 디바이스 계층 – IoT 플랫폼 계층 – 디지털 트윈 계층**의 3계층 구조로 구성된다.

```text
[AIoT 디바이스 (Raspberry Pi 5)] --(HTTP POST)--> [IoT 플랫폼 (Mobius & MQTT)] --(MQTT SUB)--> [수신 및 변환 모듈 (PC / Python)] --(mcpi)--> [디지털 트윈 (Minecraft)]
                                                              ↕
                                                      [리소스 브라우저]
```

---

## 2. 실험장비

| 구분 | 항목 | 세부 사양 및 구성 |
| :--- | :--- | :--- |
| **AIoT 디바이스** | 하드웨어 | Raspberry Pi 5, USB 웹캠 |
| | 소프트웨어 | Python 3.13, OpenCV, MediaPipe (HandLandmarker), scikit-learn, pandas, numpy, joblib, requests |
| **IoT 플랫폼** | 서버 및 도구 | Mobius 서버 (Port 7579), Mosquitto MQTT 브로커 (Port 1883), 리소스 브라우저 (Resource Browser) |
| **디지털 트윈 (PC)** | 하드웨어 / OS | Windows 11, Intel Core Ultra 5 125U, RAM 16GB |
| | 소프트웨어 | Minecraft Java Edition, Spigot Server, RaspberryJuice Plugin (Port 4711), Python (`paho-mqtt`, `mcpi`) |

---

## 3. 실험절차

1. **수어 데이터 수집 (Raspberry Pi 5)**
   - 웹캠 앞에서 3종 수어(`0: Hello`, `1: ThankYou`, `2: Help`) 제스처를 취하며 `1_collect_data.py`를 실행해 양손 랜드마크 좌표를 `sign_data.csv`에 저장한다.
2. **분류 모델 학습 (Raspberry Pi 5)**
   - `2_train_model.py`를 실행하여 `sign_data.csv` 데이터로 KNN 모델을 학습·평가하고, 학습된 모델을 `sign_model.pkl`로 저장한다.
3. **IoT 플랫폼 및 디지털 트윈 환경 구동 (PC)**
   - PC에서 Mobius 서버(`7579`), Mosquitto MQTT 브로커(`1883`), 리소스 브라우저를 실행한다.
   - RaspberryJuice 플러그인(`4711`)이 적용된 Spigot 서버를 실행하고 마인크래프트 클라이언트로 접속한다.
4. **수신 및 변환 모듈 실행 (PC)**
   - PC에서 제어 모듈을 실행하여 Mobius 구독을 생성하고 MQTT 알림 수신 대기 상태로 진입한다.
   ```bash
   python sign_minecraft.py
   ```
5. **실시간 수어 인식 및 연동 실험 (Raspberry Pi 5)**
   - `sign_recognition.py` 내 `MOBIUS 서버주소`를 호스트 PC의 IPv4 주소로 설정한 뒤 실행한다.
   ```bash
   python3 sign_recognition.py
   ```
   - 웹캠 앞에서 각 수어 제스처를 1.5초 이상 유지하며 Mobius 데이터 적재, 리소스 브라우저 표시, MQTT 수신 로그, 마인크래프트 채팅창 자막 출력을 순차적으로 검증한다.

---

## 4. 실험내용

### 1) 데이터셋 구성 및 모델 학습 평가
- MediaPipe `HandLandmarker`의 최대 인식 손 개수를 2개로 설정하여, 손 하나당 21개 관절의 3차원 좌표(x, y, z) 63개씩 **총 126개 특징 벡터**를 추출하였다. 한 손만 감지되는 경우 나머지 63개 좌표는 0으로 패딩하여 양손·한손 수어를 모두 일관된 입력 형식으로 처리하였다.
- 일상 의사소통 빈도가 높은 3종의 정적 수어(`Hello`, `ThankYou`, `Help`)로 데이터셋을 구축하고 KNN(`n_neighbors=5`) 분류 모델을 학습한 결과, 테스트 데이터 기준 **93.33%**의 분류 정확도를 달성하였다.

### 2) 오인식 및 중복 전송 방지 검증
- 수어 동작을 전환하는 과정에서 발생하는 순간적인 오분류를 막기 위해, 동일한 수어가 **1.5초 이상 연속 유지**될 때만 인식 결과를 확정하도록 구현하였다.
- 제스처를 유지하는 동안 동일 단어가 반복 전송되는 것을 방지하기 위해 중복 전송 차단 플래그를 적용하여, 제스처가 바뀌거나 손이 화면에서 사라지기 전까지 1회만 전송되도록 검증하였다.

### 3) 종단간(End-to-End) 실시간 연동 검증
- 라즈베리파이5에서 확정된 수어 텍스트는 HTTP POST 요청을 통해 Mobius 서버의 `AIOTS_Test/gesture` 컨테이너에 ContentInstance(`con`) 형태로 저장되며, 리소스 브라우저에서 최신 적재 내역을 실시간으로 확인하였다.
- 데이터 생성과 동시에 Mosquitto MQTT 브로커의 `/oneM2M/req/Mobius2/SAIOTS_Test/json` 토픽으로 알림이 발행되고, PC의 `sign_minecraft.py`가 JSON 페이로드에서 번역 단어를 추출해 `postToChat()`으로 마인크래프트 채팅창에 지연 없이 자막을 출력함을 확인하였다.

---

## 5. 코드설명

### 실행 코드 (`.py`)

| 파일명 | 실행 환경 | 주요 역할 및 구현 내용 |
| :--- | :--- | :--- |
| **`1_collect_data.py`** | Raspberry Pi 5 | 웹캠 영상을 실시간으로 입력받아 MediaPipe `HandLandmarker`로 양손 126개 랜드마크 좌표를 추출한다. 키보드 입력(`0`, `1`, `2`)에 따라 해당 수어 라벨과 좌표 벡터를 `sign_data.csv`에 누적 저장한다. |
| **`2_train_model.py`** | Raspberry Pi 5 | `sign_data.csv`를 불러와 학습·테스트 데이터로 분할한 뒤, `scikit-learn`의 `KNeighborsClassifier` 모델로 학습을 수행한다. 테스트 정확도를 출력하고 완료된 모델을 `joblib`으로 `sign_model.pkl`에 저장한다. |
| **`sign_recognition.py`** | Raspberry Pi 5 | `sign_model.pkl`을 로드해 실시간 웹캠 영상에서 수어를 예측한다. 1.5초 연속 유지 여부와 중복 전송 차단 플래그를 확인한 뒤, 확정된 수어 텍스트를 Mobius 서버(`AIOTS_Test/gesture`)로 HTTP POST 전송한다. |
| **`sign_minecraft.py`** | PC (Windows 11) | 실행 시 Mobius 컨테이너에 구독(Subscription)을 생성하고 MQTT 브로커(`/oneM2M/req/Mobius2/SAIOTS_Test/json`)에 연결한다. 수어 알림이 수신되면 JSON에서 `con` 값을 파싱하고 `mcpi`의 `postToChat()`을 호출해 마인크래프트 채팅창에 자막을 출력한다. |

---
유튜브 데모영상: https://youtu.be/XM4DlRkTPQI  
