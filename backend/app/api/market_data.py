from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.auth import get_current_user
from app import schemas, models
from app.services.market_data_service import market_data_service

router = APIRouter()


@router.get("", response_model=List[schemas.MarketDataResponse])
def get_market_data(
    market_type: Optional[models.MarketType] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    data = market_data_service.get_all_market_data(db, market_type)
    return data


@router.get("/{symbol}", response_model=schemas.MarketDataResponse)
def get_symbol_data(
    symbol: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    data = market_data_service.get_market_data(db, symbol)
    if not data:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Symbol not found")
    return data


@router.get("/search/{keyword}")
def search_symbols(
    keyword: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    data = market_data_service.get_all_market_data(db)
    keyword_lower = keyword.lower()
    results = [
        schemas.MarketDataResponse.model_validate(md)
        for md in data
        if keyword_lower in md.symbol.lower() or keyword_lower in (md.symbol_name or "").lower()
    ]
    return results[:20]
