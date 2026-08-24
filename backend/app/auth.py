from fastapi import Header, HTTPException, status

from .config import settings


def require_bearer_token(authorization: str = Header(default="")) -> None:
    expected = f"Bearer {settings.api_bearer_token}"
    if not settings.api_bearer_token or authorization != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
