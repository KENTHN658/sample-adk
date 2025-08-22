# simple_agent_ping_remote.py
import vertexai
from vertexai import agent_engines
from google.adk.sessions import VertexAiSessionService

# ------------ ตั้งค่าของคุณ ------------
PROJECT_ID = "chromatic-timer-468017-m4"
LOCATION = "us-central1"
REASONING_ENGINE_ID = "3775415066527006720"   # TEST101
USER_ID = "KENKEN"
# --------------------------------------

APP_NAME = f"projects/{PROJECT_ID}/locations/{LOCATION}/reasoningEngines/{REASONING_ENGINE_ID}"

def main():
    # ถ้ายังไม่ได้ login gcloud ให้ตั้ง ENV นี้แทน:
    # export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
    vertexai.init(project=PROJECT_ID, location=LOCATION)

    session_svc = VertexAiSessionService(PROJECT_ID, LOCATION)
    session = session_svc.create_session(app_name=APP_NAME, user_id=USER_ID)

    agent = agent_engines.get(APP_NAME)
    for event in agent.stream_query(
        user_id=USER_ID,             # ใช้ keyword args ตาม best practice
        session_id=session.id,
        message="Hello from simple test!"
    ):
        if "content" in event and "parts" in event["content"]:
            for part in event["content"]["parts"]:
                if "text" in part:
                    print("Reply:", part["text"])

    session_svc.delete_session(app_name=APP_NAME, user_id=USER_ID, session_id=session.id)

if __name__ == "__main__":
    main()
