from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.event_engine import event_engine

router = APIRouter()


@router.get("/events", response_model=List[schemas.MarketEventResponse])
def get_market_events(
    limit: int = 20,
    severity: Optional[models.EventSeverity] = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.MarketEvent)
    if severity:
        query = query.filter(models.MarketEvent.severity == severity)
    return query.order_by(models.MarketEvent.created_at.desc()).limit(limit).all()


@router.post("/events/generate", response_model=schemas.MarketEventResponse)
def generate_event(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    event = event_engine.generate_random_event(db)
    event_engine.process_event(db, event)
    return event


@router.get("/sentiment", response_model=List[schemas.SentimentResponse])
def get_sentiment(
    market_type: Optional[models.MarketType] = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return event_engine.get_latest_sentiment(db, market_type)


@router.get("/economic-calendar", response_model=List[schemas.EconomicCalendarResponse])
def get_economic_calendar(
    days: int = Query(7, ge=1, le=30),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    events = event_engine.get_economic_calendar(db, days)
    if not events:
        event_engine.generate_economic_calendar(db)
        events = event_engine.get_economic_calendar(db, days)
    return events


@router.get("/alerts", response_model=List[schemas.AlertResponse])
def get_alerts(
    unread_only: bool = False,
    limit: int = 50,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Alert).filter(models.Alert.user_id == current_user.id)
    if unread_only:
        query = query.filter(models.Alert.is_read == False)
    return query.order_by(models.Alert.created_at.desc()).limit(limit).all()


@router.post("/alerts/{alert_id}/read")
def mark_alert_read(
    alert_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    alert = (
        db.query(models.Alert)
        .filter(
            models.Alert.id == alert_id,
            models.Alert.user_id == current_user.id
        )
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    alert.is_read = True
    db.commit()
    return {"status": "success"}


@router.post("/alerts/read-all")
def mark_all_alerts_read(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    (
        db.query(models.Alert)
        .filter(
            models.Alert.user_id == current_user.id,
            models.Alert.is_read == False
        )
        .update({"is_read": True})
    )
    db.commit()
    return {"status": "success", "updated": "all"}
