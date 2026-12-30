import pytest
from aegis.execution.paper import PaperBrokerBridge
from aegis.execution.manager import TradeLifecycleManager
from aegis.survival.ledger import SurvivalLedger
from aegis.schemas.order import TradeTicket, OrderSide, OrderTypeEnum, PositionStatus


@pytest.mark.asyncio
async def test_trade_manager_break_even_and_tp():
    bridge = PaperBrokerBridge(initial_equity=100000.0)
    ledger = SurvivalLedger()
    manager = TradeLifecycleManager(bridge, ledger)

    ticket = TradeTicket(
        ticket_id="ticket_test_01",
        cycle_id="cycle_01",
        symbol="XAUUSD",
        side=OrderSide.BUY,
        order_type=OrderTypeEnum.LIMIT,
        entry_price=2640.0,
        lot_size=1.0,
        stop_loss=2635.0, # 1R = 5.0
        take_profit_1=2647.5, # 1.5R
        take_profit_2=2655.0, # 3.0R
        risk_usd=500.0,
        risk_pct=0.5,
        net_score=0.8,
    )

    success, err, pos = await bridge.place_order(ticket)
    assert success is True
    assert pos is not None

    # Step 1: Price moves up to 2645.5 (+1.0R including slippage) -> Should shift SL to Break-Even
    events1 = await manager.update_tick("XAUUSD", current_bid=2645.5, current_ask=2645.8)
    assert any(e["event"] == "MOVED_TO_BREAK_EVEN" for e in events1)
    open_positions = await bridge.get_open_positions()
    assert open_positions[0].is_break_even_set is True

    # Step 2: Price hits TP1 (2647.5) -> Should close 50% partial
    events2 = await manager.update_tick("XAUUSD", current_bid=2647.5, current_ask=2647.8)
    assert any(e["event"] == "TP1_PARTIAL_CLOSED" for e in events2)
    assert open_positions[0].is_tp1_reached is True
    assert open_positions[0].current_lot_size == 0.5

    # Step 3: Price hits TP2 (2655.0) -> Should close runner and attribute profit
    events3 = await manager.update_tick("XAUUSD", current_bid=2655.0, current_ask=2655.3)
    assert any(e["event"] == "TP2_RUNNER_CLOSED" for e in events3)
    remaining_positions = await bridge.get_open_positions()
    assert len(remaining_positions) == 0
