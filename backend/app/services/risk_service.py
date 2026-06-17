import math
from datetime import datetime, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
import numpy as np
from scipy import stats

from app import models
from app.config import settings
from app.services.market_data_service import market_data_service


class RiskService:
    def calculate_portfolio_volatility(self, positions: List[models.Position]) -> float:
        if not positions:
            return 0.0

        total_value = sum(p.market_value for p in positions)
        if total_value <= 0:
            return 0.0

        weighted_vol = 0.0
        for p in positions:
            weight = p.market_value / total_value if total_value else 0
            pos_vol = p.volatility if 0 < p.volatility <= 1 else p.volatility / 100 if p.volatility > 1 else 0.15
            weighted_vol += (pos_vol ** 2) * (weight ** 2)

        n = len(positions)
        if n > 1:
            avg_correlation = 0.25
            for i in range(n):
                for j in range(i + 1, n):
                    vi = positions[i].volatility if 0 < positions[i].volatility <= 1 else positions[i].volatility / 100 if positions[i].volatility > 1 else 0.15
                    vj = positions[j].volatility if 0 < positions[j].volatility <= 1 else positions[j].volatility / 100 if positions[j].volatility > 1 else 0.15
                    wi = positions[i].market_value / total_value
                    wj = positions[j].market_value / total_value
                    weighted_vol += 2 * avg_correlation * vi * vj * wi * wj

        annual_vol = math.sqrt(max(0.0, weighted_vol))
        daily_vol = annual_vol / math.sqrt(252)
        return daily_vol * 100

    def calculate_var_historical(
        self,
        portfolio_value: float,
        daily_vol_pct: float,
        confidence: float = 0.95,
        days: int = 1
    ) -> float:
        daily_vol = daily_vol_pct / 100
        z_score = stats.norm.ppf(confidence)
        var = portfolio_value * daily_vol * z_score * math.sqrt(days)
        return var

    def calculate_var_parametric(
        self,
        portfolio_value: float,
        returns: List[float],
        confidence: float = 0.95
    ) -> float:
        if not returns:
            return 0.0
        mean_return = np.mean(returns)
        std_return = np.std(returns)
        z_score = stats.norm.ppf(1 - confidence)
        var = portfolio_value * abs(mean_return - z_score * std_return)
        return abs(var)

    def calculate_expected_shortfall(
        self,
        portfolio_value: float,
        returns: List[float],
        confidence: float = 0.95
    ) -> float:
        if not returns:
            return 0.0
        sorted_returns = sorted(returns)
        var_index = int(len(sorted_returns) * (1 - confidence))
        tail_returns = sorted_returns[:var_index] if var_index > 0 else [sorted_returns[0]]
        es = portfolio_value * abs(np.mean(tail_returns))
        return es

    def calculate_concentration_ratio(self, positions: List[models.Position]) -> float:
        if not positions:
            return 0.0

        total_value = sum(p.market_value for p in positions)
        if total_value <= 0:
            return 0.0

        weights = [(p.market_value / total_value) ** 2 for p in positions]
        hhi = sum(weights)
        return hhi

    def calculate_sharpe_ratio(
        self,
        returns: List[float],
        risk_free_rate: float = 0.02
    ) -> float:
        if not returns or len(returns) < 2:
            return 0.0
        daily_rf = risk_free_rate / 252
        excess_returns = [r - daily_rf for r in returns]
        mean_excess = np.mean(excess_returns)
        std_excess = np.std(excess_returns)
        if std_excess == 0:
            return 0.0
        sharpe = (mean_excess / std_excess) * math.sqrt(252)
        return float(sharpe)

    def calculate_max_drawdown(self, values: List[float]) -> float:
        if not values or len(values) < 2:
            return 0.0
        peak = values[0]
        max_dd = 0.0
        for v in values:
            if v > peak:
                peak = v
            dd = (peak - v) / peak if peak else 0
            if dd > max_dd:
                max_dd = dd
        return max_dd * 100

    def calculate_greeks(
        self,
        positions: List[models.Position],
        spot_price: float,
        strike_price: float,
        risk_free_rate: float = 0.02,
        volatility: float = 0.2,
        time_to_expiry: float = 0.5,
        is_call: bool = True
    ) -> dict:
        if volatility <= 0:
            volatility = 0.2
        if time_to_expiry <= 0:
            time_to_expiry = 0.01
        d1 = (math.log(spot_price / strike_price) + (risk_free_rate + 0.5 * volatility ** 2) * time_to_expiry) / \
             (volatility * math.sqrt(time_to_expiry))
        d2 = d1 - volatility * math.sqrt(time_to_expiry)

        if is_call:
            delta = stats.norm.cdf(d1)
            gamma = stats.norm.pdf(d1) / (spot_price * volatility * math.sqrt(time_to_expiry))
            theta = -(spot_price * stats.norm.pdf(d1) * volatility) / (2 * math.sqrt(time_to_expiry)) - \
                    risk_free_rate * strike_price * math.exp(-risk_free_rate * time_to_expiry) * stats.norm.cdf(d2)
            vega = spot_price * stats.norm.pdf(d1) * math.sqrt(time_to_expiry) / 100
            rho = strike_price * time_to_expiry * math.exp(-risk_free_rate * time_to_expiry) * stats.norm.cdf(d2) / 100
        else:
            delta = stats.norm.cdf(d1) - 1
            gamma = stats.norm.pdf(d1) / (spot_price * volatility * math.sqrt(time_to_expiry))
            theta = -(spot_price * stats.norm.pdf(d1) * volatility) / (2 * math.sqrt(time_to_expiry)) + \
                    risk_free_rate * strike_price * math.exp(-risk_free_rate * time_to_expiry) * stats.norm.cdf(-d2)
            vega = spot_price * stats.norm.pdf(d1) * math.sqrt(time_to_expiry) / 100
            rho = -strike_price * time_to_expiry * math.exp(-risk_free_rate * time_to_expiry) * stats.norm.cdf(-d2) / 100

        return {
            "delta": delta,
            "gamma": gamma,
            "theta": theta / 365,
            "vega": vega,
            "rho": rho
        }

    def calculate_portfolio_risk(self, db: Session, portfolio: models.Portfolio) -> models.RiskMetrics:
        positions = portfolio.positions
        total_value = portfolio.total_value if portfolio.total_value > 0 else sum(p.market_value for p in positions)

        daily_vol_pct = self.calculate_portfolio_volatility(positions)
        annual_vol_pct = daily_vol_pct * math.sqrt(252)

        var_95 = self.calculate_var_historical(total_value, daily_vol_pct, 0.95)
        var_99 = self.calculate_var_historical(total_value, daily_vol_pct, 0.99)
        var_pct = (var_95 / total_value * 100) if total_value > 0 else 0
        concentration_ratio = self.calculate_concentration_ratio(positions)

        returns = []
        performance_records = (
            db.query(models.PerformanceRecord)
            .filter(models.PerformanceRecord.portfolio_id == portfolio.id)
            .order_by(models.PerformanceRecord.date)
            .limit(60)
            .all()
        )
        for pr in performance_records:
            r = pr.daily_return
            if abs(r) > 1:
                r = r / 100
            returns.append(r)

        if not returns or len(returns) < 10:
            base_vol = daily_vol_pct / 100
            np.random.seed(portfolio.id or 42)
            simulated = np.random.normal(0, base_vol if base_vol > 0 else 0.01, size=30)
            returns = returns + simulated.tolist()

        expected_shortfall = self.calculate_expected_shortfall(total_value, returns, 0.95)
        sharpe_ratio = self.calculate_sharpe_ratio(returns)

        values = []
        current_value = total_value * 0.9
        for r in returns[-30:] if len(returns) >= 30 else returns:
            current_value *= (1 + r)
            values.append(current_value)
        values.append(total_value)

        max_drawdown = self.calculate_max_drawdown(values)

        if var_pct >= 5.0:
            risk_level = "critical"
        elif var_pct >= 3.0:
            risk_level = "high"
        elif var_pct >= 1.5:
            risk_level = "medium"
        else:
            risk_level = "normal"

        total_delta = 0.0
        total_gamma = 0.0
        total_theta = 0.0
        total_vega = 0.0
        total_rho = 0.0
        total_beta = 0.0

        for p in positions:
            weight = p.market_value / total_value if total_value > 0 else 0
            b = p.beta if -5 <= (p.beta or 0) <= 5 else 1.0
            total_beta += b * weight

            if p.market_type == models.MarketType.FUTURES and p.current_price > 0:
                vol_used = p.volatility
                if vol_used <= 0 or vol_used > 5:
                    vol_used = 0.2
                elif vol_used > 1:
                    vol_used = vol_used / 100
                greeks = self.calculate_greeks(
                    [p],
                    p.current_price,
                    p.current_price * 1.02,
                    volatility=vol_used
                )
                total_delta += greeks["delta"] * weight
                total_gamma += greeks["gamma"] * weight
                total_theta += greeks["theta"] * weight
                total_vega += greeks["vega"] * weight
                total_rho += greeks["rho"] * weight

        risk_metrics = models.RiskMetrics(
            portfolio_id=portfolio.id,
            var_95=round(var_95, 2),
            var_99=round(var_99, 2),
            var_pct=round(var_pct, 4),
            expected_shortfall=round(expected_shortfall, 2),
            volatility=round(annual_vol_pct, 4),
            sharpe_ratio=round(sharpe_ratio, 4),
            beta=round(total_beta, 4),
            delta=round(total_delta, 4),
            gamma=round(total_gamma, 6),
            theta=round(total_theta, 4),
            vega=round(total_vega, 4),
            rho=round(total_rho, 4),
            concentration_ratio=round(concentration_ratio, 4),
            max_drawdown=round(max_drawdown, 4),
            var_breached=var_pct >= 5.0,
            risk_level=risk_level,
            timestamp=datetime.utcnow()
        )

        return risk_metrics

    def update_risk_metrics(self, db: Session, portfolio_id: int) -> Optional[models.RiskMetrics]:
        portfolio = (
            db.query(models.Portfolio)
            .filter(models.Portfolio.id == portfolio_id)
            .first()
        )
        if not portfolio:
            return None

        risk_metrics = self.calculate_portfolio_risk(db, portfolio)
        db.add(risk_metrics)
        db.commit()
        db.refresh(risk_metrics)

        return risk_metrics

    def get_latest_risk_metrics(self, db: Session, portfolio_id: int) -> Optional[models.RiskMetrics]:
        return (
            db.query(models.RiskMetrics)
            .filter(models.RiskMetrics.portfolio_id == portfolio_id)
            .order_by(models.RiskMetrics.timestamp.desc())
            .first()
        )

    def check_risk_thresholds(self, db: Session, portfolio_id: int) -> List[str]:
        alerts = []
        metrics = self.get_latest_risk_metrics(db, portfolio_id)
        if not metrics:
            return alerts

        if metrics.var_breached:
            alerts.append(f"VaR突破阈值：当前VaR {metrics.var_pct:.2f}% 超过5%警戒线")

        if metrics.concentration_ratio > 0.4:
            alerts.append(f"持仓集中度过高：HHI指数 {metrics.concentration_ratio:.4f}")

        if metrics.max_drawdown > 20:
            alerts.append(f"最大回撤过大：{metrics.max_drawdown:.2f}%")

        return alerts

    def generate_hedge_suggestions(self, db: Session, portfolio_id: int) -> List[dict]:
        suggestions = []
        metrics = self.get_latest_risk_metrics(db, portfolio_id)
        portfolio = db.query(models.Portfolio).filter(models.Portfolio.id == portfolio_id).first()

        if not metrics or not portfolio:
            return suggestions

        if metrics.delta > 0.3 and portfolio.total_value > 0:
            suggestions.append({
                "type": "delta_hedge",
                "action": "sell_index_futures",
                "contract": "ES",
                "direction": "做空股指期货对冲Delta风险",
                "notional": round(abs(metrics.delta) * portfolio.total_value * 0.2, 2)
            })

        if metrics.vega < -0.05 and portfolio.total_value > 0:
            suggestions.append({
                "type": "vega_hedge",
                "direction": "买入看涨期权增加Vega敞口",
                "contract": "SPY CALL",
                "notional": round(abs(metrics.vega) * portfolio.total_value * 0.1, 2)
            })

        if metrics.var_breached and portfolio.total_value > 0:
            reduction_pct = min(30, metrics.var_pct)
            suggestions.append({
                "type": "var_reduction",
                "action": "reduce_position",
                "direction": f"降低高波动资产仓位以缩减VaR",
                "target_reduction": f"{reduction_pct:.0f}%"
            })

        if metrics.concentration_ratio > 0.4:
            suggestions.append({
                "type": "concentration",
                "action": "diversify",
                "direction": "分散持仓以降低集中度风险",
                "target_hhi": "0.30"
            })

        return suggestions


risk_service = RiskService()
