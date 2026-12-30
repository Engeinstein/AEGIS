# AEGIS — Autonomous Enclosed Multi-Agent Trading Ecosystem

AEGIS is an enterprise-grade multi-agent autonomous trading ecosystem that bridges **LLM-driven multi-agent reasoning** (for macro regime interpretation, technical structure synthesis, and adversarial counter-theses) with **deterministic low-latency execution** (for hard risk gates, dynamic lot sizing, and tick-level position lifecycle management).

---

## Architecture Overview

```
                                 ┌────────────────────────────────────────────────────────┐
                                 │              1. Ingestion & State Layer                │
                                 │   • Market Ticks / OHLCV Feeds (M5, M15, H1, H4)       │
                                 │   • Economic Calendar & Central Bank Feeds             │
                                 │   • Rolling Median Spread & Microstructure Tracker     │
                                 └──────────────────────────┬─────────────────────────────┘
                                                            │ Freezes Immutable MarketSnapshot
                                                            ▼
                                 ┌────────────────────────────────────────────────────────┐
                                 │          2. Specialist Agent Swarm (Parallel)          │
                                 │   ┌────────────────────┐   ┌───────────────────────┐   │
                                 │   │ Macro & Fundamental│   │  Market Structure / TA│   │
                                 │   └─────────┬──────────┘   └───────────┬───────────┘   │
                                 │   ┌─────────┴──────────┐   ┌───────────┴───────────┐   │
                                 │   │ Microstructure/Vol │   │  Devil's Advocate     │   │
                                 │   └────────────────────┘   └───────────────────────┘   │
                                 └──────────────────────────┬─────────────────────────────┘
                                                            │ Structured JSON Advisories
                                                            ▼
                                 ┌────────────────────────────────────────────────────────┐
                                 │       3. Consensus, Risk & Survival Engine             │
                                 │   • Weighted Consensus: NetScore = Σ(w·s·c)/Σw - Pen  │
                                 │   • Survival Ledger: Health Pool, Decay, Sortino       │
                                 │   • Deterministic Risk Governor: Daily Cap, Max DD,    │
                                 │     dynamic position sizing ($0.25%-1.0%), Spread Check│
                                 └──────────────────────────┬─────────────────────────────┘
                                                            │ Approved Trade Ticket (Deterministic)
                                                            ▼
                                 ┌────────────────────────────────────────────────────────┐
                                 │       4. Execution & Trade Lifecycle Engine            │
                                 │   • Pluggable Bridges: Paper / MetaTrader 5 / CCXT     │
                                 │   • Active Tick Manager: Break-even +1R, TP1 50% split │
                                 │   • Post-Trade Attribution & Agent Health Feedback     │
---

## Key Features

1. **Enclosed Darwinian Economic Loop (`SurvivalLedger`)**:
   - Each specialist agent holds an internal **Health Pool** starting at `100.0 HP` and pays an **Idle Decay** per cycle.
   - Profitable trades reward voting agents with $+(\text{Realized R} \times \text{Confidence} \times 10.0)$.
   - Losing trades penalize wrong high-confidence calls heavily with $-(\vert\text{Realized R}\vert \times \text{Confidence} \times 15.0)$.
   - Dynamic voting weights ($0.0\text{x} \dots 2.0\text{x}$) modulate based on health and rolling Sortino ratio.
   - Demotion to `PROBATION` ($0.25\text{x}$) or `ARCHIVED` ($0.0\text{x}$) with auto-spawning of **Mutated Shadow Clones**.

2. **Parallel Specialist Swarm with Adversarial Challenge**:
   - **Macro Agent**: Global regime bias, catalysts, and `EVENT_LOCKOUT`.
   - **Technical Agent**: Liquidity sweeps, EMAs, RSI, ATR, and invalidation stop levels.
   - **Microstructure Agent**: Spread expansion ratios and optimal order routing (`LIMIT` vs `MARKET`).
   - **Devil's Advocate**: Detects confirmation bias, computes `risk_penalty` ($0.0 \dots 0.5$), and issues emergency vetos.

3. **Deterministic Hard Risk Gate (`RiskGovernor`)**:
   - **Daily Drawdown Limit**: Halts entries if daily equity drop $\ge 2.5\%$.
   - **Total Drawdown Limit**: Enters `SAFE_MODE` if peak-to-trough drop $\ge 8\%$.
   - **Dynamic Sizing**: Calculates exact lot size based on Stop Loss distance and dynamic risk ($0.25\% \dots 1.0\%$).
   - **Spread Filter**: Rejects entries if spread $> 1.5\times$ rolling median.

4. **Zero-Latency Active Lifecycle Management (`TradeLifecycleManager`)**:
   - Automatic Break-Even move at $+1.0\text{R}$.
   - Automatic $50\%$ partial scale-out at `TP1`.
   - ATR trailing stop for remaining runner ($50\%$) towards `TP2`.

---

## Quickstart Guide

### 1. Run the Web Server & Dashboard
```bash
python -m uvicorn aegis.api.app:app --host 127.0.0.1 --port 8000 --reload
```
Open your browser at `http://127.0.0.1:8000` to access the real-time UI.

### 2. Run Live Paper Trading Simulation
```bash
python scripts/run_paper.py
```

### 3. Run Historical Replay Backtest
```bash
python scripts/backtest_replay.py
```

### 4. Run Automated Test Suite
```bash
python -m pytest tests/ -v
```

                                 └────────────────────────────────────────────────────────┘
```
