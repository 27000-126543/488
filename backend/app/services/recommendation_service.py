import random
import math
from datetime import datetime, timedelta
from typing import List, Dict
from sqlalchemy.orm import Session

from app import models
from app.models import OrderSide, MarketType, EventSeverity
from app.services.market_data_service import market_data_service


class RecommendationService:
    def calculate_volatility_score(self, symbol: str, db: Session) -> float:
        market_data = (
            db.query(models.MarketData)
            .filter(models.MarketData.symbol == symbol)
            .order_by(models.MarketData.timestamp.desc())
            .limit(20)
            .all()
        )
        if len(market_data) < 2:
            return 50.0

        prices = [md.price for md in market_data]
        returns = []
        for i in range(1, len(prices)):
            returns.append((prices[i] - prices[i - 1]) / prices[i - 1])

        if not returns:
            return 50.0

        volatility = (sum(r ** 2 for r in returns) / len(returns)) ** 0.5 * 100
        score = min(100, max(0, volatility * 10))
        return score

    def calculate_concentration_score(self, portfolio: models.Portfolio, symbol: str) -> float:
        positions = portfolio.positions
        if not positions:
            return 50.0

        total_value = sum(p.market_value for p in positions)
        if total_value <= 0:
            return 50.0

        current_pos = next((p for p in positions if p.symbol == symbol), None)
        current_weight = current_pos.market_value / total_value if current_pos else 0

        if current_weight > 0.3:
            return 80.0
        elif current_weight > 0.2:
            return 60.0
        elif current_weight > 0.1:
            return 40.0
        else:
            return 20.0

    def calculate_sentiment_score(self, market_type: MarketType, db: Session) -> float:
        sentiment = (
            db.query(models.SentimentIndex)
            .filter(models.SentimentIndex.market_type == market_type)
            .order_by(models.SentimentIndex.timestamp.desc())
            .first()
        )
        if not sentiment:
            return 50.0
        return sentiment.sentiment_score

    def calculate_event_impact(self, symbol: str, db: Session) -> float:
        events = (
            db.query(models.MarketEvent)
            .filter(
                models.MarketEvent.is_processed == False,
                models.MarketEvent.event_time >= datetime.utcnow() - timedelta(hours=24)
            )
            .all()
        )

        impact = 0.0
        for event in events:
            if symbol in (event.affected_symbols or []):
                severity_weight = {
                    EventSeverity.LOW: 0.1,
                    EventSeverity.MEDIUM: 0.3,
                    EventSeverity.HIGH: 0.6,
                    EventSeverity.CRITICAL: 1.0
                }
                impact += event.impact_score * severity_weight.get(event.severity, 0.3)

        return min(100, impact * 100)

    def calculate_technical_signals(self, symbol: str, db: Session) -> Dict[str, float]:
        market_data = (
            db.query(models.MarketData)
            .filter(models.MarketData.symbol == symbol)
            .order_by(models.MarketData.timestamp.desc())
            .limit(50)
            .all()
        )

        if len(market_data) < 10:
            return {"rsi": 50, "ma_signal": 0, "momentum": 0}

        prices = [md.price for md in reversed(market_data)]

        deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
        gains = [d if d > 0 else 0 for d in deltas]
        losses = [-d if d < 0 else 0 for d in deltas]

        avg_gain = sum(gains[-14:]) / 14 if len(gains) >= 14 else sum(gains) / max(len(gains), 1)
        avg_loss = sum(losses[-14:]) / 14 if len(losses) >= 14 else sum(losses) / max(len(losses), 1)

        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))

        ma_20 = sum(prices[-20:]) / 20 if len(prices) >= 20 else prices[-1]
        ma_50 = sum(prices[-50:]) / 50 if len(prices) >= 50 else prices[-1]
        ma_signal = 1 if ma_20 > ma_50 else -1

        momentum = (prices[-1] - prices[-10]) / prices[-10] * 100 if len(prices) >= 10 else 0

        return {
            "rsi": rsi,
            "ma_signal": ma_signal,
            "momentum": momentum
        }

    def generate_recommendations(
        self,
        db: Session,
        portfolio: models.Portfolio
    ) -> List[models.TradeRecommendation]:
        recommendations = []

        all_symbols = self._get_recommend_symbols(db)
        positions = {p.symbol: p for p in portfolio.positions}

        for symbol_info in all_symbols[:10]:
            symbol = symbol_info["symbol"]
            market_type = symbol_info["market_type"]
            current_price = market_data_service.get_price(db, symbol)

            if current_price <= 0:
                continue

            tech_signals = self.calculate_technical_signals(symbol, db)
            volatility_score = self.calculate_volatility_score(symbol, db)
            concentration_score = self.calculate_concentration_score(portfolio, symbol)
            sentiment_score = self.calculate_sentiment_score(market_type, db)
            event_impact = self.calculate_event_impact(symbol, db)

            rsi = tech_signals["rsi"]
            ma_signal = tech_signals["ma_signal"]
            momentum = tech_signals["momentum"]

            buy_score = 0.0
            sell_score = 0.0

            if rsi < 30:
                buy_score += 25
            elif rsi < 40:
                buy_score += 15
            elif rsi > 70:
                sell_score += 25
            elif rsi > 60:
                sell_score += 15

            if ma_signal > 0:
                buy_score += 20
            else:
                sell_score += 20

            if momentum > 2:
                buy_score += 15
            elif momentum > 0:
                buy_score += 5
            elif momentum < -2:
                sell_score += 15
            elif momentum < 0:
                sell_score += 5

            if sentiment_score > 60:
                buy_score += 15
            elif sentiment_score > 40:
                buy_score += 5
            if sentiment_score < 40:
                sell_score += 15
            elif sentiment_score < 60:
                sell_score += 5

            if event_impact > 50:
                sell_score += 20
            elif event_impact > 30:
                sell_score += 10

            if concentration_score > 60:
                sell_score += 10
            elif concentration_score < 30:
                buy_score += 10

            has_position = symbol in positions
            if has_position:
                position = positions[symbol]
                if position.unrealized_pnl_pct > 20:
                    sell_score += 15
                elif position.unrealized_pnl_pct < -15:
                    buy_score += 10

            total_score = buy_score - sell_score
            confidence = min(100, abs(total_score))

            should_recommend = (
                (total_score > 30 and buy_score > sell_score) or
                (total_score < -30 and sell_score > buy_score)
            )

            if not should_recommend and not has_position:
                continue

            if total_score > 0:
                side = OrderSide.BUY
                action = "买入"
                target_price = current_price * 1.1
                stop_loss = current_price * 0.95
                base_qty = portfolio.total_value * 0.05 / current_price if portfolio.total_value > 0 else 100
                quantity = round(base_qty * min(1, confidence / 80), 2)
            else:
                side = OrderSide.SELL
                action = "卖出"
                target_price = current_price * 0.9
                stop_loss = current_price * 1.05
                if has_position:
                    quantity = round(positions[symbol].quantity * min(1, confidence / 100), 2)
                else:
                    continue

            if quantity <= 0:
                continue

            reason_parts = []
            if rsi < 40:
                reason_parts.append(f"RSI超卖({rsi:.1f})")
            elif rsi > 60:
                reason_parts.append(f"RSI超买({rsi:.1f})")
            if ma_signal > 0:
                reason_parts.append("均线金叉")
            else:
                reason_parts.append("均线死叉")
            if sentiment_score > 60:
                reason_parts.append(f"市场情绪偏多({sentiment_score:.0f})")
            elif sentiment_score < 40:
                reason_parts.append(f"市场情绪偏空({sentiment_score:.0f})")

            reason = "、".join(reason_parts) if reason_parts else "综合技术面与基本面信号"

            rec = models.TradeRecommendation(
                portfolio_id=portfolio.id,
                symbol=symbol,
                symbol_name=symbol_info.get("name", symbol),
                action=action,
                side=side,
                quantity=quantity,
                target_price=round(target_price, 4),
                stop_loss=round(stop_loss, 4),
                confidence=round(confidence, 2),
                reason=reason,
                signals={
                    "rsi": round(rsi, 2),
                    "volatility_score": round(volatility_score, 2),
                    "concentration_score": round(concentration_score, 2),
                    "sentiment_score": round(sentiment_score, 2),
                    "event_impact": round(event_impact, 2),
                    "momentum": round(momentum, 2),
                    "ma_signal": ma_signal
                }
            )
            recommendations.append(rec)

        recommendations.sort(key=lambda x: x.confidence, reverse=True)
        return recommendations[:8]

    def _get_recommend_symbols(self, db: Session) -> List[Dict]:
        market_data = market_data_service.get_all_market_data(db)
        return [
            {
                "symbol": md.symbol,
                "name": md.symbol_name,
                "market_type": md.market_type
            }
            for md in market_data
        ]

    def save_recommendations(self, db: Session, recommendations: List[models.TradeRecommendation]):
        for rec in recommendations:
            db.add(rec)
        db.commit()


recommendation_service = RecommendationService()
