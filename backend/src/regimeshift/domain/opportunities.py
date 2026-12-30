"""Inspectable research contracts. These types are never execution candidates."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

Timeframe = Literal["1m", "5m", "15m", "30m", "1h", "2h", "4h", "1D"]
Side = Literal["call", "put"]
Bias = Literal["bullish", "bearish", "neutral"]
TIMEFRAMES: tuple[Timeframe, ...] = ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "1D")
MINUTES = dict(zip(TIMEFRAMES, (1, 5, 15, 30, 60, 120, 240, 390), strict=True))


class Session(BaseModel):
    date: date
    open: datetime
    close: datetime


class ResearchBar(BaseModel):
    start: datetime
    end: datetime
    session: date
    minutes: int
    full: bool = True
    open: float
    high: float
    low: float
    close: float
    volume: int


class ResearchMap(BaseModel):
    trigger: float
    invalidation: float
    target_1: float
    target_2: float
    risk: float
    risk_atr: float
    obstacle: float | None = None
    room_r: float | None = None
    popup_qualified: bool = False
    reasons: list[str] = Field(default_factory=list)


class SignalEvent(BaseModel):
    id: str
    symbol: str
    timeframe: Timeframe
    side: Side
    pattern: Literal["breakout", "reclaim"]
    source_start: datetime
    source_end: datetime
    confirmed_at: datetime
    received_at: datetime
    expires_at: datetime
    validity: Literal["active", "expired", "invalidated", "target_reached"] = "active"
    validity_reason: str = "Within research entry window"
    evidence: list[str]
    trade_map: ResearchMap
    alignment: str = "waiting_for_context"
    alignment_as_of: datetime | None = None
    alert_ready_at: datetime | None = None
    alert_eligible: bool = False
    research_only: Literal[True] = True


class MomentumPulse(BaseModel):
    rsi: float
    spread: float
    bias: Bias


class BasketRegime(BaseModel):
    leader: str | None = None
    breadth: dict[str, float | None] = Field(default_factory=dict)
    missing: list[str] = Field(default_factory=list)


class TacticalReading(BaseModel):
    """One completed session. Percentages use volatility points, not decimals."""

    as_of: datetime
    votes: dict[str, bool | None]
    rsi_21: float
    dma_spread: float
    hv_63_minus_21: float
    vix_z: float | None
    vix_gap_5: float | None
    rvx_gap_21: float | None
    rvx_gap_50: float | None
    rvx_cross_21: Literal["positive", "negative"] | None = None
    rvx_cross_50: Literal["positive", "negative"] | None = None
    score_5: float | None
    regime: BasketRegime
    condition: Literal["long", "exit", "wait", "unavailable"]
    new_condition: bool = False
    research_only: Literal[True] = True
    execution_eligible: Literal[False] = False


class FrameReading(BaseModel):
    pulse: MomentumPulse | None = None
    timeframe: Timeframe
    state: Literal[
        "off", "developing_call", "developing_put", "confirmed_call", "confirmed_put"
    ] = "off"
    bias: Bias = "neutral"
    health: Literal["ready", "warming", "missing", "stale"] = "warming"
    as_of: datetime | None = None
    ema_9: float | None = None
    ema_21: float | None = None
    atr: float | None = None
    rsi: float | None = None
    rvol: float | None = None
    reason: str = "Warming completed bars"
    event_id: str | None = None


class SwingReading(BaseModel):
    horizon: Literal["days", "weeks", "months", "position"]
    lookback: int
    health: Literal["ready", "missing", "stale"]
    as_of: datetime | None = None
    direction: Bias = "neutral"
    state: Literal["breakout", "watch", "wait", "unavailable"] = "unavailable"
    close: float | None = None
    change_pct: float | None = None
    trigger: float | None = None
    invalidation: float | None = None
    reason: str
    research_only: Literal[True] = True


class SwingSnapshot(BaseModel):
    tactical: TacticalReading | None = None
    symbol: str
    source: str
    generated_at: datetime
    as_of: datetime | None
    swings: list[SwingReading]
    research_only: Literal[True] = True
    execution_eligible: Literal[False] = False


class Opportunity(BaseModel):
    tactical: TacticalReading | None = None
    symbol: str
    name: str
    price: float | None = None
    average_dollar_volume: float = 0
    frames: list[FrameReading]
    swings: list[SwingReading] = Field(default_factory=list)
    events: list[SignalEvent] = Field(default_factory=list)
    headline: Side | None = None
    headline_event_id: str | None = None
    alignment: str = "off"
    active_aligned: int = 0
    supporting: int = 0
    off: int = 0
    unknown: int = 0
    research_only: Literal[True] = True


class OpportunityBoard(BaseModel):
    generated_at: datetime
    evaluated_at: datetime
    session_open: bool = False
    status: Literal["warming", "ready", "partial", "unavailable"] = "warming"
    source: str
    profile: str = "mtf_structure_v1"
    discovered_count: int = 0
    selected_count: int = 0
    warmed_count: int = 0
    unavailable_count: int = 0
    opportunities: list[Opportunity] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    research_only: Literal[True] = True
    execution_eligible: Literal[False] = False


class HorizonLeg(BaseModel):
    symbol: str
    side: Side
    expiration: date
    strike: float
    bid: float | None = None
    ask: float | None = None
    bid_size: float | None = None
    ask_size: float | None = None
    quote_at: datetime | None = None
    quote_age_seconds: float | None = None
    freshness: Literal["fresh", "stale", "unknown", "invalid"] = "unknown"
    midpoint: float | None = None
    spread_fraction: float | None = None
    open_interest: int | None = None
    open_interest_date: date | None = None
    volume: int | None = None
    iv: float | None = None
    delta: float | None = None
    gamma: float | None = None
    theta: float | None = None
    vega: float | None = None
    expiry_move: float | None = None
    diagnostics: list[str] = Field(default_factory=list)


class HorizonBucket(BaseModel):
    label: str
    min_dte: int
    max_dte: int
    target_dte: int
    status: Literal["available", "unavailable"] = "unavailable"
    reason: str = "No common near-ATM call/put pair"
    expiration: date | None = None
    dte: int | None = None
    strike: float | None = None
    call: HorizonLeg | None = None
    put: HorizonLeg | None = None
    evidence: list[str] = Field(default_factory=list)


class VolatilityLens(BaseModel):
    front_iv: float | None = None
    back_iv: float | None = None
    iv_8d: float | None = None
    realized_20d: float | None = None
    realized_through: date | None = None
    prior_close: float | None = None
    history_start: date | None = None
    history_end: date | None = None
    history_days: int = 0
    rank: float | None = None
    percentile: float | None = None
    note: str = "Awaiting fresh paired quotes"


class HorizonComparison(BaseModel):
    volatility: VolatilityLens | None = None
    symbol: str
    underlying_price: float | None
    underlying_at: datetime | None = None
    generated_at: datetime
    source: str
    buckets: list[HorizonBucket]
    research_only: Literal[True] = True
    execution_eligible: Literal[False] = False
    boundary: str = (
        "Research comparison only. Same-session hold intent is separate from option expiry. "
        "Midpoints are references, not fills; expiry moves are not intraday targets. "
        "Paper-entry DTE gates and managed exits are unchanged; 2–6 DTE is not executable."
    )
