import pytest
from aegis.consensus.engine import ConsensusEngine
from aegis.survival.ledger import SurvivalLedger
from aegis.schemas.advisory import StanceEnum, MacroRegimeEnum, AdversarialAdvisory


def test_consensus_unanimous_long():
    ledger = SurvivalLedger()
    engine = ConsensusEngine(ledger)

    advisories = {
        "agent_macro_v1": {"stance": "LONG", "confidence": 0.8, "regime": "RISK_ON"},
        "agent_technical_v1": {"stance": "LONG", "confidence": 0.85},
        "agent_microstructure_v1": {"stance": "LONG", "confidence": 0.9},
    }

    adv_adv = AdversarialAdvisory(
        cycle_id="test_cycle",
        agent_id="agent_adversarial_v1",
        counter_thesis="Minor resistance overhead",
        risk_penalty=0.05,
        should_veto=False,
        reasoning_summary="Slight penalty",
    )

    net_score, stance, is_actionable, reason, audit = engine.compute_consensus(advisories, adv_adv)

    assert stance == StanceEnum.LONG
    assert is_actionable is True
    assert net_score >= 0.65
    assert audit["risk_penalty"] == 0.05


def test_consensus_macro_lockout():
    ledger = SurvivalLedger()
    engine = ConsensusEngine(ledger)

    advisories = {
        "agent_macro_v1": {"stance": "LONG", "confidence": 0.8, "regime": "EVENT_LOCKOUT", "lockout_active": True},
        "agent_technical_v1": {"stance": "LONG", "confidence": 0.9},
    }

    net_score, stance, is_actionable, reason, audit = engine.compute_consensus(advisories)
    assert is_actionable is False
    assert "Macro event lockout" in reason


def test_consensus_adversarial_veto():
    ledger = SurvivalLedger()
    engine = ConsensusEngine(ledger)

    advisories = {
        "agent_technical_v1": {"stance": "LONG", "confidence": 0.9},
    }

    adv_adv = AdversarialAdvisory(
        cycle_id="test_cycle",
        agent_id="agent_adversarial_v1",
        counter_thesis="Dangerous liquidity trap",
        risk_penalty=0.4,
        should_veto=True,
        reasoning_summary="Veto triggered",
    )

    net_score, stance, is_actionable, reason, audit = engine.compute_consensus(advisories, adv_adv)
    assert is_actionable is False
    assert "Devil's Advocate vetoed" in reason
