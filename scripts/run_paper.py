import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
import random
from aegis.core.orchestrator import AegisOrchestrator
from aegis.schemas.market import Candle
from datetime import datetime, timedelta


async def main():
    print("=" * 60)
    print("      AEGIS MULTI-AGENT PAPER TRADING SIMULATOR")
    print("=" * 60)

    orchestrator = AegisOrchestrator()
    symbol = "XAUUSD"
    base_price = 2640.0

    # Seed initial candles
    now = datetime.utcnow()
    for i in range(50):
        t = now - timedelta(minutes=(50 - i) * 15)
        p = base_price + random.uniform(-10, 10)
        c = Candle(
            timestamp=t,
            open=p,
            high=p + 2.0,
            low=p - 2.0,
            close=p + random.uniform(-1.0, 1.0),
            volume=1500.0,
        )
        orchestrator.state_manager.add_candle(symbol, "M15", c)

    print(f"[*] Initialized market buffer with 50 M15 candles for {symbol}")

    for step in range(1, 6):
        print(f"\n--- [Cycle {step}] Evaluating Market Snapshot ---")
        curr_price = base_price + random.uniform(-3, 3) + (step * 1.5)
        spread = 0.3
        bid = round(curr_price, 2)
        ask = round(curr_price + spread, 2)

        result = await orchestrator.run_cycle(symbol=symbol, current_bid=bid, current_ask=ask)

        print(f" -> Consensus NetScore : {result.consensus_net_score:.2f}")
        print(f" -> Decision           : {'APPROVED' if result.trade_approved else 'REJECTED'}")
        if result.trade_approved:
            print(f" -> Ticket ID          : {result.ticket_id}")
        else:
            print(f" -> Rejection Reason   : {result.rejection_reason}")

        # Simulate price moving to test trade lifecycle
        print(" -> Simulating tick updates...")
        for tick_i in range(3):
            sim_bid = bid + (tick_i * 2.5)
            sim_ask = sim_bid + spread
            events = await orchestrator.update_tick_feed(symbol, sim_bid, sim_ask, atr=1.5)
            if events:
                for ev in events:
                    print(f"    * Trade Event: {ev['event']} (PnL: {ev.get('realized_pnl', 0.0):.2f})")

        equity = await orchestrator.bridge.get_account_equity()
        print(f" -> Current Account Equity: ${equity:,.2f}")
        await asyncio.sleep(0.5)

    print("\n" + "=" * 60)
    print("      FINAL AGENT SURVIVAL LEADERBOARD")
    print("=" * 60)
    records = orchestrator.ledger.get_all_records()
    for aid, rec in records.items():
        print(f"[{rec.status}] {rec.name:<35} | Health: {rec.health:6.1f} HP | Weight: {rec.weight:4.2f}x | Sortino: {rec.sortino_ratio:4.2f}")


if __name__ == "__main__":
    asyncio.run(main())
