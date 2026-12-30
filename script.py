with open('aegis/api/routes.py', 'r', encoding='utf-8') as f:
    content = f.read()

import re

new_func = '''@router.get("/strategies/status")
async def get_strategies_status(
    symbol: str = "XAUUSD.ecn",
    orch: AegisOrchestrator = Depends(get_orchestrator),
):
    from aegis.core.strategy_engine import StrategyEngine
    engine = StrategyEngine(orchestrator=orch)
    return engine.evaluate_all(symbol)
'''

# Use regex to replace the old function up to the end of the return list
pattern = re.compile(r'@router\.get\("/strategies/status"\)\nasync def get_strategies_status\(.*?\n        \}\n    \]', re.DOTALL)
new_content = re.sub(pattern, new_func, content)

with open('aegis/api/routes.py', 'w', encoding='utf-8') as f:
    f.write(new_content)
