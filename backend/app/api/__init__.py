from fastapi import APIRouter

from app.api import (
    auth,
    users,
    portfolios,
    market_data,
    orders,
    approvals,
    risk,
    events,
    recommendations,
    performance,
    dashboard
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(portfolios.router, prefix="/portfolios", tags=["portfolios"])
api_router.include_router(market_data.router, prefix="/market-data", tags=["market data"])
api_router.include_router(orders.router, prefix="/orders", tags=["orders"])
api_router.include_router(approvals.router, prefix="/approvals", tags=["approvals"])
api_router.include_router(risk.router, prefix="/risk", tags=["risk"])
api_router.include_router(events.router, prefix="/events", tags=["events"])
api_router.include_router(recommendations.router, prefix="/recommendations", tags=["recommendations"])
api_router.include_router(performance.router, prefix="/performance", tags=["performance"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
