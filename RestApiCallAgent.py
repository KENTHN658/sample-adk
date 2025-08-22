# RestApiCallAgent_fixed.py
import os
import json
import time
import uuid
import datetime
import requests

PROJECT_NUM = "205937060612"         
PROJECT_ID  = "chromatic-timer-468017-m4"
LOCATION    = "us-central1"
ENGINE_ID   = "3775415066527006720"

BASE = f"https://{LOCATION}-aiplatform.googleapis.com/v1beta1"
ENGINE_BASE = f"{BASE}/projects/{PROJECT_NUM}/locations/{LOCATION}/reasoningEngines/{ENGINE_ID}"

def access_token():
    return os.popen("gcloud auth print-access-token").read().strip()

H = lambda: {
    "Authorization": f"Bearer {access_token()}",
    "Content-Type": "application/json; charset=utf-8",
}

def poll_operation(op_name: str, timeout_s=120):
    """Poll LRO until done; return op['response']."""
    url = f"{BASE}/{op_name}"
    t0 = time.time()
    while True:
        r = requests.get(url, headers=H(), timeout=30)
        r.raise_for_status()
        op = r.json()
        if op.get("done"):
            if "error" in op:
                raise RuntimeError(f"LRO failed: {op['error']}")
            return op.get("response") or op.get("result") or {}
        if time.time() - t0 > timeout_s:
            raise TimeoutError("LRO polling timed out")
        time.sleep(1)

def create_session(user_id: str) -> str:
    """Return full session resource name."""
    url = f"{ENGINE_BASE}/sessions"
    body = {"userId": user_id}
    r = requests.post(url, headers=H(), data=json.dumps(body), timeout=60)
    r.raise_for_status()
    op_name = r.json()["name"]  # longrunning operation name
    resp = poll_operation(op_name)
    session_name = resp["name"]  # projects/.../sessions/<id>
    return session_name

def list_events(session_name: str, page_size=200):
    url = f"{BASE}/{session_name}/events?pageSize={page_size}"
    r = requests.get(url, headers=H(), timeout=60)
    r.raise_for_status()
    return r.json().get("events", [])

def append_user_text(session_name: str, text: str):
    url = f"{BASE}/{session_name}:appendEvent"
    event = {
        "author": "user",
        "invocationId": str(uuid.uuid4()),
        "timestamp": datetime.datetime.now().astimezone().isoformat(),
        "content": {"parts": [{"text": text}]},
    }
    r = requests.post(url, headers=H(), data=json.dumps(event), timeout=120)
    r.raise_for_status()
    return r

def event_order_key(e: dict) -> str:
    return e.get("createTime") or e.get("eventId") or e.get("timestamp") or ""

def pull_agent_reply(session_name: str, after_key: str, wait_s=90, interval=1.0):
    """Poll events until an agent reply (author != 'user') appears."""
    deadline = time.time() + wait_s
    last_key = after_key
    while time.time() < deadline:
        events = list_events(session_name)
        new_events = [e for e in events if event_order_key(e) > last_key]
        agent_events = [e for e in new_events if e.get("author") != "user"]
        # ใช้ turnComplete ถ้ามี
        done_events = [e for e in agent_events
                       if e.get("eventMetadata", {}).get("turnComplete") is True] or agent_events
        if done_events:
            last = done_events[-1]
            parts = (last.get("content") or {}).get("parts", [])
            texts = [p.get("text") for p in parts if isinstance(p, dict) and "text" in p]
            return "\n".join([t for t in texts if t]) or "(no text in parts)"
        time.sleep(interval)
    return None

if __name__ == "__main__":
    USER_ID = "KENKEN"
    QUERY = "สรุปรายได้เฉลี่ยลูกค้า 90 วันหลังซื้อครั้งแรกให้หน่อย"

    # 1) Create session (ได้ชื่อเต็มกลับมา)
    session_name = create_session(USER_ID)
    print("SESSION:", session_name)
    # ตัวอย่าง: projects/205937060612/locations/us-central1/reasoningEngines/3775415066527006720/sessions/5768572911719809024

    # 2) snapshot events ก่อนส่งข้อความ
    before = list_events(session_name)
    last_seen_key = max(map(event_order_key, before), default="")

    # 3) append user message
    r = append_user_text(session_name, QUERY)
    print("appendEvent status:", r.status_code, r.text or "(empty)")

    # 4) poll จนได้คำตอบ
    reply = pull_agent_reply(session_name, last_seen_key, wait_s=120)
    if reply:
        print("\nAgent:", reply)
    else:
        print("ยังไม่พบคำตอบของเอเจนต์ในเวลาที่กำหนด (ลองเพิ่ม timeout หรือเช็ก Cloud Logging)")
