from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.auth import get_current_user, require_roles
from app import schemas, models
from app.services.performance_service import performance_service

router = APIRouter()


@router.get("", response_model=List[schemas.PortfolioResponse])
def list_portfolios(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Portfolio)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Portfolio.owner_id == current_user.id)
    elif current_user.role == models.UserRole.ANALYST:
        query = query.filter(models.Portfolio.is_active == True)
    portfolios = query.all()
    return portfolios


@router.post("", response_model=schemas.PortfolioResponse)
def create_portfolio(
    portfolio_data: schemas.PortfolioCreate,
    current_user: models.User = Depends(require_roles(
        models.UserRole.TRADER,
        models.UserRole.GENERAL_MANAGER
    )),
    db: Session = Depends(get_db)
):
    portfolio = models.Portfolio(
        name=portfolio_data.name,
        description=portfolio_data.description,
        owner_id=current_user.id,
        base_currency=portfolio_data.base_currency,
        total_value=1000000.0
    )
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)

    performance_service.generate_historical_data(db, portfolio.id, 1000000.0, 90)

    return portfolio


@router.get("/{portfolio_id}", response_model=schemas.PortfolioResponse)
def get_portfolio(
    portfolio_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return portfolio


@router.put("/{portfolio_id}", response_model=schemas.PortfolioResponse)
def update_portfolio(
    portfolio_id: int,
    portfolio_data: schemas.PortfolioUpdate,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    if portfolio_data.name is not None:
        portfolio.name = portfolio_data.name
    if portfolio_data.description is not None:
        portfolio.description = portfolio_data.description
    if portfolio_data.is_active is not None:
        portfolio.is_active = portfolio_data.is_active

    db.commit()
    db.refresh(portfolio)
    return portfolio


@router.post("/{portfolio_id}/positions", response_model=schemas.PositionResponse)
def add_position(
    portfolio_id: int,
    position_data: schemas.PositionCreate,
    current_user: models.User = Depends(require_roles(
        models.UserRole.TRADER,
        models.UserRole.RISK_MANAGER,
        models.UserRole.GENERAL_MANAGER
    )),
    db: Session = Depends(get_db)
):
    portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    existing_position = (
        db.query(models.Position)
        .filter(
            models.Position.portfolio_id == portfolio_id,
            models.Position.symbol == position_data.symbol
        )
        .first()
    )

    if existing_position:
        total_qty = existing_position.quantity + position_data.quantity
        total_cost = existing_position.avg_cost * existing_position.quantity + position_data.avg_cost * position_data.quantity
        existing_position.avg_cost = total_cost / total_qty if total_qty else 0
        existing_position.quantity = total_qty
        position = existing_position
    else:
        from app.services.market_data_service import market_data_service
        md = market_data_service.get_market_data(db, position_data.symbol)

        position = models.Position(
            portfolio_id=portfolio_id,
            symbol=position_data.symbol,
            symbol_name=md.symbol_name if md else position_data.symbol,
            market_type=md.market_type if md else models.MarketType.STOCK,
            quantity=position_data.quantity,
            avg_cost=position_data.avg_cost,
            current_price=md.price if md else position_data.avg_cost,
            market_value=position_data.quantity * (md.price if md else position_data.avg_cost),
            volatility=0.02 * 100,
            beta=1.0
        )
        db.add(position)

    db.commit()
    db.refresh(position)

    _update_portfolio_value(db, portfolio)

    return position


def _update_portfolio_value(db: Session, portfolio: models.Portfolio):
    total_value = sum(p.market_value for p in portfolio.positions)
    portfolio.total_value = total_value

    total_cost = sum(p.avg_cost * p.quantity for p in portfolio.positions)
    portfolio.total_pnl = total_value - total_cost if total_cost > 0 else 0

    db.commit()
