from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, Enum, JSON
from sqlalchemy.orm import relationship
import enum

from app.database import Base


class UserRole(str, enum.Enum):
    TRADER = "trader"
    ANALYST = "analyst"
    RISK_MANAGER = "risk_manager"
    GENERAL_MANAGER = "general_manager"


class OrderStatus(str, enum.Enum):
    PENDING_APPROVAL = "pending_approval"
    APPROVING = "approving"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    CANCELLED = "cancelled"
    ESCALATED = "escalated"


class OrderSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, enum.Enum):
    MARKET = "market"
    LIMIT = "limit"


class MarketType(str, enum.Enum):
    STOCK = "stock"
    FOREX = "forex"
    CRYPTO = "crypto"
    FUTURES = "futures"


class ApprovalLevel(str, enum.Enum):
    DEPT_HEAD = "dept_head"
    RISK_COMMITTEE = "risk_committee"
    CRO = "cro"


class EventSeverity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    full_name = Column(String(100))
    role = Column(Enum(UserRole), default=UserRole.TRADER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    portfolios = relationship("Portfolio", back_populates="owner")
    orders = relationship("Order", back_populates="trader")
    approvals = relationship("Approval", back_populates="approver")


class Portfolio(Base):
    __tablename__ = "portfolios"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    owner_id = Column(Integer, ForeignKey("users.id"))
    base_currency = Column(String(10), default="USD")
    total_value = Column(Float, default=0.0)
    daily_pnl = Column(Float, default=0.0)
    total_pnl = Column(Float, default=0.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = relationship("User", back_populates="portfolios")
    positions = relationship("Position", back_populates="portfolio", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="portfolio")


class Position(Base):
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"))
    symbol = Column(String(50), nullable=False)
    symbol_name = Column(String(100))
    market_type = Column(Enum(MarketType))
    quantity = Column(Float, default=0.0)
    avg_cost = Column(Float, default=0.0)
    current_price = Column(Float, default=0.0)
    market_value = Column(Float, default=0.0)
    unrealized_pnl = Column(Float, default=0.0)
    unrealized_pnl_pct = Column(Float, default=0.0)
    weight = Column(Float, default=0.0)
    volatility = Column(Float, default=0.0)
    beta = Column(Float, default=0.0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    portfolio = relationship("Portfolio", back_populates="positions")


class MarketData(Base):
    __tablename__ = "market_data"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(50), index=True, nullable=False)
    symbol_name = Column(String(100))
    market_type = Column(Enum(MarketType), index=True)
    exchange = Column(String(50))
    price = Column(Float, nullable=False)
    change = Column(Float, default=0.0)
    change_pct = Column(Float, default=0.0)
    open_price = Column(Float, default=0.0)
    high_price = Column(Float, default=0.0)
    low_price = Column(Float, default=0.0)
    volume = Column(Float, default=0.0)
    bid_price = Column(Float, default=0.0)
    ask_price = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)

    __table_args__ = (
        {'sqlite_autoincrement': True},
    )


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(50), unique=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("portfolios.id"))
    trader_id = Column(Integer, ForeignKey("users.id"))
    symbol = Column(String(50), nullable=False)
    symbol_name = Column(String(100))
    side = Column(Enum(OrderSide), nullable=False)
    order_type = Column(Enum(OrderType), default=OrderType.MARKET)
    quantity = Column(Float, nullable=False)
    price = Column(Float, default=0.0)
    total_amount = Column(Float, default=0.0)
    status = Column(Enum(OrderStatus), default=OrderStatus.PENDING_APPROVAL)
    current_approval_level = Column(Enum(ApprovalLevel))
    requires_approval = Column(Boolean, default=True)
    is_large_order = Column(Boolean, default=False)
    filled_quantity = Column(Float, default=0.0)
    avg_fill_price = Column(Float, default=0.0)
    reason = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    executed_at = Column(DateTime)

    portfolio = relationship("Portfolio", back_populates="orders")
    trader = relationship("User", back_populates="orders")
    approvals = relationship("Approval", back_populates="order", cascade="all, delete-orphan")


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    approver_id = Column(Integer, ForeignKey("users.id"))
    level = Column(Enum(ApprovalLevel), nullable=False)
    is_approved = Column(Boolean, default=False)
    is_rejected = Column(Boolean, default=False)
    comment = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    approved_at = Column(DateTime)
    deadline = Column(DateTime)
    is_escalated = Column(Boolean, default=False)

    order = relationship("Order", back_populates="approvals")
    approver = relationship("User", back_populates="approvals")


class RiskMetrics(Base):
    __tablename__ = "risk_metrics"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, index=True)
    var_95 = Column(Float, default=0.0)
    var_99 = Column(Float, default=0.0)
    var_pct = Column(Float, default=0.0)
    expected_shortfall = Column(Float, default=0.0)
    volatility = Column(Float, default=0.0)
    sharpe_ratio = Column(Float, default=0.0)
    beta = Column(Float, default=0.0)
    delta = Column(Float, default=0.0)
    gamma = Column(Float, default=0.0)
    theta = Column(Float, default=0.0)
    vega = Column(Float, default=0.0)
    rho = Column(Float, default=0.0)
    concentration_ratio = Column(Float, default=0.0)
    max_drawdown = Column(Float, default=0.0)
    var_breached = Column(Boolean, default=False)
    risk_level = Column(String(20), default="normal")
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class MarketEvent(Base):
    __tablename__ = "market_events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    event_type = Column(String(50))
    severity = Column(Enum(EventSeverity), default=EventSeverity.MEDIUM)
    source = Column(String(100))
    event_time = Column(DateTime)
    affected_symbols = Column(JSON, default=list)
    impact_score = Column(Float, default=0.0)
    is_processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class SentimentIndex(Base):
    __tablename__ = "sentiment_index"

    id = Column(Integer, primary_key=True, index=True)
    market_type = Column(Enum(MarketType), index=True)
    sentiment_score = Column(Float, default=0.0)
    fear_greed_index = Column(Float, default=50.0)
    put_call_ratio = Column(Float, default=1.0)
    vix = Column(Float, default=20.0)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class TradeRecommendation(Base):
    __tablename__ = "trade_recommendations"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, index=True)
    symbol = Column(String(50), nullable=False)
    symbol_name = Column(String(100))
    action = Column(String(20))
    side = Column(Enum(OrderSide))
    quantity = Column(Float, default=0.0)
    target_price = Column(Float, default=0.0)
    stop_loss = Column(Float, default=0.0)
    confidence = Column(Float, default=0.0)
    reason = Column(Text)
    signals = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_executed = Column(Boolean, default=False)


class PerformanceRecord(Base):
    __tablename__ = "performance_records"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, index=True)
    date = Column(String(20), index=True)
    total_value = Column(Float, default=0.0)
    daily_return = Column(Float, default=0.0)
    cumulative_return = Column(Float, default=0.0)
    benchmark_return = Column(Float, default=0.0)
    timestamp = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    portfolio_id = Column(Integer, index=True)
    alert_type = Column(String(50))
    title = Column(String(200))
    message = Column(Text)
    severity = Column(Enum(EventSeverity), default=EventSeverity.MEDIUM)
    is_read = Column(Boolean, default=False)
    data = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)


class EconomicCalendar(Base):
    __tablename__ = "economic_calendar"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    country = Column(String(50))
    indicator = Column(String(100))
    actual = Column(String(50))
    forecast = Column(String(50))
    previous = Column(String(50))
    impact = Column(Enum(EventSeverity), default=EventSeverity.MEDIUM)
    release_time = Column(DateTime, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
