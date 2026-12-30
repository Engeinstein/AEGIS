import pytest
from aegis.risk.governor import RiskGovernor
from aegis.schemas.market import MarketSnapshot, SessionInfo
from aegis.schemas.advisory import StanceEnum, OrderTypeEnum
from datetime import datetime


def create_mock_snapshot(spread_ratio: float = 1.0, equity: float = 100000.0) -> MarketSnapshot:
    return MarketSnapshot(
        snapshot_id="snap_test",
        timestamp=datetime.utcnow(),
        symbol="XAUUSD",
        current_bid=2645.0,
        current_ask=2645.3,
        spread=0.3,
        rolling_median_spread=0.3,
        spread_ratio=spread_ratio,
        session=SessionInfo(session_name="NEW_YORK", is_active=True),
        current_equity=equity,
    )


def test_risk_governor_approval():
    gov = RiskGovernor()
    snap = create_mock_snapshot(spread_ratio=1.0, equity=100000.0)

    approved, reason, ticket, audit = gov.evaluate_trade_proposal(
        cycle_id="cycle_001",
        snapshot=snap,
        net_score=0.75,
        proposed_stance=StanceEnum.LONG,
        entry_price=2645.0,
        stop_loss=2640.0,
        take_profit_1=2652.5,
        take_profit_2=2660.0,
        order_type=OrderTypeEnum.LIMIT,
        risk_penalty=0.05,
        agent_votes={},
    )

    assert approved is True
    assert reason is None
    assert ticket is not None
    assert ticket.lot_size > 0
    assert 0.25 <= ticket.risk_pct <= 1.0


def test_risk_governor_excessive_spread():
    gov = RiskGovernor()
    snap = create_mock_snapshot(spread_ratio=2.2, equity=100000.0)

    approved, reason, ticket, audit = gov.evaluate_trade_proposal(
        cycle_id="cycle_002",
        snapshot=snap,
        net_score=0.8,
        proposed_stance=StanceEnum.LONG,
        entry_price=2645.0,
        stop_loss=2640.0,
        take_profit_1=2655.0,
        take_profit_2=None,
        order_type=OrderTypeEnum.MARKET,
        risk_penalty=0.0,
        agent_votes={},
    )

    assert approved is False
    assert "Spread excessive" in reason


def test_risk_governor_daily_drawdown_limit():
    gov = RiskGovernor()
    gov.day_start_equity = 100000.0
    # Equity drops 3.0%
    snap = create_mock_snapshot(spread_ratio=1.0, equity=97000.0)

    approved, reason, ticket, audit = gov.evaluate_trade_proposal(
        cycle_id="cycle_003",
        snapshot=snap,
        net_score=0.8,
        proposed_stance=StanceEnum.LONG,
        entry_price=2645.0,
        stop_loss=2640.0,
        take_profit_1=2655.0,
        take_profit_2=None,
        order_type=OrderTypeEnum.LIMIT,
        risk_penalty=0.0,
        agent_votes={},
    )

    assert approved is False
    assert "Daily drawdown limit breached" in reason
