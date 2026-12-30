with open('aegis/dashboard/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

import re

new_func = '''    async function fetchStrategies() {
      const symbol = document.getElementById('input-symbol') ? document.getElementById('input-symbol').value : 'XAUUSD.ecn';
      try {
        const res = await fetch(/api/v1/strategies/status?symbol=\);
        const data = await res.json();
        const strats = data.strategies || [];
        const setups = data.setups || [];
        
        const setupsContainer = document.getElementById('strategy-setups-list');
        if (setupsContainer) {
          if (setups.length === 0) {
             setupsContainer.innerHTML = '<div class="text-zinc-600 text-[11px] uppercase font-bold py-2 tracking-tighter">NO VALID SETUP — AWAITING CONFLUENCE</div>';
          } else {
             setupsContainer.innerHTML = setups.map(s => {
               const isBuy = s.direction === 'BUY' || s.direction === 'Buy';
               const dirColor = isBuy ? 'text-emerald-400' : 'text-rose-400';
               return \
                 <div class="bg-zinc-800 p-3 rounded border border-zinc-700 font-mono text-xs space-y-1.5 shadow-sm">
                   <div class="flex items-center justify-between border-b border-zinc-700 pb-1 mb-1">
                     <span class="font-bold text-white tracking-wide">?? \ <span class="\">\</span></span>
                     <span class="text-[9px] text-zinc-400 uppercase">\</span>
                   </div>
                   <div class="text-zinc-300 font-bold">ZONE: \ – \</div>
                   <div class="text-zinc-500">??????????????????</div>
                   <div class="text-rose-400 font-bold">?? STOP LOSS: \</div>
                   <div class="text-emerald-400 font-bold">?? TAKE PROFIT</div>
                   <div class="text-emerald-300 ml-3">? TP1: \</div>
                   <div class="text-emerald-300 ml-3">? TP2: \</div>
                 </div>
               \;
             }).join('');
          }
        }

        const container = document.getElementById('strategies-container');
        if (container) {
          container.innerHTML = strats.map(s => {
            const rulesList = s.rules.map(r => {
              const checked = r.includes('[?]');
              const clr = checked ? 'text-emerald-700 font-semibold' : 'text-zinc-500';
              return \<li class="flex items-start space-x-2"><span class="\">\</span></li>\;
            }).join('');

            const sigClr = s.signal === 'BUY SETUP'
              ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
              : (s.signal === 'SELL SETUP' ? 'bg-rose-50 text-rose-800 border-rose-300' 
                 : (s.signal.includes('WATCHING') ? 'bg-amber-50 text-amber-800 border-amber-300' 
                 : 'bg-[#F4F0E8] text-zinc-700 border-[#E2DBD0]'));

            return \
              <div class="bg-[#FFFDF9] border border-[#E2DBD0] rounded-lg p-4 shadow-sm flex flex-col justify-between space-y-3">
                <div class="flex items-start justify-between border-b border-[#E2DBD0] pb-2.5">
                  <div>
                    <h4 class="font-bold text-zinc-900 text-sm tracking-tight font-mono">\</h4>
                    <span class="text-[10px] text-zinc-500 font-mono">\</span>
                  </div>
                  <span class="px-1.5 py-0.5 rounded text-[9px] bg-[#EFEAE0] text-zinc-600 border border-[#E2DBD0] font-bold font-mono">REGIME: \</span>
                </div>

                <div class="py-1.5 px-3 rounded border font-bold text-center font-mono text-xs tracking-wide \">
                  \
                </div>

                <div class="bg-[#F4F0E8] p-2.5 rounded border border-[#E2DBD0] font-mono text-xs space-y-1.5">
                  <div class="flex justify-between text-[11px]">
                    <span class="text-zinc-600">Live Session PnL:</span>
                    <strong class="text-zinc-900">\ (\ trades)</strong>
                  </div>
                </div>

                <div class="space-y-1 pt-1">
                  <h5 class="text-[10px] uppercase font-bold tracking-wider text-zinc-500 font-mono">// Live Conditions</h5>
                  <ul class="text-[10px] space-y-1 font-mono">
                    \
                  </ul>
                </div>
              </div>
            \;
          }).join('');
        }
      } catch (err) {
        console.error('Fetch strategies error:', err);
      }
    }'''

# Replace from '    async function fetchStrategies() {' to '      console.error('Fetch strategies error:', err);\n      }\n    }'
pattern = re.compile(r'    async function fetchStrategies\(\) \{.*?\n    \}', re.DOTALL)
new_content = re.sub(pattern, new_func, content)

with open('aegis/dashboard/index.html', 'w', encoding='utf-8') as f:
    f.write(new_content)
