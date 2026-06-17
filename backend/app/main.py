import asyncio
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine, get_db
from app.websocket_manager import manager
from app.api import api_router
from app import models
from app.auth import get_password_hash

from app.services.market_data_service import market_data_service
from app.services.risk_service import risk_service
from app.services.approval_service import approval_service
from app.services.event_engine import event_engine
from app.services.performance_service import performance_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _init_seed_data()
    task = asyncio.create_task(_data_update_task())
    yield
    task.cancel()


def _init_seed_data():
    from sqlalchemy.orm import Session
    db = Session(bind=engine)
    try:
        existing_users = db.query(models.User).count()
        if existing_users == 0:
            users = [
                models.User(
                    username="admin",
                    email="admin@finrisk.com",
                    full_name="系统管理员",
                    role=models.UserRole.GENERAL_MANAGER,
                    hashed_password=get_password_hash("admin123")
                ),
                models.User(
                    username="risk_manager",
                    email="risk@finrisk.com",
                    full_name="风控经理",
                    role=models.UserRole.RISK_MANAGER,
                    hashed_password=get_password_hash("risk123")
                ),
                models.User(
                    username="analyst",
                    email="analyst@finrisk.com",
                    full_name="分析师",
                    role=models.UserRole.ANALYST,
                    hashed_password=get_password_hash("analyst123")
                ),
                models.User(
                    username="trader1",
                    email="trader1@finrisk.com",
                    full_name="交易员张三",
                    role=models.UserRole.TRADER,
                    hashed_password=get_password_hash("trader123")
                ),
                models.User(
                    username="trader2",
                    email="trader2@finrisk.com",
                    full_name="交易员李四",
                    role=models.UserRole.TRADER,
                    hashed_password=get_password_hash("trader123")
                ),
            ]
            db.add_all(users)
            db.commit()

        market_data_service.initialize_market_data(db)

        existing_portfolios = db.query(models.Portfolio).count()
        if existing_portfolios == 0:
            trader = db.query(models.User).filter(models.User.username == "trader1").first()
            if trader:
                portfolio = models.Portfolio(
                    name="全球平衡组合",
                    description="多元化全球资产配置组合",
                    owner_id=trader.id,
                    base_currency="USD",
                    total_value=5000000.0
                )
                db.add(portfolio)
                db.commit()
                db.refresh(portfolio)

                stocks = ["AAPL", "MSFT", "GOOGL", "NVDA", "TSLA"]
                for symbol in stocks:
                    md = market_data_service.get_market_data(db, symbol)
                    if md:
                        qty = int(500000 / md.price)
                        pos = models.Position(
                            portfolio_id=portfolio.id,
                            symbol=symbol,
                            symbol_name=md.symbol_name,
                            market_type=md.market_type,
                            quantity=qty,
                            avg_cost=md.price * 0.95,
                            current_price=md.price,
                            market_value=qty * md.price,
                            unrealized_pnl=qty * md.price * 0.05,
                            unrealized_pnl_pct=5.0,
                            weight=0.2,
                            volatility=2.0,
                            beta=1.2
                        )
                        db.add(pos)

                forex_md = market_data_service.get_market_data(db, "EUR/USD")
                if forex_md:
                    pos = models.Position(
                        portfolio_id=portfolio.id,
                        symbol="EUR/USD",
                        symbol_name=forex_md.symbol_name,
                        market_type=forex_md.market_type,
                        quantity=500000,
                        avg_cost=1.07,
                        current_price=forex_md.price,
                        market_value=500000 * forex_md.price,
                        unrealized_pnl=500000 * (forex_md.price - 1.07),
                        unrealized_pnl_pct=((forex_md.price - 1.07) / 1.07) * 100,
                        weight=0.1,
                        volatility=0.8,
                        beta=0.3
                    )
                    db.add(pos)

                crypto_md = market_data_service.get_market_data(db, "BTC/USD")
                if crypto_md:
                    qty = 2
                    pos = models.Position(
                        portfolio_id=portfolio.id,
                        symbol="BTC/USD",
                        symbol_name=crypto_md.symbol_name,
                        market_type=crypto_md.market_type,
                        quantity=qty,
                        avg_cost=62000,
                        current_price=crypto_md.price,
                        market_value=qty * crypto_md.price,
                        unrealized_pnl=qty * (crypto_md.price - 62000),
                        unrealized_pnl_pct=((crypto_md.price - 62000) / 62000) * 100,
                        weight=0.05,
                        volatility=5.0,
                        beta=1.8
                    )
                    db.add(pos)

                futures_md = market_data_service.get_market_data(db, "ES")
                if futures_md:
                    qty = 10
                    pos = models.Position(
                        portfolio_id=portfolio.id,
                        symbol="ES",
                        symbol_name=futures_md.symbol_name,
                        market_type=futures_md.market_type,
                        quantity=qty,
                        avg_cost=5000,
                        current_price=futures_md.price,
                        market_value=qty * futures_md.price * 50,
                        unrealized_pnl=qty * (futures_md.price - 5000) * 50,
                        unrealized_pnl_pct=((futures_md.price - 5000) / 5000) * 100,
                        weight=0.15,
                        volatility=2.5,
                        beta=1.0
                    )
                    db.add(pos)

                db.commit()

                total_value = sum(p.market_value for p in portfolio.positions)
                portfolio.total_value = total_value
                for pos in portfolio.positions:
                    pos.weight = pos.market_value / total_value if total_value else 0
                db.commit()

                performance_service.generate_historical_data(db, portfolio.id, total_value, 90)
                risk_service.update_risk_metrics(db, portfolio.id)

        existing_sentiment = db.query(models.SentimentIndex).count()
        if existing_sentiment == 0:
            event_engine.update_sentiment(db)

        existing_calendar = db.query(models.EconomicCalendar).count()
        if existing_calendar == 0:
            event_engine.generate_economic_calendar(db)

        existing_events = db.query(models.MarketEvent).count()
        if existing_events == 0:
            for _ in range(5):
                event = event_engine.generate_random_event(db)
                event_engine.process_event(db, event)

        all_portfolios = db.query(models.Portfolio).all()
        for p in all_portfolios:
            risk_service.update_risk_metrics(db, p.id)

    finally:
        db.close()


async def _data_update_task():
    while True:
        try:
            from sqlalchemy.orm import Session
            db = Session(bind=engine)
            try:
                updated_prices = market_data_service.update_prices(db)

                portfolios = db.query(models.Portfolio).all()
                for portfolio in portfolios:
                    total_value = 0
                    for pos in portfolio.positions:
                        md = market_data_service.get_market_data(db, pos.symbol)
                        if md:
                            pos.current_price = md.price
                            pos.market_value = pos.quantity * md.price
                            pos.unrealized_pnl = pos.market_value - pos.avg_cost * pos.quantity
                            pos.unrealized_pnl_pct = (pos.unrealized_pnl / (pos.avg_cost * pos.quantity)) * 100 if pos.avg_cost > 0 and pos.quantity > 0 else 0
                            total_value += pos.market_value

                    portfolio.total_value = total_value
                    total_cost = sum(p.avg_cost * p.quantity for p in portfolio.positions)
                    portfolio.total_pnl = total_value - total_cost if total_cost > 0 else 0

                    if total_value > 0:
                        for pos in portfolio.positions:
                            pos.weight = pos.market_value / total_value

                approval_service.check_timeout_and_escalate(db)

                all_prices = market_data_service.get_all_market_data(db)
                await manager.broadcast({
                    "type": "market_data",
                    "data": [
                        {
                            "symbol": md.symbol,
                            "price": md.price,
                            "change": md.change,
                            "change_pct": md.change_pct,
                            "volume": md.volume
                        }
                        for md in all_prices
                    ],
                    "timestamp": datetime.utcnow().isoformat()
                }, channel="market")

                stats = {}
                portfolios_all = db.query(models.Portfolio).all()
                total_assets = sum(p.total_value for p in portfolios_all)
                stats["total_assets"] = total_assets
                stats["portfolio_count"] = len(portfolios_all)

                await manager.broadcast({
                    "type": "dashboard_update",
                    "data": stats,
                    "timestamp": datetime.utcnow().isoformat()
                }, channel="dashboard")

            finally:
                db.close()
        except Exception as e:
            print(f"Data update task error: {e}")

        await asyncio.sleep(2)


app = FastAPI(
    title="金融交易风控系统 API",
    description="面向全球金融市场的机构级交易与风险管理系统",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_STR)


@app.websocket("/ws/market")
async def websocket_market(websocket: WebSocket):
    await manager.connect(websocket, channel="market")
    try:
        while True:
            data = await websocket.receive_text()
            pass
    except WebSocketDisconnect:
        await manager.disconnect(websocket, channel="market")


@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    await manager.connect(websocket, channel="dashboard")
    try:
        while True:
            data = await websocket.receive_text()
            pass
    except WebSocketDisconnect:
        await manager.disconnect(websocket, channel="dashboard")


@app.get("/")
async def root():
    return {
        "message": "金融交易风控系统 API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}
