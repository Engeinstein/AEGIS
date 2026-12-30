import sys, re

with open('aegis/dashboard/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

new_func = """    async function fetchStrategies() {
      const symbol = document.getElementById('input-symbol') ? document.getElementById('input-symbol').value : 'XAUUSD.ecn';
      try {
        const res = await fetch(`/api/v1/strategies/status?symbol=${symbol}`);
        const data = await res.json();
        
        // Backward compatibility if API still returns array or new object structure
        const strats = data.strategies || data || [];
        const setups = data.setups || [];
        
        const setupsContainer = document.getElementById('strategy-setups-list');
        if (setupsContainer) {
          if (setups.length === 0) {
             setupsContainer.innerHTML = '<div class="text-zinc-600 text-[11px] uppercase font-bold py-2 tracking-tighter">NO VALID SETUP — AWAITING CONFLUENCE</div>';
          } else {
             setupsContainer.innerHTML = setups.map(s => {
               const isBuy = s.direction.toUpperCase() === 'BUY';
               const dirColor = isBuy ? 'text-emerald-400' : 'text-rose-400';
               return `
                 <div class="bg-zinc-800 p-3 rounded border border-zinc-700 font-mono text-xs space-y-1.5 shadow-sm">
                   <div class="flex items-center justify-between border-b border-zinc-700 pb-1 mb-1">
                     <span class="font-bold text-white tracking-wide">🎯 ${s.symbol} <span class="${dirColor}">${s.direction}</span></span>
                     <span class="text-[9px] text-zinc-400 uppercase">${s.strategy}</span>
                   </div>
                   <div class="text-zinc-300 font-bold">ZONE: ${s.zone_high.toFixed(2)} – ${s.zone_low.toFixed(2)}</div>
                   <div class="text-zinc-500">━━━━━━━━━━━━━━━━━━</div>
                   <div class="text-rose-400 font-bold">🛑 STOP LOSS: ${s.stop_loss.toFixed(2)}</div>
                   <div class="text-emerald-400 font-bold">💰 TAKE PROFIT</div>
                   <div class="text-emerald-300 ml-3">✅ TP1: ${s.tp1.toFixed(2)}</div>
                   <div class="text-emerald-300 ml-3">✅ TP2: ${s.tp2.toFixed(2)}</div>
                 </div>
               `;
             }).join('');
          }
        }

        const container = document.getElementById('strategies-container');
        if (container) {
          container.innerHTML = strats.map(s => {
            const rulesList = s.rules.map(r => {
              const checked = r.includes('[✓]') || r.includes('[[✓]]') || r.includes('âœ“');
              const clr = checked ? 'text-emerald-700 font-bold' : 'text-zinc-500';
              let cleanR = r.replace(/\\[\\[/g, '[').replace(/\\]\\]/g, ']').replace(/âœ“/g, '✓').replace(/Ã—/g, '×').replace(/\[✓\]/g, '✓').replace(/\[×\]/g, '×').replace(/\[\[/g, '[').replace(/\]\]/g, ']');
              return `<li class="flex items-start space-x-2"><span class="${clr} leading-relaxed">${cleanR}</span></li>`;
            }).join('');

            const sigClr = s.signal === 'BUY SETUP'
              ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
              : (s.signal === 'SELL SETUP' ? 'bg-rose-50 text-rose-800 border-rose-300' 
                 : (s.signal.includes('WATCHING') ? 'bg-amber-50 text-amber-800 border-amber-300' 
                 : 'bg-[#F4F0E8] text-zinc-700 border-[#E2DBD0]'));

            return `
              <div class="bg-[#FFFDF9] border border-[#E2DBD0] rounded-lg p-4 shadow-sm flex flex-col justify-between space-y-3">
                <div class="flex items-start justify-between border-b border-[#E2DBD0] pb-2.5">
                  <div>
                    <h4 class="font-bold text-zinc-900 text-sm tracking-tight font-mono">${s.name}</h4>
                    <span class="text-[10px] text-zinc-500 font-mono">${s.tag}</span>
                  </div>
                  <span class="px-1.5 py-0.5 rounded text-[9px] bg-[#EFEAE0] text-zinc-600 border border-[#E2DBD0] font-bold font-mono uppercase">REGIME: ${s.regime || 'ANY'}</span>
                </div>

                <div class="py-1.5 px-3 rounded border font-bold text-center font-mono text-xs tracking-wide ${sigClr}">
                  ${s.signal}
                </div>

                <div class="bg-[#F4F0E8] p-2.5 rounded border border-[#E2DBD0] font-mono text-xs space-y-1.5">
                  <div class="flex justify-between text-[11px]">
                    <span class="text-zinc-600">Live Session Metrics:</span>
                    <strong class="text-zinc-900">${s.live_trades || 0} live trades · ${s.live_pnl || '$0.00'}</strong>
                  </div>
                </div>

                <div class="space-y-1 pt-1">
                  <h5 class="text-[10px] uppercase font-bold tracking-wider text-zinc-500 font-mono">// Live Condition Checks</h5>
                  <ul class="text-[10px] space-y-1 font-mono">
                    ${rulesList}
                  </ul>
                </div>
              </div>
            `;
          }).join('');
        }
      } catch (err) {
        console.error('Fetch strategies error:', err);
      }
    }"""

pattern = re.compile(r'    async function fetchStrategies\(\) \{.*?\n    \}', re.DOTALL)
new_content = re.sub(pattern, lambda m: new_func, content)

with open('aegis/dashboard/index.html', 'w', encoding='utf-8') as f:
    f.write(new_content)
