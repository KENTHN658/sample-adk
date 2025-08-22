# simple_agent_chat_remote.py
import asyncio
import vertexai
from vertexai import agent_engines
from google.adk.sessions import VertexAiSessionService

# ---------- ตั้งค่าของคุณ ----------
PROJECT_ID = "chromatic-timer-468017-m4"
LOCATION = "us-central1"
REASONING_ENGINE_ID = "3775415066527006720"  # TEST101
USER_ID = "KENKEN"
# -----------------------------------

def to_app_name(resource_id: str, project_id: str, location: str) -> str:
    return resource_id if resource_id.startswith("projects/") \
        else f"projects/{project_id}/locations/{location}/reasoningEngines/{resource_id}"

APP_NAME = to_app_name(REASONING_ENGINE_ID, PROJECT_ID, LOCATION)

async def main():
    # ถ้าไม่ใช้ gcloud auth: export GOOGLE_APPLICATION_CREDENTIALS=/path/to/sa.json
    vertexai.init(project=PROJECT_ID, location=LOCATION)
    session_svc = VertexAiSessionService(PROJECT_ID, LOCATION)
    session = await session_svc.create_session(app_name=APP_NAME, user_id=USER_ID)

    print(f"Connected to: {APP_NAME}")
    print("พิมพ์ข้อความเพื่อคุยกับเอเจนต์ — พิมพ์ 'Quit' เพื่อออก")

    agent = agent_engines.get(APP_NAME)
    try:
        while True:
            try:
                msg = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nExiting...")
                break

            if msg.lower() in {"quit", "quite", "exit"}:
                break
            if not msg:
                continue

            try:
                # สตรีมคำตอบแบบเรียลไทม์
                print("Agent:", end=" ", flush=True)
                first_token = True
                for event in agent.stream_query(
                    user_id=USER_ID,
                    session_id=session.id,
                    message=msg,
                ):
                    if "content" in event and "parts" in event["content"]:
                        for part in event["content"]["parts"]:
                            if "text" in part:
                                if first_token:
                                    first_token = False
                                print(part["text"], end="", flush=True)
                print()  # ตัดบรรทัดหลังจบคำตอบ
            except Exception as e:
                print(f"\n[Error] {e}")
    finally:
        # ลบ session เสมอ เพื่อไม่ค้างในระบบ
        try:
            await session_svc.delete_session(
                app_name=APP_NAME, user_id=USER_ID, session_id=session.id
            )
        except Exception:
            pass

if __name__ == "__main__":
    asyncio.run(main())
