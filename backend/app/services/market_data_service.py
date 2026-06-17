import random
import uuid
from datetime import datetime, timedelta
from typing import List, Dict
from sqlalchemy.orm import Session

from app import models
from app.models import MarketType, OrderSide

STOCKS = [
    {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "base_price": 180.0},
    {"symbol": "MSFT", "name": "Microsoft Corp.", "exchange": "NASDAQ", "base_price": 380.0},
    {"symbol": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "base_price": 140.0},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "exchange": "NASDAQ", "base_price": 155.0},
    {"symbol": "NVDA", "name": "NVIDIA Corp.", "exchange": "NASDAQ", "base_price": 480.0},
    {"symbol": "META", "name": "Meta Platforms", "exchange": "NASDAQ", "base_price": 500.0},
    {"symbol": "TSLA", "name": "Tesla Inc.", "exchange": "NASDAQ", "base_price": 250.0},
    {"symbol": "JPM", "name": "JPMorgan Chase", "exchange": "NYSE", "base_price": 175.0},
    {"symbol": "BAC", "name": "Bank of America", "exchange": "NYSE", "base_price": 35.0},
    {"symbol": "XOM", "name": "Exxon Mobil", "exchange": "NYSE", "base_price": 105.0},
    {"symbol": "SPY", "name": "SPDR S&P 500 ETF", "exchange": "NYSE", "base_price": 510.0},
    {"symbol": "QQQ", "name": "Invesco QQQ Trust", "exchange": "NASDAQ", "base_price": 430.0},
]

FOREX = [
    {"symbol": "EUR/USD", "name": "Euro/US Dollar", "exchange": "EBS", "base_price": 1.0850},
    {"symbol": "USD/JPY", "name": "US Dollar/Japanese Yen", "exchange": "EBS", "base_price": 149.50},
    {"symbol": "GBP/USD", "name": "British Pound/US Dollar", "exchange": "EBS", "base_price": 1.2650},
    {"symbol": "USD/CHF", "name": "US Dollar/Swiss Franc", "exchange": "EBS", "base_price": 0.8820},
    {"symbol": "AUD/USD", "name": "Australian Dollar/US Dollar", "exchange": "EBS", "base_price": 0.6650},
    {"symbol": "USD/CAD", "name": "US Dollar/Canadian Dollar", "exchange": "EBS", "base_price": 1.3600},
]

CRYPTO = [
    {"symbol": "BTC/USD", "name": "Bitcoin/US Dollar", "exchange": "Coinbase", "base_price": 67500.0},
    {"symbol": "ETH/USD", "name": "Ethereum/US Dollar", "exchange": "Coinbase", "base_price": 3450.0},
    {"symbol": "SOL/USD", "name": "Solana/US Dollar", "exchange": "Coinbase", "base_price": 158.0},
    {"symbol": "BNB/USD", "name": "Binance Coin/US Dollar", "exchange": "Binance", "base_price": 580.0},
    {"symbol": "XRP/USD", "name": "Ripple/US Dollar", "exchange": "Coinbase", "base_price": 0.52},
]

FUTURES = [
    {"symbol": "ES", "name": "E-mini S&P 500 Futures", "exchange": "CME", "base_price": 5120.0},
    {"symbol": "NQ", "name": "E-mini NASDAQ 100 Futures", "exchange": "CME", "base_price": 18050.0},
    {"symbol": "CL", "name": "Crude Oil Futures", "exchange": "NYMEX", "base_price": 78.50},
    {"symbol": "GC", "name": "Gold Futures", "exchange": "COMEX", "base_price": 2320.0},
    {"symbol": "SI", "name": "Silver Futures", "exchange": "COMEX", "base_price": 28.50},
]

ALL_INSTRUMENTS = []
for s in STOCKS:
    s["market_type"] = MarketType.STOCK
    ALL_INSTRUMENTS.append(s)
for f in FOREX:
    f["market_type"] = MarketType.FOREX
    ALL_INSTRUMENTS.append(f)
for c in CRYPTO:
    c["market_type"] = MarketType.CRYPTO
    ALL_INSTRUMENTS.append(c)
for f in FUTURES:
    f["market_type"] = MarketType.FUTURES
    ALL_INSTRUMENTS.append(f)


class MarketDataService:
    def __init__(self):
        self.price_cache: Dict[str, models.MarketData] = {}

    def generate_price(self, base_price: float, volatility: float = 0.02) -> float:
        change_pct = random.uniform(-volatility, volatility)
        return base_price * (1 + change_pct)

    def initialize_market_data(self, db: Session):
        existing = db.query(models.MarketData).first()
        if existing:
            return

        for instr in ALL_INSTRUMENTS:
            price = self.generate_price(instr["base_price"], 0.05)
            open_price = price * (1 + random.uniform(-0.01, 0.01))
            high = price * (1 + random.uniform(0, 0.02))
            low = price * (1 - random.uniform(0, 0.02))
            change = price - open_price
            change_pct = (change / open_price) * 100 if open_price else 0

            md = models.MarketData(
                symbol=instr["symbol"],
                symbol_name=instr["name"],
                market_type=instr["market_type"],
                exchange=instr["exchange"],
                price=round(price, 4),
                change=round(change, 4),
                change_pct=round(change_pct, 4),
                open_price=round(open_price, 4),
                high_price=round(max(high, price), 4),
                low_price=round(min(low, price), 4),
                volume=random.randint(100000, 10000000),
                bid_price=round(price * 0.999, 4),
                ask_price=round(price * 1.001, 4),
                timestamp=datetime.utcnow()
            )
            db.add(md)
            self.price_cache[instr["symbol"]] = md

        db.commit()

    def update_prices(self, db: Session) -> List[models.MarketData]:
        updated = []
        all_symbols = [s["symbol"] for s in ALL_INSTRUMENTS]

        for symbol in all_symbols:
            instr = next((s for s in ALL_INSTRUMENTS if s["symbol"] == symbol), None)
            if not instr:
                continue

            last_data = (
                db.query(models.MarketData)
                .filter(models.MarketData.symbol == symbol)
                .order_by(models.MarketData.timestamp.desc())
                .first()
            )

            if not last_data:
                continue

            base_price = last_data.price
            new_price = self.generate_price(base_price, 0.005)
            change = new_price - last_data.open_price
            change_pct = (change / last_data.open_price) * 100 if last_data.open_price else 0
            high = max(last_data.high_price, new_price)
            low = min(last_data.low_price, new_price)

            last_data.price = round(new_price, 4)
            last_data.change = round(change, 4)
            last_data.change_pct = round(change_pct, 4)
            last_data.high_price = round(high, 4)
            last_data.low_price = round(low, 4)
            last_data.volume += random.randint(100, 10000)
            last_data.bid_price = round(new_price * 0.999, 4)
            last_data.ask_price = round(new_price * 1.001, 4)
            last_data.timestamp = datetime.utcnow()

            updated.append(last_data)

        db.commit()
        return updated

    def get_all_market_data(self, db: Session, market_type: MarketType = None) -> List[models.MarketData]:
        query = db.query(models.MarketData)
        if market_type:
            query = query.filter(models.MarketData.market_type == market_type)
        return query.order_by(models.MarketData.symbol).all()

    def get_market_data(self, db: Session, symbol: str) -> models.MarketData:
        return (
            db.query(models.MarketData)
            .filter(models.MarketData.symbol == symbol)
            .order_by(models.MarketData.timestamp.desc())
            .first()
        )

    def get_price(self, db: Session, symbol: str) -> float:
        md = self.get_market_data(db, symbol)
        return md.price if md else 0.0


market_data_service = MarketDataService()


def generate_order_no() -> str:
    timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    random_str = str(uuid.uuid4().hex[:6]).upper()
    return f"ORD{timestamp}{random_str}"
