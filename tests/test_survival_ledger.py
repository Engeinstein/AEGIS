import pytest
from aegis.survival.ledger import SurvivalLedger
from aegis.schemas.survival import AgentStatus


def test_survival_ledger_initialization():
    ledger = SurvivalLedger()
    records = ledger.get_all_records()
    assert len(records) >= 4
    for aid, rec in records.items():
        assert rec.health == 100.0
        assert rec.status == AgentStatus.ACTIVE
        assert rec.weight == 1.0


def test_survival_ledger_reward_attribution():
    ledger = SurvivalLedger()
    advisories = {
        "agent_technical_v1": {"stance": "LONG", "confidence": 0.8},
        "agent_macro_v1": {"stance": "SHORT", "confidence": 0.9},
    }

    # Trade won on BUY with +2.0R
    ledger.attribute_trade_outcome(
        winning_side="BUY",
        realized_r_multiple=2.0,
        realized_pnl_usd=500.0,
        agent_advisories=advisories,
        is_win=True,
    )

    tech_rec = ledger.get_agent_record("agent_technical_v1")
    macro_rec = ledger.get_agent_record("agent_macro_v1")

    # Technical should gain health (100 + 2.0 * 0.8 * 10 = 116)
    assert tech_rec.health > 100.0
    assert tech_rec.winning_trades == 1

    # Macro should lose health (wrong high confidence)
    assert macro_rec.health < 100.0
    assert macro_rec.losing_trades == 1


def test_survival_ledger_idle_decay():
    ledger = SurvivalLedger()
    initial_health = ledger.get_agent_record("agent_technical_v1").health
    ledger.apply_idle_decay(["agent_technical_v1"])
    new_health = ledger.get_agent_record("agent_technical_v1").health
    assert new_health < initial_health
