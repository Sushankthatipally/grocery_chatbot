from fastapi import APIRouter

from app.api.routes import bills, chat, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(bills.router)
api_router.include_router(chat.router)
