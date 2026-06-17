from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime

from app.database import get_db
from app.auth import get_current_user, require_roles
from app import schemas, models
from app.config import settings
from app.services.market_data_service import market_data_service, generate_order_no
from app.services.approval_service import approval_service

router = APIRouter()


@router.get("", response_model=List[schemas.OrderResponse])
def list_orders(
    status: models.OrderStatus = None,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role == models.UserRole.ANALYST:
        return []

    query = db.query(models.Order)

    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Order.trader_id == current_user.id)

    if status:
        query = query.filter(models.Order.status == status)

    return query.order_by(models.Order.created_at.desc()).all()


@router.post("", response_model=schemas.OrderResponse)
def create_order(
    order_data: schemas.OrderCreate,
    current_user: models.User = Depends(require_roles(
        models.UserRole.TRADER,
        models.UserRole.GENERAL_MANAGER
    )),
    db: Session = Depends(get_db)
):
    portfolio = (
        db.query(models.Portfolio)
        .filter(models.Portfolio.id == order_data.portfolio_id)
        .first()
    )
    if not portfolio:
        raise HTTPException(status_code=404, detail="Portfolio not found")

    if current_user.role == models.UserRole.TRADER and portfolio.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    md = market_data_service.get_market_data(db, order_data.symbol)
    price = order_data.price if order_data.price else (md.price if md else 0)
    total_amount = price * order_data.quantity

    is_large_order = total_amount > settings.LARGE_ORDER_THRESHOLD

    order = models.Order(
        order_no=generate_order_no(),
        portfolio_id=order_data.portfolio_id,
        trader_id=current_user.id,
        symbol=order_data.symbol,
        symbol_name=order_data.symbol_name or (md.symbol_name if md else order_data.symbol),
        side=order_data.side,
        order_type=order_data.order_type,
        quantity=order_data.quantity,
        price=price,
        total_amount=total_amount,
        is_large_order=is_large_order,
        requires_approval=is_large_order
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    approval_service.create_approval_workflow(db, order)

    return order


@router.get("/{order_id}", response_model=schemas.OrderResponse)
def get_order(
    order_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if current_user.role == models.UserRole.TRADER and order.trader_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    return order


@router.post("/{order_id}/execute")
def execute_order(
    order_id: int,
    current_user: models.User = Depends(require_roles(
        models.UserRole.TRADER,
        models.UserRole.GENERAL_MANAGER
    )),
    db: Session = Depends(get_db)
):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status not in [models.OrderStatus.APPROVED, models.OrderStatus.PENDING_APPROVAL]:
        raise HTTPException(status_code=400, detail="Order cannot be executed")

    if order.requires_approval and order.status != models.OrderStatus.APPROVED:
        raise HTTPException(status_code=400, detail="Order requires approval first")

    md = market_data_service.get_market_data(db, order.symbol)
    execute_price = md.price if md else order.price
    filled_value = execute_price * order.quantity

    order.filled_quantity = order.quantity
    order.avg_fill_price = execute_price
    order.status = models.OrderStatus.EXECUTED
    order.executed_at = datetime.utcnow()

    _update_position(db, order, execute_price)

    db.commit()
    db.refresh(order)

    return order


def _update_position(db: Session, order: models.Order, execute_price: float):
    portfolio = order.portfolio
    if not portfolio:
        return

    position = (
        db.query(models.Position)
        .filter(
            models.Position.portfolio_id == order.portfolio_id,
            models.Position.symbol == order.symbol
        )
        .first()
    )

    if order.side == models.OrderSide.BUY:
        if position:
            total_qty = position.quantity + order.quantity
            total_cost = position.avg_cost * position.quantity + execute_price * order.quantity
            position.avg_cost = total_cost / total_qty
            position.quantity = total_qty
            position.current_price = execute_price
            position.market_value = position.quantity * execute_price
        else:
            md = market_data_service.get_market_data(db, order.symbol)
            position = models.Position(
                portfolio_id=order.portfolio_id,
                symbol=order.symbol,
                symbol_name=order.symbol_name,
                market_type=md.market_type if md else models.MarketType.STOCK,
                quantity=order.quantity,
                avg_cost=execute_price,
                current_price=execute_price,
                market_value=order.quantity * execute_price,
                volatility=0.02 * 100,
                beta=1.0
            )
            db.add(position)
    else:
        if position and position.quantity >= order.quantity:
            position.quantity -= order.quantity
            position.market_value = position.quantity * position.current_price
            if position.quantity <= 0:
                db.delete(position)
        else:
            raise HTTPException(status_code=400, detail="Insufficient position")

    total_value = sum(p.market_value for p in portfolio.positions)
    portfolio.total_value = total_value
    portfolio.updated_at = datetime.utcnow()

    from app.services.risk_service import risk_service
    risk_service.update_risk_metrics(db, order.portfolio_id)
