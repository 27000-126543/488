from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.recommendation_service import recommendation_service

router = APIRouter()


@router.get("/portfolio/{portfolio_id}", response_model=List[schemas.TradeRecommendationResponse])
def get_recommendations(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    recs = recommendation_service.generate_recommendations(db, portfolio)
    recommendation_service.save_recommendations(db, recs)

    return recs


@router.get("/portfolio/{portfolio_id}/history", response_model=List[schemas.TradeRecommendationResponse])
def get_recommendation_history(
    portfolio_id: int,
    limit: int = 20,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    recs = (
        db.query(models.TradeRecommendation)
        .filter(models.TradeRecommendation.portfolio_id == portfolio_id)
        .order_by(models.TradeRecommendation.created_at.desc())
        .limit(limit)
        .all()
    )
    return recs
