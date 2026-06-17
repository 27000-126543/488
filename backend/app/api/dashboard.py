from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from io import StringIO

from app.database import get_db
from app.auth import get_current_user
from app import models

router = APIRouter()


def _filter_portfolios_by_scope(query, current_user: models.User, trader_id: int = None):
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Portfolio.owner_id == current_user.id)
    elif trader_id and current_user.role in [models.UserRole.GENERAL_MANAGER, models.UserRole.RISK_MANAGER]:
        query = query.filter(models.Portfolio.owner_id == trader_id)
    return query


def _filter_orders_by_scope(query, current_user: models.User, trader_id: int = None):
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.Order.trader_id == current_user.id)
    elif trader_id and current_user.role in [models.UserRole.GENERAL_MANAGER, models.UserRole.RISK_MANAGER]:
        query = query.filter(models.Order.trader_id == trader_id)
    return query


def _filter_by_currency(query, currency: str = None):
    if currency:
        query = query.filter(models.Portfolio.base_currency == currency)
    return query


@router.get("/stats")
def get_dashboard_stats(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
    market_type: str = Query(None, description="筛选市场类型: stock/forex/crypto/futures"),
    currency: str = Query(None, description="筛选币种: USD/EUR/CNY等"),
    trader_id: int = Query(None, description="筛选交易员ID")
):
    portfolios_query = db.query(models.Portfolio)
    portfolios_query = _filter_portfolios_by_scope(portfolios_query, current_user, trader_id)
    portfolios_query = _filter_by_currency(portfolios_query, currency)
    portfolios = portfolios_query.all()

    if market_type:
        filtered_portfolios = []
        for p in portfolios:
            has_market = any(pos.market_type and pos.market_type.value == market_type for pos in p.positions)
            if has_market:
                filtered_portfolios.append(p)
        portfolios = filtered_portfolios

    def calc_position_value(pos):
        if market_type and pos.market_type and pos.market_type.value != market_type:
            return 0, 0
        return pos.market_value, pos.unrealized_pnl

    total_assets = 0
    daily_pnl = 0
    for p in portfolios:
        pv, pnl = 0, 0
        for pos in p.positions:
            mv, upl = calc_position_value(pos)
            pv += mv
            pnl += upl
        total_assets += pv if pv > 0 else p.total_value
        daily_pnl += p.daily_pnl

    daily_pnl_pct = (daily_pnl / total_assets * 100) if total_assets > 0 else 0

    orders_query = db.query(models.Order)
    orders_query = _filter_orders_by_scope(orders_query, current_user, trader_id)
    if market_type:
        md_symbols = [m.symbol for m in db.query(models.MarketData).filter(models.MarketData.market_type == market_type).all()]
        orders_query = orders_query.filter(models.Order.symbol.in_(md_symbols))

    total_trades = orders_query.count()

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_trades = orders_query.filter(models.Order.created_at >= today_start).count()

    pending_approvals = 0
    if current_user.role in [models.UserRole.RISK_MANAGER, models.UserRole.GENERAL_MANAGER]:
        from app.services.approval_service import approval_service
        pending = approval_service.get_pending_approvals(db, current_user)
        if trader_id:
            pending = [o for o in pending if o.trader_id == trader_id]
        if market_type:
            md_symbols = [m.symbol for m in db.query(models.MarketData).filter(models.MarketData.market_type == market_type).all()]
            pending = [o for o in pending if o.symbol in md_symbols]
        pending_approvals = len(pending)

    risk_metrics_query = db.query(models.RiskMetrics)
    portfolio_ids = [p.id for p in portfolios]
    if portfolio_ids:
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
    db: Session = Depends(get_db),
    market_type: str = Query(None),
    currency: str = Query(None),
    trader_id: int = Query(None)
):
    portfolios_query = db.query(models.Portfolio)
    portfolios_query = _filter_portfolios_by_scope(portfolios_query, current_user, trader_id)
    portfolios_query = _filter_by_currency(portfolios_query, currency)
    portfolios = portfolios_query.all()

    heatmap_data = []

    for portfolio in portfolios:
        from app.services.risk_service import risk_service
        metrics = risk_service.get_latest_risk_metrics(db, portfolio.id)

        positions = []
        for pos in portfolio.positions:
            if market_type and pos.market_type and pos.market_type.value != market_type:
                continue
            risk_score = min(100, max(0, pos.volatility * pos.weight * 50))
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

        if not positions and market_type:
            continue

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
    db: Session = Depends(get_db),
    market_type: str = Query(None),
    currency: str = Query(None),
    trader_id: int = Query(None)
):
    orders_query = db.query(models.Order)
    orders_query = _filter_orders_by_scope(orders_query, current_user, trader_id)
    if market_type:
        md_symbols = [m.symbol for m in db.query(models.MarketData).filter(models.MarketData.market_type == market_type).all()]
        orders_query = orders_query.filter(models.Order.symbol.in_(md_symbols))

    start_date = datetime.utcnow() - timedelta(days=days)
    orders = orders_query.filter(models.Order.created_at >= start_date).all()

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
    db: Session = Depends(get_db),
    market_type: str = Query(None),
    currency: str = Query(None),
    trader_id: int = Query(None)
):
    from app.services.approval_service import approval_service
    orders = approval_service.get_pending_approvals(db, current_user)

    if trader_id:
        orders = [o for o in orders if o.trader_id == trader_id]
    if market_type:
        md_symbols = [m.symbol for m in db.query(models.MarketData).filter(models.MarketData.market_type == market_type).all()]
        orders = [o for o in orders if o.symbol in md_symbols]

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


@router.get("/market-data")
def get_dashboard_market_data(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
    market_type: str = Query(None)
):
    query = db.query(models.MarketData).order_by(models.MarketData.timestamp.desc())
    if market_type:
        mt_enum = None
        for mt in models.MarketType:
            if mt.value == market_type:
                mt_enum = mt
                break
        if mt_enum:
            query = query.filter(models.MarketData.market_type == mt_enum)

    data = query.limit(100).all()
    result = []
    symbols_seen = set()
    for md in data:
        if md.symbol in symbols_seen:
            continue
        symbols_seen.add(md.symbol)
        result.append({
            "symbol": md.symbol,
            "symbol_name": md.symbol_name,
            "market_type": md.market_type.value if md.market_type else "",
            "price": md.price,
            "change_pct": md.change_pct,
            "volume": md.volume,
            "high_price": md.high_price,
            "low_price": md.low_price,
            "timestamp": md.timestamp
        })
    return result


@router.get("/traders")
def get_traders_list(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(models.User).filter(models.User.is_active == True)
    if current_user.role == models.UserRole.TRADER:
        query = query.filter(models.User.id == current_user.id)
    users = query.all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "full_name": u.full_name,
            "role": u.role.value
        }
        for u in users
    ]


@router.get("/summary/export")
def export_monthly_summary(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
    market_type: str = Query(None),
    currency: str = Query(None),
    trader_id: int = Query(None)
):
    try:
        portfolios_query = db.query(models.Portfolio)
        portfolios_query = _filter_portfolios_by_scope(portfolios_query, current_user, trader_id)
        portfolios_query = _filter_by_currency(portfolios_query, currency)
        portfolios = portfolios_query.all()

        portfolio_summaries = []
        all_sharpe = []
        all_max_dd = []
        all_var_pct = []

        for p in portfolios:
            from app.services.performance_service import performance_service
            from app.services.risk_service import risk_service

            records = performance_service.get_performance_data(db, p.id)
            perf_metrics = performance_service.calculate_performance_metrics(db, p.id, records) if records else {}
            risk_metrics = risk_service.get_latest_risk_metrics(db, p.id)

            sharpe = risk_metrics.sharpe_ratio if risk_metrics else 0
            max_dd = risk_metrics.max_drawdown if risk_metrics else 0
            var_p = risk_metrics.var_pct if risk_metrics else 0

            all_sharpe.append(sharpe)
            all_max_dd.append(max_dd)
            all_var_pct.append(var_p)

            portfolio_summaries.append({
                "portfolio": p.name,
                "total_value": p.total_value,
                "total_pnl": p.total_pnl,
                "return_pct": perf_metrics.get("total_return", 0) if perf_metrics else 0,
                "sharpe_ratio": sharpe,
                "max_drawdown": max_dd,
                "var_95_pct": var_p,
                "risk_level": risk_metrics.risk_level if risk_metrics else "normal",
                "volatility": risk_metrics.volatility if risk_metrics else 0
            })

        total_assets = sum(p.total_value for p in portfolios)
        total_trades_query = db.query(models.Order)
        total_trades_query = _filter_orders_by_scope(total_trades_query, current_user, trader_id)
        if market_type:
            md_symbols = [m.symbol for m in db.query(models.MarketData).filter(models.MarketData.market_type == market_type).all()]
            total_trades_query = total_trades_query.filter(models.Order.symbol.in_(md_symbols))
        total_trades = total_trades_query.count()

        total_pnl = sum(p.total_pnl for p in portfolios)
        avg_sharpe = sum(all_sharpe) / len(all_sharpe) if all_sharpe else 0
        avg_max_dd = sum(all_max_dd) / len(all_max_dd) if all_max_dd else 0
        avg_var_pct = sum(all_var_pct) / len(all_var_pct) if all_var_pct else 0

        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
        period = "Last 30 days"

        csv_buffer = StringIO()
        csv_buffer.write("\uFEFF")

        csv_buffer.write("=== 月度绩效与风控摘要 ===\n")
        csv_buffer.write(f"生成时间,{now_str}\n")
        csv_buffer.write(f"统计周期,{period}\n")
        if market_type:
            csv_buffer.write(f"市场筛选,{market_type}\n")
        if currency:
            csv_buffer.write(f"币种筛选,{currency}\n")
        if trader_id:
            t = db.query(models.User).filter(models.User.id == trader_id).first()
            csv_buffer.write(f"交易员筛选,{t.full_name if t else trader_id}\n")
        csv_buffer.write("\n")

        csv_buffer.write("=== 全局指标 ===\n")
        csv_buffer.write("指标名称,数值\n")
        csv_buffer.write(f"总资产净值,{total_assets:.2f}\n")
        csv_buffer.write(f"累计盈亏,{total_pnl:.2f}\n")
        csv_buffer.write(f"累计收益率,{(total_pnl / total_assets * 100) if total_assets else 0:.2f}%\n")
        csv_buffer.write(f"总交易笔数,{total_trades}\n")
        csv_buffer.write(f"平均VaR 95%,{avg_var_pct:.4f}%\n")
        csv_buffer.write(f"平均夏普比率,{avg_sharpe:.4f}\n")
        csv_buffer.write(f"平均最大回撤,{avg_max_dd:.4f}%\n")
        csv_buffer.write("\n")

        csv_buffer.write("=== 组合明细 ===\n")
        csv_buffer.write("组合名称,资产净值,累计盈亏,收益率(%),VaR 95%(%),波动率(%),夏普比率,最大回撤(%),风险等级\n")
        for ps in portfolio_summaries:
            risk_map = {"normal": "正常", "medium": "中等", "high": "较高", "critical": "危险"}
            csv_buffer.write(
                f"{ps['portfolio']},{ps['total_value']:.2f},{ps['total_pnl']:.2f},"
                f"{ps['return_pct']:.4f},{ps['var_95_pct']:.4f},{ps['volatility']:.4f},"
                f"{ps['sharpe_ratio']:.4f},{ps['max_drawdown']:.4f},{risk_map.get(ps['risk_level'], ps['risk_level'])}\n"
            )
        csv_buffer.write("\n")

        csv_buffer.write("=== 风险等级说明 ===\n")
        csv_buffer.write("等级,VaR阈值,说明\n")
        csv_buffer.write("正常,VaR < 1.5%,风险可控\n")
        csv_buffer.write("中等,1.5% <= VaR < 3.0%,需关注\n")
        csv_buffer.write("较高,3.0% <= VaR < 5.0%,建议调整\n")
        csv_buffer.write("危险,VaR >= 5.0%,立即采取风控措施\n")

        csv_content = csv_buffer.getvalue()
        csv_buffer.close()

        filename = f"monthly_summary_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.csv"

        return StreamingResponse(
            iter([csv_content]),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Access-Control-Expose-Headers": "Content-Disposition"
            }
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")
