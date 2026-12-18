# -*- coding: utf-8 -*-
import json                    # 받은 메시지(JSON)를 파이썬 딕셔너리로 변환
import requests                # Mobius 서버에 HTTP 요청 보내기
import paho.mqtt.client as mqtt  # MQTT 통신(실시간 알림 받기) 라이브러리
from mcpi.minecraft import Minecraft # 마인크래프트 제어 라이브러리
from mcpi.connection import RequestError # 마인크래프트 요청 오류 처리용

# ========= Mobius / MQTT 설정 =========
MOBIUS_HOST = "192.168.0.13" # Mobius 서버 IP 주소
HTTP_PORT   = 7579         # Mobius HTTP 포트
CSE_BASE    = "Mobius"        # Mobius 기본 경로 이름
CSE_ID      = "Mobius2"         # Mobius 서버 고유 ID

MQTT_HOST   = "192.168.0.13"        # MQTT 브로커 IP 주소
MQTT_PORT   = 1883                    # MQTT 포트

AE_NAME     = "AIOTS_Test"        # 프로젝트(AE) 이름
AE_ID       = f"S{AE_NAME}"        # 요청자/기기 ID (SAIOTS_Test)
CLIENT_ID   = "sign_detection"    # MQTT 클라이언트 이름

CNT_NAME    = "gesture"        # 수어 데이터가 저장되는 컨테이너 이름
SUB_RN      = "sub_sign"        # 등록할 구독(알림) 이름

mc = Minecraft.create()            # 실행 중인 마인크래프트 게임과 연결

# ========= 수어 → 표식 블록 & 자막 매핑 =========
SIGN_MAP = {
    "Hello":    ((41, 0), "Hello (안녕하세요)"),      # 금 블록
    "ThankYou": ((57, 0), "Thank You (감사합니다)"),  # 다이아몬드 블록
    "Help":     ((152, 0), "Help! (도와주세요!)"),    # 레드스톤 블록
}
DEFAULT_BLOCK = (35, 0) # 목록에 없는 수어일 때 쓸 기본 블록 (흰 양털)
DX, DY, DZ = 0, +2, 0 # 플레이어 위치 기준 블록 생성 오프셋 (머리 위 2칸)

# 현재 플레이어의 블록 좌표(x, y, z)를 가져오는 함수
def _get_player_pos():
    try:
        return mc.player.getTilePos() # 내 캐릭터 위치 바로 가져오기
    except Exception:
        pass
        
    # 기본 조회가 실패하면 접속 중인 플레이어 목록에서 첫 번째 플레이어 위치 조회
    ids_csv = mc.conn.sendReceive(b"world.getPlayerIds")
    ids = [int(x) for x in ids_csv.split(b",") if x]
    if not ids:        # 접속한 플레이어가 없으면 오류 발생
        raise RequestError(b"no players online")
    return mc.entity.getTilePos(ids[0])

# 받은 수어에 맞춰 마인크래프트에 블록 설치 및 채팅 출력
def display_sign_in_mc(label: str):
    # 매핑표에서 블록과 문구 찾기 (없으면 기본 블록과 원래 글자 사용)
    (bid, data), message = SIGN_MAP.get(label, (DEFAULT_BLOCK, label))
    p = _get_player_pos()
    X, Y, Z = p.x + DX, p.y + DY, p.z + DZ # 플레이어 머리 위 좌표 계산
    try:
        mc.setBlock(X, Y, Z, bid, data) # 해당 위치에 블록 설치
        mc.postToChat(f"[Sign] {message}") # 채팅창에 자막 출력
    except Exception as e:
        print(f"[MC-ERROR] {e}")        # 게임 연동 실패 시 오류만 출력

# Mobius에 "새 수어 데이터가 오면 MQTT로 알려달라"고 등록하는 함수
def ensure_subscription():
    url = f"http://{MOBIUS_HOST}:{HTTP_PORT}/{CSE_BASE}/{AE_NAME}/{CNT_NAME}"
    headers = {
        "Accept": "application/json",
        "X-M2M-RI": "ri-sub",        # 요청 구분용 ID
        "X-M2M-Origin": AE_ID,        # 요청 보내는 주체 ID
        "Content-Type": "application/vnd.onem2m-res+json; ty=23",    # 구독(ty=23) 생성 형식
    }
    payload = {
        "m2m:sub": {
            "rn": SUB_RN,        # 구독 이름
            "enc": {"net": [3]},        # 새 데이터(자식 리소스)가 생길 때만 알림
            "nu": [f"mqtt://{MQTT_HOST}/{AE_ID}?ct=json"], # 알림 받을 MQTT 주소 (JSON 형식)
            "exc": 0,            # 알림 횟수 제한 없음
        }
    }
    res = requests.post(url, headers=headers, json=payload, timeout=5)
    if res.status_code == 201:
        print("[SUB] created")  # 새로 구독 등록 성공
    elif res.status_code == 409:
        print("[SUB] already exists -> OK")  # 이미 등록되어 있음 (정상)
    else:
        print(f"[SUB-ERROR] {res.status_code} {res.text}")  # 기타 오류

# MQTT 알림 메시지가 도착할 때마다 자동 실행되는 함수
def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode()) # 받은 데이터(bytes)를 JSON으로 해석
        cin = payload["pc"]["m2m:sgn"]["nev"]["rep"]["m2m:cin"] # oneM2M 알림 안의 실제 데이터 위치
        label = str(cin["con"]).strip()        # 수어 단어만 꺼내고 양쪽 공백 제거
        print(f"[NOTI] Sign = {label}")
        if label:
            display_sign_in_mc(label)        # 마인크래프트에 블록과 자막 표시
    except Exception as e:
        print("[PARSE-ERROR]", e)        # 메시지 형식이 다르면 오류만 출력

# 프로그램 시작점
if __name__ == "__main__":
    ensure_subscription()  # 1) Mobius에 구독 등록 확인

    # 2) MQTT 클라이언트 생성 및 서버 연결
    client = mqtt.Client(client_id=CLIENT_ID, clean_session=True)
    client.on_message = on_message        # 메시지 수신 시 실행할 함수 연결
    client.connect(MQTT_HOST, MQTT_PORT, 60)        # 브로커 연결 (연결 유지 시간 60초)

    # 3) 알림이 올 토픽(채널) 구독 시작
    topic = f"/oneM2M/req/{CSE_ID}/{AE_ID}/json"
    client.subscribe(topic, qos=0)        # qos=0: 확인 응답 없이 빠르게 최대 1회 수신
    print(f"[MQTT] Subscribed : {topic}")

    client.loop_forever()    # 4) 프로그램을 끄지 않고 계속 대기하며 메시지 수신
