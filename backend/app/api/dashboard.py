from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.database import get_db
from app.auth import get_current_user
from app import models

router = APIRouter()


@router.get("/stats")
def get_dashboard_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Portfolio)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Portfolio.owner_id == current_user.id)

    portfolios = query.all()

    total_assets = sum(p.total_value for p in portfolios)
    daily_pnl = sum(p.daily_pnl for p in portfolios)
    daily_pnl_pct = (daily_pnl / total_assets * 100) if total_assets > 0 else 0

    orders_query = db.query(models.Order)
    if current_user.role == models.UserRole.TRADER:
        orders_query = orders_query.filter(models.Order.trader_id == current_user.id)

    total_trades = orders_query.count()

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_trades = orders_query.filter(models.Order.created_at >= today_start).count()

    pending_approvals = 0
    if current_user.role in [models.UserRole.RISK_MANAGER, models.UserRole.GENERAL_MANAGER]:
        from app.services.approval_service import approval_service
        pending = approval_service.get_pending_approvals(db, current_user)
        pending_approvals = len(pending)

    risk_metrics_query = db.query(models.RiskMetrics)
    if current_user.role == models.UserRole.TRADER:
        portfolio_ids = [p.id for p in portfolios]
        risk_metrics_query = risk_metrics_query.filter(models.RiskMetrics.portfolio_id.in_(portfolio_ids))

    latest_risk = risk_metrics_query.order_by(models.RiskMetrics.timestamp.desc()).first()
    risk_level = latest_risk.risk_level if latest_risk else "normal"
    var_95 = latest_risk.var_95 if latest_risk else 0.0

    return {
        "total_assets": round(total_assets, 2),
        "daily_pnl": round(daily_pnl, 2),
        "daily_pnl_pct": round(daily_pnl_pct, 2),
        "total_trades": total_trades,
        "today_trades": today_trades,
        "pending_approvals": pending_approvals,
        "risk_level": risk_level,
        "var_95": round(var_95, 2),
        "timestamp": datetime.utcnow()
    }


@router.get("/risk-heatmap")
def get_risk_heatmap(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Portfolio)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Portfolio.owner_id == current_user.id)

    portfolios = query.all()
    heatmap_data = []

    for portfolio in portfolios:
        from app.services.risk_service import risk_service
        metrics = risk_service.get_latest_risk_metrics(db, portfolio.id)

        positions = []
        for pos in portfolio.positions:
            risk_score = min(100, pos.volatility * pos.weight * 10)
            positions.append({
                "symbol": pos.symbol,
                "symbol_name": pos.symbol_name,
                "market_type": pos.market_type.value if pos.market_type else "",
                "market_value": pos.market_value,
                "weight": pos.weight,
                "volatility": pos.volatility,
                "unrealized_pnl_pct": pos.unrealized_pnl_pct,
                "risk_score": round(risk_score, 2)
            })

        heatmap_data.append({
            "portfolio_id": portfolio.id,
            "portfolio_name": portfolio.name,
            "total_value": portfolio.total_value,
            "var_pct": metrics.var_pct if metrics else 0,
            "risk_level": metrics.risk_level if metrics else "normal",
            "positions": positions
        })

    return heatmap_data


@router.get("/trade-frequency")
def get_trade_frequency(
    days: int = 30,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Order)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Order.trader_id == current_user.id)

    start_date = datetime.utcnow() - timedelta(days=days)
    orders = query.filter(models.Order.created_at >= start_date).all()

    daily_counts = {}
    for order in orders:
        date_str = order.created_at.strftime("%Y-%m-%d")
        if date_str not in daily_counts:
            daily_counts[date_str] = {"buy": 0, "sell": 0, "total": 0, "volume": 0}
        daily_counts[date_str]["total"] += 1
        daily_counts[date_str]["volume"] += order.total_amount
        if order.side == models.OrderSide.BUY:
            daily_counts[date_str]["buy"] += 1
        else:
            daily_counts[date_str]["sell"] += 1

    result = []
    for i in range(days):
        date = (start_date + timedelta(days=i + 1)).strftime("%Y-%m-%d")
        if date in daily_counts:
            result.append({"date": date, **daily_counts[date]})
        else:
            result.append({"date": date, "buy": 0, "sell": 0, "total": 0, "volume": 0})

    return result


@router.get("/pending-queue")
def get_pending_queue(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    from app.services.approval_service import approval_service
    orders = approval_service.get_pending_approvals(db, current_user)

    result = []
    for order in orders:
        current_approval = None
        for appr in order.approvals:
            if not appr.is_approved and not appr.is_rejected:
                current_approval = appr
                break

        result.append({
            "order_id": order.id,
            "order_no": order.order_no,
            "symbol": order.symbol,
            "symbol_name": order.symbol_name,
            "side": order.side.value if order.side else "",
            "quantity": order.quantity,
            "total_amount": order.total_amount,
            "status": order.status.value if order.status else "",
            "current_level": order.current_approval_level.value if order.current_approval_level else "",
            "trader": order.trader.full_name if order.trader else order.trader.username,
            "created_at": order.created_at,
            "deadline": current_approval.deadline if current_approval else None
        })

    return result


@router.get("/summary/export")
def export_monthly_summary(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.Portfolio)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Portfolio.owner_id == current_user.id)

    portfolios = query.all()

    portfolio_summaries = []
    for p in portfolios:
        from app.services.performance_service import performance_service
        from app.services.risk_service import risk_service

        records = performance_service.get_performance_data(db, p.id)
        perf_metrics = performance_service.calculate_performance_metrics(db, p.id, records) if records else {}
        risk_metrics = risk_service.get_latest_risk_metrics(db, p.id)

        portfolio_summaries.append({
            "portfolio": p.name,
            "total_value": p.total_value,
            "total_pnl": p.total_pnl,
            "performance_metrics": perf_metrics,
            "risk_metrics": {
                "var_95": risk_metrics.var_95 if risk_metrics else 0,
                "var_pct": risk_metrics.var_pct if risk_metrics else 0,
                "volatility": risk_metrics.volatility if risk_metrics else 0,
                "sharpe_ratio": risk_metrics.sharpe_ratio if risk_metrics else 0,
                "risk_level": risk_metrics.risk_level if risk_metrics else "normal"
            }
        })

    total_assets = sum(p.total_value for p in portfolios)
    total_trades = db.query(models.Order).count() if current_user.role != models.UserRole.TRADER else \
        db.query(models.Order).filter(models.Order.trader_id == current_user.id).count()

    return {
        "report_type": "monthly_summary",
        "generated_at": datetime.utcnow(),
        "period": "Last 30 days",
        "total_assets": round(total_assets, 2),
        "total_trades": total_trades,
        "portfolios": portfolio_summaries
    }
