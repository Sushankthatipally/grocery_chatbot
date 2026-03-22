from fastapi import Header

from app.core.config import settings


def get_current_user_id(x_demo_user: str | None = Header(default=None)) -> str:
    return x_demo_user or settings.demo_user_id
