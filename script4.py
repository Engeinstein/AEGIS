with open('aegis/core/strategy_engine.py', 'r', encoding='utf-8') as f:
    text = f.read()

import re
text = re.sub(r'        return \{\"setups\": actionable_setups, \"strategies\": strategies\}.*', '        return {\"setups\": actionable_setups, \"strategies\": strategies}', text, flags=re.DOTALL)

with open('aegis/core/strategy_engine.py', 'w', encoding='utf-8') as f:
    f.write(text)
