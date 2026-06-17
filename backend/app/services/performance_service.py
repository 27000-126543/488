import random
import math
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from sqlalchemy.orm import Session

from app import models
from app.services.risk_service import risk_service
from app.services.market_data_service import market_data_service


class PerformanceService:
    def generate_historical_data(
        self,
        db: Session,
        portfolio_id: int,
        initial_capital: float = 1000000.0,
        days: int = 90
    ) -> List[models.PerformanceRecord]:
        records = []
        start_date = datetime.utcnow() - timedelta(days=days)
        current_value = initial_capital
        cumulative_return = 0.0

        for i in range(days + 1):
            date = (start_date + timedelta(days=i)).strftime("%Y-%m-%d")

            daily_return = random.gauss(0.05, 1.5)
            current_value *= (1 + daily_return / 100)
            cumulative_return = ((current_value / initial_capital) - 1) * 100

            benchmark_return = random.gauss(0.04, 1.0)

            record = models.PerformanceRecord(
                portfolio_id=portfolio_id,
                date=date,
                total_value=round(current_value, 2),
                daily_return=round(daily_return, 4),
                cumulative_return=round(cumulative_return, 4),
                benchmark_return=round(benchmark_return, 4)
            )
            db.add(record)
            records.append(record)

        db.commit()
        return records

    def get_performance_data(
        self,
        db: Session,
        portfolio_id: int,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[models.PerformanceRecord]:
        query = db.query(models.PerformanceRecord).filter(
            models.PerformanceRecord.portfolio_id == portfolio_id
        )
        if start_date:
            query = query.filter(models.PerformanceRecord.date >= start_date)
        if end_date:
            query = query.filter(models.PerformanceRecord.date <= end_date)

        return query.order_by(models.PerformanceRecord.date).all()

    def calculate_performance_metrics(
        self,
        db: Session,
        portfolio_id: int,
        records: List[models.PerformanceRecord] = None
    ) -> Dict:
        if records is None:
            records = self.get_performance_data(db, portfolio_id)

        if not records:
            return {}

        values = [r.total_value for r in records]
        returns = [r.daily_return / 100 for r in records]
        benchmark_returns = [r.benchmark_return / 100 for r in records]

        total_return = records[-1].cumulative_return
        annualized_return = ((1 + total_return / 100) ** (252 / len(records)) - 1) * 100 if len(records) > 0 else 0

        volatility = (sum(r ** 2 for r in returns) / len(returns)) ** 0.5 * 100 * math.sqrt(252) if returns else 0

        sharpe_ratio = risk_service.calculate_sharpe_ratio(returns)

        max_drawdown = risk_service.calculate_max_drawdown(values)

        sorted_returns = sorted(returns)
        var_95_index = int(len(sorted_returns) * 0.05)
        var_95 = abs(sorted_returns[var_95_index]) * 100 if var_95_index < len(sorted_returns) else 0

        total_benchmark_return = ((sum(1 + br for br in benchmark_returns) / len(benchmark_returns)) ** 252 - 1) * 100
        excess_return = annualized_return - total_benchmark_return

        positive_days = sum(1 for r in returns if r > 0)
        win_rate = positive_days / len(returns) * 100 if returns else 0

        return {
            "total_return": round(total_return, 2),
            "annualized_return": round(annualized_return, 2),
            "volatility": round(volatility, 2),
            "sharpe_ratio": round(sharpe_ratio, 2),
            "max_drawdown": round(max_drawdown, 2),
            "var_95": round(var_95, 2),
            "excess_return": round(excess_return, 2),
            "win_rate": round(win_rate, 2),
            "total_days": len(records),
            "start_value": records[0].total_value if records else 0,
            "end_value": records[-1].total_value if records else 0
        }

    def get_asset_allocation(self, portfolio: models.Portfolio) -> List[Dict]:
        positions = portfolio.positions
        total_value = portfolio.total_value

        if total_value <= 0 or not positions:
            return []

        allocation = []
        for p in positions:
            weight = (p.market_value / total_value * 100) if total_value else 0
            allocation.append({
                "symbol": p.symbol,
                "symbol_name": p.symbol_name,
                "market_type": p.market_type.value if p.market_type else "",
                "market_value": p.market_value,
                "weight": round(weight, 2),
                "unrealized_pnl": p.unrealized_pnl,
                "unrealized_pnl_pct": p.unrealized_pnl_pct
            })

        allocation.sort(key=lambda x: x["market_value"], reverse=True)
        return allocation

    def get_returns_data(
        self,
        db: Session,
        portfolio_id: int,
        period: str = "1M"
    ) -> List[Dict]:
        period_days = {
            "1W": 7,
            "1M": 30,
            "3M": 90,
            "6M": 180,
            "1Y": 252,
            "ALL": 1000
        }
        days = period_days.get(period, 30)

        records = self.get_performance_data(db, portfolio_id)
        if len(records) > days:
            records = records[-days:]

        return [
            {
                "date": r.date,
                "total_value": r.total_value,
                "daily_return": r.daily_return,
                "cumulative_return": r.cumulative_return,
                "benchmark_return": r.benchmark_return
            }
            for r in records
        ]

    def run_backtest(
        self,
        db: Session,
        portfolio_id: int,
        start_date: str,
        end_date: str,
        initial_capital: float,
        benchmark: str = "SPX"
    ) -> Dict:
        start_dt = datetime.strptime(start_date, "%Y-%m-%d")
        end_dt = datetime.strptime(end_date, "%Y-%m-%d")
        days = (end_dt - start_dt).days

        records = []
        current_value = initial_capital
        cum_return = 0.0
        benchmark_value = initial_capital

        for i in range(days + 1):
            date = (start_dt + timedelta(days=i)).strftime("%Y-%m-%d")
            daily_return = random.gauss(0.05, 1.8)
            benchmark_daily = random.gauss(0.03, 1.2)

            current_value *= (1 + daily_return / 100)
            benchmark_value *= (1 + benchmark_daily / 100)
            cum_return = ((current_value / initial_capital) - 1) * 100
            cum_benchmark = ((benchmark_value / initial_capital) - 1) * 100

            records.append({
                "date": date,
                "total_value": round(current_value, 2),
                "daily_return": round(daily_return, 4),
                "cumulative_return": round(cum_return, 4),
                "benchmark_return": round(cum_benchmark, 4)
            })

        returns = [r["daily_return"] / 100 for r in records]
        values = [r["total_value"] for r in records]

        metrics = {
            "total_return": round(cum_return, 2),
            "annualized_return": round(((1 + cum_return / 100) ** (252 / days) - 1) * 100, 2) if days > 0 else 0,
            "volatility": round((sum(r ** 2 for r in returns) / len(returns)) ** 0.5 * 100 * math.sqrt(252), 2) if returns else 0,
            "sharpe_ratio": round(risk_service.calculate_sharpe_ratio(returns), 2),
            "max_drawdown": round(risk_service.calculate_max_drawdown(values), 2),
            "excess_return": round(cum_return - records[-1]["benchmark_return"], 2),
            "win_rate": round(sum(1 for r in returns if r > 0) / len(returns) * 100, 2) if returns else 0,
            "total_days": days,
            "initial_capital": initial_capital,
            "final_value": round(current_value, 2)
        }

        return {
            "records": records,
            "metrics": metrics
        }


performance_service = PerformanceService()
