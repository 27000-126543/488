from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from app.models import (
    UserRole, OrderStatus, OrderSide, OrderType,
    MarketType, ApprovalLevel, EventSeverity
)


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class UserBase(BaseModel):
    username: str
    email: str
    full_name: Optional[str] = None
    role: UserRole = UserRole.TRADER


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class PortfolioBase(BaseModel):
    name: str
    description: Optional[str] = None
    base_currency: str = "USD"


class PortfolioCreate(PortfolioBase):
    pass


class PortfolioUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PositionResponse(BaseModel):
    id: int
    symbol: str
    symbol_name: Optional[str] = None
    market_type: Optional[MarketType] = None
    quantity: float
    avg_cost: float
    current_price: float
    market_value: float
    unrealized_pnl: float
    unrealized_pnl_pct: float
    weight: float
    volatility: float
    beta: float
    updated_at: datetime

    class Config:
        from_attributes = True


class PortfolioResponse(PortfolioBase):
    id: int
    owner_id: int
    total_value: float
    daily_pnl: float
    total_pnl: float
    is_active: bool
    created_at: datetime
    updated_at: datetime
    positions: List[PositionResponse] = []

    class Config:
        from_attributes = True


class MarketDataResponse(BaseModel):
    id: int
    symbol: str
    symbol_name: Optional[str] = None
    market_type: Optional[MarketType] = None
    exchange: Optional[str] = None
    price: float
    change: float
    change_pct: float
    open_price: float
    high_price: float
    low_price: float
    volume: float
    bid_price: float
    ask_price: float
    timestamp: datetime

    class Config:
        from_attributes = True


class PositionCreate(BaseModel):
    symbol: str
    quantity: float
    avg_cost: float


class OrderBase(BaseModel):
    portfolio_id: int
    symbol: str
    symbol_name: Optional[str] = None
    side: OrderSide
    order_type: OrderType = OrderType.MARKET
    quantity: float
    price: Optional[float] = None


class OrderCreate(OrderBase):
    pass


class ApprovalResponse(BaseModel):
    id: int
    approver_id: Optional[int] = None
    level: ApprovalLevel
    is_approved: bool
    is_rejected: bool
    comment: Optional[str] = None
    created_at: datetime
    approved_at: Optional[datetime] = None
    deadline: Optional[datetime] = None
    is_escalated: bool

    class Config:
        from_attributes = True


class OrderResponse(OrderBase):
    id: int
    order_no: str
    trader_id: int
    total_amount: float
    status: OrderStatus
    current_approval_level: Optional[ApprovalLevel] = None
    requires_approval: bool
    is_large_order: bool
    filled_quantity: float
    avg_fill_price: float
    reason: Optional[str] = None
    created_at: datetime
    executed_at: Optional[datetime] = None
    approvals: List[ApprovalResponse] = []

    class Config:
        from_attributes = True


class RiskMetricsResponse(BaseModel):
    id: int
    portfolio_id: int
    var_95: float
    var_99: float
    var_pct: float
    expected_shortfall: float
    volatility: float
    sharpe_ratio: float
    beta: float
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float
    concentration_ratio: float
    max_drawdown: float
    var_breached: bool
    risk_level: str
    timestamp: datetime

    class Config:
        from_attributes = True


class MarketEventResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    event_type: Optional[str] = None
    severity: EventSeverity
    source: Optional[str] = None
    event_time: Optional[datetime] = None
    affected_symbols: List[str] = []
    impact_score: float
    created_at: datetime

    class Config:
        from_attributes = True


class SentimentResponse(BaseModel):
    id: int
    market_type: MarketType
    sentiment_score: float
    fear_greed_index: float
    put_call_ratio: float
    vix: float
    timestamp: datetime

    class Config:
        from_attributes = True


class TradeRecommendationResponse(BaseModel):
    id: int
    portfolio_id: int
    symbol: str
    symbol_name: Optional[str] = None
    action: str
    side: Optional[OrderSide] = None
    quantity: float
    target_price: float
    stop_loss: float
    confidence: float
    reason: Optional[str] = None
    signals: Dict[str, Any] = {}
    created_at: datetime
    is_executed: bool

    class Config:
        from_attributes = True


class PerformanceRecordResponse(BaseModel):
    id: int
    portfolio_id: int
    date: str
    total_value: float
    daily_return: float
    cumulative_return: float
    benchmark_return: float

    class Config:
        from_attributes = True


class AlertResponse(BaseModel):
    id: int
    user_id: int
    portfolio_id: Optional[int] = None
    alert_type: str
    title: str
    message: Optional[str] = None
    severity: EventSeverity
    is_read: bool
    data: Dict[str, Any] = {}
    created_at: datetime

    class Config:
        from_attributes = True


class EconomicCalendarResponse(BaseModel):
    id: int
    title: str
    country: Optional[str] = None
    indicator: Optional[str] = None
    actual: Optional[str] = None
    forecast: Optional[str] = None
    previous: Optional[str] = None
    impact: EventSeverity
    release_time: datetime

    class Config:
        from_attributes = True


class DashboardStats(BaseModel):
    total_assets: float
    daily_pnl: float
    daily_pnl_pct: float
    total_trades: int
    today_trades: int
    pending_approvals: int
    risk_level: str
    var_95: float
    timestamp: datetime


class ApprovalAction(BaseModel):
    is_approved: bool
    comment: Optional[str] = None


class BacktestRequest(BaseModel):
    portfolio_id: int
    start_date: str
    end_date: str
    initial_capital: float = 1000000.0
    benchmark: str = "SPX"
