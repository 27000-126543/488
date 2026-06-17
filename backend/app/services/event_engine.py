import random
from datetime import datetime, timedelta
from typing import List, Dict
from sqlalchemy.orm import Session

from app import models
from app.models import EventSeverity, MarketType
from app.services.risk_service import risk_service


class EventEngine:
    EVENT_TEMPLATES = [
        {
            "title": "美联储利率决议",
            "event_type": "monetary_policy",
            "severity": EventSeverity.HIGH,
            "source": "Federal Reserve",
            "affected_types": [MarketType.STOCK, MarketType.FOREX, MarketType.FUTURES],
            "impact_range": (0.02, 0.05)
        },
        {
            "title": "非农就业数据发布",
            "event_type": "economic_data",
            "severity": EventSeverity.HIGH,
            "source": "Bureau of Labor Statistics",
            "affected_types": [MarketType.STOCK, MarketType.FOREX],
            "impact_range": (0.015, 0.04)
        },
        {
            "title": "CPI数据公布",
            "event_type": "economic_data",
            "severity": EventSeverity.MEDIUM,
            "source": "Bureau of Labor Statistics",
            "affected_types": [MarketType.STOCK, MarketType.FOREX, MarketType.FUTURES],
            "impact_range": (0.01, 0.03)
        },
        {
            "title": "企业财报超预期",
            "event_type": "earnings",
            "severity": EventSeverity.MEDIUM,
            "source": "Company Filing",
            "affected_types": [MarketType.STOCK],
            "impact_range": (0.03, 0.08)
        },
        {
            "title": "地缘政治紧张局势升级",
            "event_type": "geopolitical",
            "severity": EventSeverity.HIGH,
            "source": "News Agency",
            "affected_types": [MarketType.STOCK, MarketType.FOREX, MarketType.CRYPTO, MarketType.FUTURES],
            "impact_range": (0.02, 0.06)
        },
        {
            "title": "加密货币监管政策调整",
            "event_type": "regulation",
            "severity": EventSeverity.CRITICAL,
            "source": "SEC",
            "affected_types": [MarketType.CRYPTO],
            "impact_range": (0.05, 0.15)
        },
        {
            "title": "央行官员讲话",
            "event_type": "monetary_policy",
            "severity": EventSeverity.MEDIUM,
            "source": "Central Bank",
            "affected_types": [MarketType.FOREX, MarketType.FUTURES],
            "impact_range": (0.005, 0.02)
        },
        {
            "title": "原油库存数据",
            "event_type": "economic_data",
            "severity": EventSeverity.LOW,
            "source": "EIA",
            "affected_types": [MarketType.FUTURES, MarketType.STOCK],
            "impact_range": (0.01, 0.025)
        },
        {
            "title": "科技股并购消息",
            "event_type": "mna",
            "severity": EventSeverity.HIGH,
            "source": "Reuters",
            "affected_types": [MarketType.STOCK],
            "impact_range": (0.04, 0.12)
        },
        {
            "title": "市场恐慌指数飙升",
            "event_type": "market_moving",
            "severity": EventSeverity.CRITICAL,
            "source": "CBOE",
            "affected_types": [MarketType.STOCK, MarketType.FUTURES, MarketType.CRYPTO],
            "impact_range": (0.03, 0.08)
        }
    ]

    def generate_random_event(self, db: Session) -> models.MarketEvent:
        template = random.choice(self.EVENT_TEMPLATES)
        impact_score = random.uniform(*template["impact_range"])

        all_symbols = (
            db.query(models.MarketData)
            .filter(models.MarketData.market_type.in_(template["affected_types"]))
            .all()
        )

        affected_count = min(len(all_symbols), random.randint(2, 8))
        affected_symbols = [md.symbol for md in random.sample(all_symbols, affected_count)] if all_symbols else []

        event = models.MarketEvent(
            title=template["title"],
            description=f"{template['title']}相关消息发布，预计对市场产生{template['severity'].value}级别影响。",
            event_type=template["event_type"],
            severity=template["severity"],
            source=template["source"],
            event_time=datetime.utcnow(),
            affected_symbols=affected_symbols,
            impact_score=round(impact_score, 4),
            is_processed=False
        )

        db.add(event)
        db.commit()
        db.refresh(event)

        return event

    def process_event(self, db: Session, event: models.MarketEvent) -> Dict:
        result = {
            "event_id": event.id,
            "impacted_portfolios": [],
            "alerts_generated": 0
        }

        portfolios = db.query(models.Portfolio).filter(models.Portfolio.is_active == True).all()

        for portfolio in portfolios:
            has_exposure = False
            total_exposure = 0.0

            for position in portfolio.positions:
                if position.symbol in (event.affected_symbols or []):
                    has_exposure = True
                    total_exposure += position.market_value

            if has_exposure and portfolio.total_value > 0:
                exposure_ratio = total_exposure / portfolio.total_value
                impact = event.impact_score * exposure_ratio * 100

                risk_metrics = risk_service.update_risk_metrics(db, portfolio.id)

                if impact > 2 or (risk_metrics and risk_metrics.var_breached):
                    alert = models.Alert(
                        user_id=portfolio.owner_id,
                        portfolio_id=portfolio.id,
                        alert_type="event_risk",
                        title=f"风险事件预警：{event.title}",
                        message=f"事件可能对组合产生约{impact:.2f}%的冲击影响，建议关注风险敞口。",
                        severity=event.severity,
                        data={
                            "event_id": event.id,
                            "impact_estimate": round(impact, 2),
                            "exposure_ratio": round(exposure_ratio, 4)
                        }
                    )
                    db.add(alert)
                    result["alerts_generated"] += 1

                result["impacted_portfolios"].append({
                    "portfolio_id": portfolio.id,
                    "portfolio_name": portfolio.name,
                    "exposure_ratio": round(exposure_ratio, 4),
                    "estimated_impact_pct": round(impact, 2)
                })

        event.is_processed = True
        db.commit()

        return result

    def update_sentiment(self, db: Session) -> List[models.SentimentIndex]:
        updated = []
        market_types = [
            MarketType.STOCK,
            MarketType.FOREX,
            MarketType.CRYPTO,
            MarketType.FUTURES
        ]

        for mt in market_types:
            base_sentiment = 50 + random.gauss(0, 10)
            sentiment_score = max(0, min(100, base_sentiment))

            fear_greed = sentiment_score
            put_call_ratio = 1.0 + (50 - sentiment_score) / 100
            vix = 20 + (50 - sentiment_score) * 0.3

            sentiment = models.SentimentIndex(
                market_type=mt,
                sentiment_score=round(sentiment_score, 2),
                fear_greed_index=round(fear_greed, 2),
                put_call_ratio=round(put_call_ratio, 4),
                vix=round(vix, 2)
            )
            db.add(sentiment)
            updated.append(sentiment)

        db.commit()
        return updated

    def get_latest_sentiment(self, db: Session, market_type: MarketType = None) -> List[models.SentimentIndex]:
        query = db.query(models.SentimentIndex)
        if market_type:
            query = query.filter(models.SentimentIndex.market_type == market_type)
        return query.order_by(models.SentimentIndex.timestamp.desc()).limit(4).all()

    def generate_economic_calendar(self, db: Session) -> List[models.EconomicCalendar]:
        events = []
        now = datetime.utcnow()

        templates = [
            {"title": "美国初请失业金人数", "country": "US", "indicator": "Initial Jobless Claims", "impact": EventSeverity.MEDIUM, "days_ahead": (0, 7)},
            {"title": "欧元区CPI", "country": "EU", "indicator": "CPI", "impact": EventSeverity.HIGH, "days_ahead": (1, 10)},
            {"title": "英国央行利率决议", "country": "UK", "indicator": "Interest Rate Decision", "impact": EventSeverity.HIGH, "days_ahead": (3, 14)},
            {"title": "日本GDP", "country": "JP", "indicator": "GDP Growth", "impact": EventSeverity.MEDIUM, "days_ahead": (5, 20)},
            {"title": "澳洲就业数据", "country": "AU", "indicator": "Employment Change", "impact": EventSeverity.MEDIUM, "days_ahead": (2, 10)},
            {"title": "加拿大CPI", "country": "CA", "indicator": "CPI", "impact": EventSeverity.MEDIUM, "days_ahead": (1, 8)},
            {"title": "美联储褐皮书", "country": "US", "indicator": "Beige Book", "impact": EventSeverity.MEDIUM, "days_ahead": (0, 5)},
            {"title": "中国PMI", "country": "CN", "indicator": "PMI", "impact": EventSeverity.HIGH, "days_ahead": (3, 15)},
            {"title": "德国IFO景气指数", "country": "DE", "indicator": "IFO Business Climate", "impact": EventSeverity.LOW, "days_ahead": (1, 7)},
            {"title": "美国零售销售", "country": "US", "indicator": "Retail Sales", "impact": EventSeverity.HIGH, "days_ahead": (0, 5)},
        ]

        for t in templates:
            days_offset = random.randint(*t["days_ahead"])
            release_time = now + timedelta(days=days_offset, hours=random.randint(6, 18))

            actual = None if days_offset > 0 else f"{random.uniform(0.5, 2.5):.1f}%"
            forecast = f"{random.uniform(1.0, 2.0):.1f}%"
            previous = f"{random.uniform(0.8, 2.2):.1f}%"

            event = models.EconomicCalendar(
                title=t["title"],
                country=t["country"],
                indicator=t["indicator"],
                actual=actual,
                forecast=forecast,
                previous=previous,
                impact=t["impact"],
                release_time=release_time
            )
            db.add(event)
            events.append(event)

        db.commit()
        return events

    def get_economic_calendar(self, db: Session, days: int = 7) -> List[models.EconomicCalendar]:
        start = datetime.utcnow()
        end = start + timedelta(days=days)
        return (
            db.query(models.EconomicCalendar)
            .filter(
                models.EconomicCalendar.release_time >= start,
                models.EconomicCalendar.release_time <= end
            )
            .order_by(models.EconomicCalendar.release_time)
            .all()
        )


event_engine = EventEngine()
