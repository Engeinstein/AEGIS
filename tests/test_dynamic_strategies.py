import os
import shutil
import pytest
import pandas as pd
from aegis.core.orchestrator import AegisOrchestrator
from aegis.core.strategy_engine import StrategyEngine

TEST_STRATEGY_CODE = """
class DynamicTestStrategy:
    id = "dynamic_test_strat"
    name = "Dynamic Test Strat"
    tag = "Test"
    regime = "ANY"

    def evaluate(self, df, prev, latest) -> dict:
        is_buy = True
        return {
            "is_trigger": True,
            "direction": "buy",
            "conditions": {"test_rule": True},
            "rules": ["[✓] Test rule passed successfully"]
        }
"""

def test_dynamic_strategy_loading_and_evaluation():
    # Setup orchestrator and engine
    orch = AegisOrchestrator()
    engine = StrategyEngine(orchestrator=orch)

    # Resolve strategies directory
    strategies_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "aegis", "core", "strategies")
    os.makedirs(strategies_dir, exist_ok=True)
    
    test_filepath = os.path.join(strategies_dir, "test_dynamic_strat_file.py")
    
    # Write the dynamic test strategy code to the directory
    try:
        with open(test_filepath, "w", encoding="utf-8") as f:
            f.write(TEST_STRATEGY_CODE)
            
        # Create mock DataFrame for evaluation
        # Need enough rows to satisfy MT5 copy rates checks inside evaluate_all if we were calling it directly,
        # but let's test that evaluate_all does not fail and correctly executes our class if called.
        # Wait, evaluate_all connects to MT5 which might fail in some test environments,
        # but since MT5 initialized failure defaults gracefully, let's see how it behaves.
        
        # Let's verify our custom strategy loads and evaluates correctly.
        # To do this safely and cleanly without needing MT5 active connection,
        # we can mock mt5 initialize/symbol_select and copy_rates_from_pos in the test!
        import MetaTrader5 as mt5
        original_init = mt5.initialize
        original_select = mt5.symbol_select
        original_copy = mt5.copy_rates_from_pos
        
        mt5.initialize = lambda: True
        mt5.symbol_select = lambda sym, select: True
        
        # Mock 200 rates
        import numpy as np
        mock_rates = np.array(
            [(i * 60, 2640.0, 2645.0, 2638.0, 2642.0, 1000, 10, 50) for i in range(200)],
            dtype=[('time', '<i8'), ('open', '<f8'), ('high', '<f8'), ('low', '<f8'), ('close', '<f8'), ('tick_volume', '<i8'), ('spread', '<i4'), ('real_volume', '<i8')]
        )
        mt5.copy_rates_from_pos = lambda sym, tf, start, count: mock_rates
        
        try:
            res = engine.evaluate_all("XAUUSD")
            
            # Assertions
            assert "strategies" in res
            assert "setups" in res
            
            # Verify that our dynamic_test_strat was successfully run and is inside strategies list!
            dynamic_strat = next((s for s in res["strategies"] if s["id"] == "dynamic_test_strat"), None)
            assert dynamic_strat is not None, "Dynamic custom strategy was not discovered or run"
            assert dynamic_strat["name"] == "Dynamic Test Strat"
            assert dynamic_strat["tag"] == "Test"
            assert dynamic_strat["regime"] == "ANY"
            assert "Test rule passed successfully" in "".join(dynamic_strat["rules"])
            
            # Verify that the trigger direction resulted in a valid buy setup ticket!
            test_setup = next((s for s in res["setups"] if s["strategy"] == "Dynamic Test Strat"), None)
            assert test_setup is not None, "Dynamic custom strategy failed to generate setup ticket"
            assert test_setup["direction"] == "Buy"
            
        finally:
            # Restore MT5
            mt5.initialize = original_init
            mt5.symbol_select = original_select
            mt5.copy_rates_from_pos = original_copy
            
    finally:
        # Cleanup test file
        if os.path.exists(test_filepath):
            os.remove(test_filepath)
            
        # Clean up compiled bytecode
        cache_dir = os.path.join(strategies_dir, "__pycache__")
        if os.path.exists(cache_dir):
            shutil.rmtree(cache_dir)
