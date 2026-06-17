from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.risk_service import risk_service

router = APIRouter()


@router.get("/portfolio/{portfolio_id}", response_model=schemas.RiskMetricsResponse)
def get_portfolio_risk(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    metrics = risk_service.get_latest_risk_metrics(db, portfolio_id)
    if not metrics:
        metrics = risk_service.update_risk_metrics(db, portfolio_id)

    return metrics


@router.post("/portfolio/{portfolio_id}/refresh", response_model=schemas.RiskMetricsResponse)
def refresh_risk_metrics(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    metrics = risk_service.update_risk_metrics(db, portfolio_id)
    return metrics


@router.get("/portfolio/{portfolio_id}/alerts")
def get_risk_alerts(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    alerts = risk_service.check_risk_thresholds(db, portfolio_id)
    return {"alerts": alerts}


@router.get("/portfolio/{portfolio_id}/hedge-suggestions")
def get_hedge_suggestions(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    suggestions = risk_service.generate_hedge_suggestions(db, portfolio_id)
    return {"suggestions": suggestions}


@router.get("/portfolio/{portfolio_id}/history")
def get_risk_history(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    metrics = (
        db.query(models.RiskMetrics)
        .filter(models.RiskMetrics.portfolio_id == portfolio_id)
        .order_by(models.RiskMetrics.timestamp.desc())
        .limit(50)
        .all()
    )
    return list(reversed(metrics))
