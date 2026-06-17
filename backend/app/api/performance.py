from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.performance_service import performance_service

router = APIRouter()


@router.get("/portfolio/{portfolio_id}/overview")
def get_performance_overview(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    records = performance_service.get_performance_data(db, portfolio_id)
    if not records:
        performance_service.generate_historical_data(db, portfolio_id, portfolio.total_value or 1000000, 90)
        records = performance_service.get_performance_data(db, portfolio_id)

    metrics = performance_service.calculate_performance_metrics(db, portfolio_id, records)
    allocation = performance_service.get_asset_allocation(portfolio)

    return {
        "metrics": metrics,
        "allocation": allocation
    }


@router.get("/portfolio/{portfolio_id}/returns")
def get_returns_data(
    portfolio_id: int,
    period: str = Query("1M", pattern="^(1W|1M|3M|6M|1Y|ALL)$"),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    data = performance_service.get_returns_data(db, portfolio_id, period)
    return data


@router.get("/portfolio/{portfolio_id}/allocation")
def get_asset_allocation(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return performance_service.get_asset_allocation(portfolio)


@router.post("/backtest")
def run_backtest(
    request: schemas.BacktestRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == request.portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    result = performance_service.run_backtest(
        db,
        request.portfolio_id,
        request.start_date,
        request.end_date,
        request.initial_capital,
        request.benchmark
    )
    return result
