from fastapi import APIRouter

from app.api.routes import analytics, bills, budgets, chat, health, recommendations, telegram

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(bills.router)
api_router.include_router(chat.router)
api_router.include_router(analytics.router)
api_router.include_router(budgets.router)
api_router.include_router(recommendations.router)
api_router.include_router(telegram.router)
