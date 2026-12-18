# -*- coding: utf-8 -*-
import json
import requests
import paho.mqtt.client as mqtt
from mcpi.minecraft import Minecraft
from mcpi.connection import RequestError

# ========= Mobius / MQTT 설정 =========
MOBIUS_HOST = "192.168.0.13"
HTTP_PORT   = 7579
CSE_BASE    = "Mobius"
CSE_ID      = "Mobius2"

MQTT_HOST   = "192.168.0.13"
MQTT_PORT   = 1883

AE_NAME     = "AIOTS_Test"
AE_ID       = f"S{AE_NAME}"
CLIENT_ID   = "sign_detection"

CNT_NAME    = "gesture"
SUB_RN      = "sub_sign"

mc = Minecraft.create()

# ========= 수어 → 표식 블록 & 자막 매핑 =========
SIGN_MAP = {
    "Hello":    ((41, 0), "Hello (안녕하세요)"),      # 금 블록
    "ThankYou": ((57, 0), "Thank You (감사합니다)"),  # 다이아몬드 블록
    "Help":     ((152, 0), "Help! (도와주세요!)"),    # 레드스톤 블록
}
DEFAULT_BLOCK = (35, 0)
DX, DY, DZ = 0, +2, 0

def _get_player_pos():
    try:
        return mc.player.getTilePos()
    except Exception:
        pass
    ids_csv = mc.conn.sendReceive(b"world.getPlayerIds")
    ids = [int(x) for x in ids_csv.split(b",") if x]
    if not ids:
        raise RequestError(b"no players online")
    return mc.entity.getTilePos(ids[0])

def display_sign_in_mc(label: str):
    (bid, data), message = SIGN_MAP.get(label, (DEFAULT_BLOCK, label))
    p = _get_player_pos()
    X, Y, Z = p.x + DX, p.y + DY, p.z + DZ
    try:
        mc.setBlock(X, Y, Z, bid, data)
        mc.postToChat(f"[Sign] {message}")
    except Exception as e:
        print(f"[MC-ERROR] {e}")

def ensure_subscription():
    url = f"http://{MOBIUS_HOST}:{HTTP_PORT}/{CSE_BASE}/{AE_NAME}/{CNT_NAME}"
    headers = {
        "Accept": "application/json",
        "X-M2M-RI": "ri-sub",
        "X-M2M-Origin": AE_ID,
        "Content-Type": "application/vnd.onem2m-res+json; ty=23",
    }
    payload = {
        "m2m:sub": {
            "rn": SUB_RN,
            "enc": {"net": [3]},
            "nu": [f"mqtt://{MQTT_HOST}/{AE_ID}?ct=json"],
            "exc": 0,
        }
    }
    res = requests.post(url, headers=headers, json=payload, timeout=5)
    if res.status_code == 201:
        print("[SUB] created")
    elif res.status_code == 409:
        print("[SUB] already exists -> OK")
    else:
        print(f"[SUB-ERROR] {res.status_code} {res.text}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        cin = payload["pc"]["m2m:sgn"]["nev"]["rep"]["m2m:cin"]
        label = str(cin["con"]).strip()
        print(f"[NOTI] Sign = {label}")
        if label:
            display_sign_in_mc(label)
    except Exception as e:
        print("[PARSE-ERROR]", e)

if __name__ == "__main__":
    ensure_subscription()

    client = mqtt.Client(client_id=CLIENT_ID, clean_session=True)
    client.on_message = on_message
    client.connect(MQTT_HOST, MQTT_PORT, 60)

    topic = f"/oneM2M/req/{CSE_ID}/{AE_ID}/json"
    client.subscribe(topic, qos=0)
    print(f"[MQTT] Subscribed : {topic}")

    client.loop_forever()