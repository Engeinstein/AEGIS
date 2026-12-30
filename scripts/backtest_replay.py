import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import numpy as np
from datetime import datetime, timedelta
from aegis.core.orchestrator import AegisOrchestrator
from aegis.schemas.market import Candle


async def run_backtest_replay(total_bars: int = 100):
    print("=" * 65)
    print(f"      AEGIS EVENT-DRIVEN HISTORICAL REPLAY BACKTEST ({total_bars} BARS)")
    print("=" * 65)

    orch = AegisOrchestrator()
    symbol = "XAUUSD"
    start_time = datetime(2026, 1, 1, 0, 0)
    price = 2650.0

    # Generate synthetic price series with trend and volatility
    np.random.seed(42)
    returns = np.random.normal(0.0002, 0.002, total_bars)

    trades_executed = 0
    trades_won = 0

    for i in range(total_bars):
        bar_time = start_time + timedelta(minutes=15 * i)
        price_change = price * returns[i]
        open_p = price
        close_p = price + price_change
        high_p = max(open_p, close_p) + abs(np.random.normal(0, 1.0))
        low_p = min(open_p, close_p) - abs(np.random.normal(0, 1.0))
        price = close_p

        c = Candle(
            timestamp=bar_time,
            open=round(open_p, 2),
            high=round(high_p, 2),
            low=round(low_p, 2),
            close=round(close_p, 2),
            volume=1200.0,
        )
        orch.state_manager.add_candle(symbol, "M15", c)

        # Trigger decision cycle every 4 bars
        if i >= 20 and i % 4 == 0:
            bid = round(close_p, 2)
            ask = round(bid + 0.3, 2)
            cycle_res = await orch.run_cycle(symbol, bid, ask)
            if cycle_res.trade_approved:
                trades_executed += 1

        # Process tick lifecycle for active positions
        events = await orch.update_tick_feed(symbol, round(close_p, 2), round(close_p + 0.3, 2), atr=1.5)
        for ev in events:
            if ev.get("realized_pnl", 0.0) > 0:
                trades_won += 1

    final_equity = await orch.bridge.get_account_equity()
    profit = final_equity - 100000.0
    profit_pct = (profit / 100000.0) * 100.0

    print("\n--- BACKTEST REPLAY RESULTS SUMMARY ---")
    print(f"Total Bars Processed : {total_bars}")
    print(f"Trades Executed      : {trades_executed}")
    print(f"Final Account Equity : ${final_equity:,.2f}")
    print(f"Total Net PnL        : ${profit:+,.2f} ({profit_pct:+.2f}%)")
    print(f"Risk Governor Status : {'SAFE_MODE' if orch.risk_governor.is_safe_mode else 'HEALTHY'}")

    print("\n--- AGENT SURVIVAL LEADERBOARD AUDIT ---")
    records = orch.ledger.get_all_records()
    for aid, rec in records.items():
        print(f"[{rec.status:<7}] {rec.name:<35} | Health: {rec.health:6.1f} HP | Weight: {rec.weight:4.2f}x | Sortino: {rec.sortino_ratio:4.2f}")


if __name__ == "__main__":
    asyncio.run(run_backtest_replay(80))
