import httpx
from sqlmodel import Session, select

from app.models import PushDevice

EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"


def send_push_to_all(session: Session, title: str, body: str, deep_link_date: str | None = None) -> None:
    tokens = [d.expo_push_token for d in session.exec(select(PushDevice)).all()]
    if not tokens:
        return
    data = {"url": f"/?date={deep_link_date}"} if deep_link_date else {}
    messages = [{"to": t, "title": title, "body": body, "data": data} for t in tokens]
    try:
        httpx.post(EXPO_PUSH_URL, json=messages, timeout=10)
    except httpx.HTTPError:
        pass  # best-effort; the app will still show the update next time it's opened
