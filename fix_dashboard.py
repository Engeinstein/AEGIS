html_content = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AEGIS Trading Terminal</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://unpkg.com/lucide@latest"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <script>
    tailwind.config = {
      theme: {
        extend: {
          colors: {
            canvas: "#F6F3EC",
            surface: "#FFFDF9",
            border: "#E2DBD0",
            ink: "#18181B",
            inkSec: "#52525B",
            primary: {
              50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe', 300: '#93c5fd', 400: '#60a5fa', 500: '#3b82f6', 600: '#2563eb', 700: '#1d4ed8', 800: '#1e40af', 900: '#1e3a8a', 950: '#172554',
            }
          },
          fontFamily: {
            sans: ['Inter', 'sans-serif'],
            mono: ['"JetBrains Mono"', 'monospace'],
          }
        }
      }
    }
  </script>
  <style>
    body { background-color: #F6F3EC; color: #18181B; }
    .card { background-color: #FFFDF9; border: 1px solid #E2DBD0; border-radius: 0.75rem; box-shadow: 0 1px 2px rgba(0,0,0,0.02); }
    .tabular { font-variant-numeric: tabular-nums; font-family: "JetBrains Mono", monospace; }
    /* Scrollbar */
    ::-webkit-scrollbar { width: 4px; height: 4px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #E2DBD0; border-radius: 4px; }
  </style>
</head>
<body class="flex h-screen overflow-hidden text-sm font-sans antialiased">
  
  <!-- Sidebar -->
  <aside class="w-64 flex-shrink-0 border-r border-border bg-surface flex flex-col justify-between h-full z-20">
    <div>
      <div class="h-16 border-b border-border flex items-center px-6 gap-3">
        <div class="bg-primary-600 text-white p-1.5 rounded-lg"><i data-lucide="shield" class="w-5 h-5"></i></div>
        <div>
          <h1 class="font-bold tracking-widest text-base leading-tight">AEGIS</h1>
          <div class="text-[9px] text-inkSec uppercase font-mono tracking-widest">Trading Terminal</div>
        </div>
      </div>
      <nav class="p-4 space-y-1">
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 bg-primary-50 text-primary-600 rounded-lg font-medium"><i data-lucide="layout-dashboard" class="w-4 h-4"></i> Dashboard</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="bar-chart-2" class="w-4 h-4"></i> Markets</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="activity" class="w-4 h-4"></i> Signals</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="cpu" class="w-4 h-4"></i> AI Copilot</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="newspaper" class="w-4 h-4"></i> News</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="briefcase" class="w-4 h-4"></i> Portfolio</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2.5 hover:bg-canvas rounded-lg text-inkSec font-medium transition-colors"><i data-lucide="shield-check" class="w-4 h-4"></i> Risk</a>
      </nav>
    </div>
    
    <div class="p-4">
      <div class="card p-4 bg-gradient-to-br from-surface to-canvas">
         <div class="flex items-center gap-2 mb-2 text-primary-600">
           <i data-lucide="zap" class="w-4 h-4"></i><span class="text-xs font-bold uppercase tracking-wider">AEGIS PRO</span>
         </div>
         <p class="text-[10px] text-inkSec mb-3">Advanced AI insights unlocked.</p>
         <div class="flex justify-between text-[9px] text-inkSec font-mono uppercase mb-1">
            <span id="sidebar-dd-text">0.0% DD</span><span>2.5% MAX</span>
         </div>
         <div class="w-full bg-border h-1.5 rounded-full overflow-hidden mb-4"><div id="sidebar-dd-bar" class="bg-primary-500 h-full w-0 transition-all"></div></div>
         
         <div class="flex items-center justify-between border-t border-border pt-3">
            <div class="flex items-center gap-2">
              <span class="relative flex h-2 w-2"><span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-500 opacity-75"></span><span class="relative inline-flex rounded-full h-2 w-2 bg-green-500"></span></span>
              <span class="text-[10px] font-mono text-ink">SYSTEM LIVE</span>
            </div>
            <div class="text-[10px] tabular text-inkSec" id="clock">00:00 UTC</div>
         </div>
      </div>
    </div>
  </aside>

  <!-- Main Content -->
  <div class="flex-1 flex flex-col h-full overflow-hidden bg-canvas">
    
    <!-- Top Header -->
    <header class="h-16 border-b border-border bg-surface flex items-center justify-between px-6 shrink-0 z-10">
      <div class="relative w-96">
        <i data-lucide="search" class="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-inkSec"></i>
        <input type="text" placeholder="Search markets, assets, news..." class="w-full bg-canvas border border-border rounded-lg pl-9 pr-4 py-2 text-xs focus:outline-none focus:border-primary-500 transition-colors">
      </div>
      <div class="flex items-center gap-5">
        <button class="flex items-center gap-2 px-3 py-1.5 bg-primary-600 hover:bg-primary-700 text-white rounded-lg transition-colors shadow-sm">
          <i data-lucide="cpu" class="w-4 h-4"></i><span class="text-xs font-bold tracking-wide">AI Copilot</span>
        </button>
        <div class="flex items-center gap-4 text-inkSec border-x border-border px-5">
          <div class="relative cursor-pointer hover:text-ink"><i data-lucide="bell" class="w-4 h-4"></i><span class="absolute -top-1 -right-1 w-2 h-2 bg-red-500 rounded-full"></span></div>
          <i data-lucide="mail" class="w-4 h-4 cursor-pointer hover:text-ink"></i>
          <i data-lucide="settings" class="w-4 h-4 cursor-pointer hover:text-ink"></i>
        </div>
        <div class="flex items-center gap-3">
          <div class="w-8 h-8 rounded-full bg-primary-100 text-primary-600 flex items-center justify-center text-xs font-bold border border-primary-200">TK</div>
        </div>
      </div>
    </header>
    
    <!-- Dashboard Body -->
    <main class="flex-1 overflow-y-auto p-6 flex flex-col gap-6">
      
      <!-- Top Stats Row -->
      <div class="grid grid-cols-4 gap-4 shrink-0">
         <div class="card p-4">
           <div class="text-xs text-inkSec mb-1 font-medium">Total Portfolio</div>
           <div class="text-2xl font-bold tabular text-ink mb-1" id="val-equity">---</div>
           <div class="text-[10px] text-inkSec flex justify-between items-center">
              <span class="text-green-600 bg-green-50 px-1.5 py-0.5 rounded flex items-center gap-1"><i data-lucide="trending-up" class="w-3 h-3"></i> LIVE</span>
              <span>Peak: <span id="val-peak-equity" class="tabular">---</span></span>
           </div>
         </div>
         <div class="card p-4">
           <div class="text-xs text-inkSec mb-1 font-medium">Swarm Health</div>
           <div class="text-2xl font-bold tabular text-ink mb-1" id="val-health">--- HP</div>
           <div class="text-[10px] text-inkSec flex justify-between items-center">
              <span id="val-agents-count">Active Agents: -</span>
           </div>
         </div>
         <div class="card p-4">
           <div class="text-xs text-inkSec mb-1 font-medium">NetScore</div>
           <div class="text-2xl font-bold tabular text-primary-600 mb-1" id="val-netscore-top">0.00</div>
           <div class="text-[10px] text-inkSec flex justify-between items-center">
              <span>Threshold: &plusmn;0.65</span>
           </div>
         </div>
         <div class="card p-4">
           <div class="text-xs text-inkSec mb-1 font-medium">Risk Status</div>
           <div class="text-2xl font-bold tabular text-ink mb-1" id="val-risk-status">ACTIVE</div>
           <div class="text-[10px] text-inkSec flex justify-between items-center">
              <span>Max DD: 2.5%</span>
           </div>
         </div>
      </div>
      
      <!-- Chart & Copilot Row -->
      <div class="flex gap-4 min-h-[400px]">
        
        <!-- Chart Column -->
        <div class="card p-5 flex-1 flex flex-col">
          <div class="flex justify-between items-start mb-4">
             <div class="flex items-center gap-3">
               <div class="w-10 h-10 rounded-full bg-yellow-50 flex items-center justify-center text-yellow-600"><i data-lucide="coins" class="w-5 h-5"></i></div>
               <div>
                 <div class="font-bold text-base leading-tight flex items-center gap-2" id="chart-symbol">XAU/USD <span class="text-xs text-inkSec font-normal">Gold / US Dollar</span></div>
                 <div class="text-2xl font-bold tabular leading-tight text-ink mt-1" id="chart-price-label">$---</div>
               </div>
             </div>
             <div class="flex gap-1 text-xs font-mono">
               <button class="px-3 py-1.5 bg-canvas text-inkSec hover:bg-border rounded transition-colors">1H</button>
               <button class="px-3 py-1.5 bg-primary-50 text-primary-600 font-bold border border-primary-200 rounded">4H</button>
               <button class="px-3 py-1.5 bg-canvas text-inkSec hover:bg-border rounded transition-colors">1D</button>
               <button class="px-3 py-1.5 bg-canvas text-inkSec hover:bg-border rounded transition-colors">1W</button>
             </div>
          </div>
          <div class="flex-1 relative w-full mt-2 min-h-[250px]"><canvas id="mainChart"></canvas></div>
        </div>
        
        <!-- AI Insight Column -->
        <div class="card w-[320px] p-5 flex flex-col shrink-0">
          <h3 class="font-bold text-sm mb-5 text-ink flex items-center gap-2"><i data-lucide="cpu" class="w-4 h-4 text-primary-600"></i> AI Market Insight</h3>
          
          <div class="flex justify-between items-center mb-6">
             <div>
               <div class="text-[10px] text-inkSec uppercase tracking-wider font-bold mb-1">Market Bias</div>
               <div class="font-bold text-2xl uppercase text-primary-600" id="insight-bias">NEUTRAL</div>
               <div class="text-[10px] text-inkSec mt-1" id="insight-conf-text">0% Confidence</div>
             </div>
             <div class="relative w-16 h-16">
               <svg class="w-16 h-16 transform -rotate-90" viewBox="0 0 100 100">
                 <circle class="text-canvas stroke-current" stroke-width="8" cx="50" cy="50" r="40" fill="transparent"></circle>
                 <circle id="insight-conf-ring" class="text-primary-500 stroke-current transition-all duration-500" stroke-width="8" stroke-linecap="round" cx="50" cy="50" r="40" fill="transparent" stroke-dasharray="251.2" stroke-dashoffset="251.2"></circle>
               </svg>
               <div class="absolute inset-0 flex items-center justify-center text-[11px] font-bold tabular text-ink" id="insight-conf-val">0%</div>
             </div>
          </div>
          
          <div class="space-y-4 flex-1 overflow-y-auto pr-2 text-sm" id="insight-details">
             <div class="text-xs text-inkSec italic">Awaiting AI scan...</div>
          </div>
          
          <button class="w-full py-2.5 mt-4 bg-primary-50 hover:bg-primary-100 text-primary-600 border border-primary-200 text-xs font-bold rounded-lg transition-colors flex justify-center items-center gap-2">
             View Full Analysis <i data-lucide="arrow-right" class="w-3 h-3"></i>
          </button>
        </div>
        
      </div>
      
      <!-- Bottom Grid (Signals, Positions, News) -->
      <div class="grid grid-cols-3 gap-4 shrink-0">
        
        <!-- Open Positions -->
        <div class="card p-5 flex flex-col col-span-2 min-h-[300px]">
          <div class="flex justify-between items-center mb-4">
             <h3 class="font-bold text-sm text-ink flex items-center gap-2"><i data-lucide="briefcase" class="w-4 h-4 text-inkSec"></i> Active Positions</h3>
          </div>
          <div class="flex-1 overflow-y-auto">
            <table class="w-full text-left border-collapse">
              <thead class="bg-canvas border-y border-border sticky top-0">
                <tr>
                  <th class="py-2 px-3 text-[10px] font-bold text-inkSec uppercase tracking-wider">Symbol</th>
                  <th class="py-2 px-3 text-[10px] font-bold text-inkSec uppercase tracking-wider">Side</th>
                  <th class="py-2 px-3 text-[10px] font-bold text-inkSec uppercase tracking-wider">Size</th>
                  <th class="py-2 px-3 text-[10px] font-bold text-inkSec uppercase tracking-wider">Entry</th>
                  <th class="py-2 px-3 text-[10px] font-bold text-inkSec uppercase tracking-wider text-right">Unrealized P/L</th>
                </tr>
              </thead>
              <tbody id="list-positions" class="divide-y divide-border">
                 <tr><td colspan="5" class="py-4 text-center text-xs text-inkSec italic">No active positions.</td></tr>
              </tbody>
            </table>
          </div>
        </div>
        
        <!-- Fundamentals / News -->
        <div class="card p-5 flex flex-col min-h-[300px]">
          <div class="flex justify-between items-center mb-4">
             <h3 class="font-bold text-sm text-ink flex items-center gap-2"><i data-lucide="newspaper" class="w-4 h-4 text-inkSec"></i> News & Sentiment</h3>
             <span class="text-[10px] text-primary-600 font-bold cursor-pointer hover:underline uppercase tracking-wider">View All</span>
          </div>
          <div class="space-y-4 overflow-y-auto flex-1 pr-2" id="list-fundamentals">
             <div class="text-xs text-inkSec italic">Awaiting macro data...</div>
          </div>
        </div>
        
      </div>
  
    </main>
  </div>

  <script>
    lucide.createIcons();
    const fmtUSD = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
    const state = { equity: 0, peak_equity: 0, agents: {}, pending_tickets: {}, open_positions: [], fundamentals: { events: [], news: [], macro: [] }, chart_labels: [], chart_price: [], chart_netscore: [] };
    
    Chart.defaults.font.family = '"JetBrains Mono", monospace';
    Chart.defaults.color = "#52525B";
    let mainChart;

    function initChart() {
      const ctx = document.getElementById("mainChart").getContext("2d");
      mainChart = new Chart(ctx, {
        type: "line",
        data: {
          labels: state.chart_labels,
          datasets: [
            { label: "Price", data: state.chart_price, borderColor: "#18181B", backgroundColor: "transparent", yAxisID: "y", borderWidth: 2, pointRadius: 0, tension: 0.1 },
            { label: "NetScore", data: state.chart_netscore, borderColor: "#3B82F6", backgroundColor: "rgba(59, 130, 246, 0.1)", yAxisID: "y1", borderWidth: 1.5, fill: true, pointRadius: 0, stepped: true }
          ]
        },
        options: {
          responsive: true, maintainAspectRatio: false,
          interaction: { mode: "index", intersect: false },
          scales: {
            x: { grid: { display: false } },
            y: { type: "linear", display: true, position: "right", grid: { color: "#E2DBD0", borderDash: [2, 4] } },
            y1: { type: "linear", display: false, min: -1.5, max: 1.5 }
          },
          plugins: { legend: { display: false }, tooltip: { backgroundColor: "#FFFDF9", titleColor: "#18181B", bodyColor: "#52525B", borderColor: "#E2DBD0", borderWidth: 1 } }
        }
      });
    }

    function updatePendingTickets() {
       let html = "";
       for(let id in state.pending_tickets) {
           let t = state.pending_tickets[id];
           html += <div class="p-3 bg-primary-50 rounded-lg border border-primary-200 mb-2">
             <div class="flex justify-between items-center mb-1"><span class="font-bold text-[11px] uppercase text-ink"> </span><span class="text-[9px] text-primary-600 bg-primary-100 px-1.5 py-0.5 rounded border border-primary-200 font-bold">PENDING</span></div>
             <div class="text-[10px] text-inkSec tabular mb-2">RR: </div>
             <div class="flex gap-2">
               <button class="flex-1 py-1.5 bg-green-600 text-white text-[10px] rounded font-bold hover:bg-green-700 transition-colors" onclick="fetch('/api/v1/trade/approve/'+id, {method: 'POST'})">APPROVE</button>
               <button class="flex-1 py-1.5 bg-red-600 text-white text-[10px] rounded font-bold hover:bg-red-700 transition-colors" onclick="fetch('/api/v1/trade/reject/'+id, {method: 'POST'})">REJECT</button>
             </div>
           </div>;
       }
       if(!html) html = <div class="text-xs text-inkSec italic">AI actively monitoring markets for entry conditions...</div>;
       document.getElementById("insight-details").innerHTML = html;
    }

    function renderUI() {
      document.getElementById("val-equity").textContent = fmtUSD.format(state.equity);
      document.getElementById("val-peak-equity").textContent = fmtUSD.format(state.peak_equity);
      const dd = state.peak_equity > 0 ? ((state.peak_equity - state.equity) / state.peak_equity) * 100 : 0;
      document.getElementById("sidebar-dd-text").textContent = dd.toFixed(2) + "% DD";
      document.getElementById("sidebar-dd-bar").style.width = Math.min(100, (dd / 2.5) * 100) + "%";
      
      let sumHp = 0, count = 0;
      for(let k in state.agents) { sumHp += state.agents[k].health_pool; count++; }
      document.getElementById("val-health").textContent = count > 0 ? (sumHp / count).toFixed(1) + " HP" : "--- HP";
      document.getElementById("val-agents-count").textContent = 'Active Agents: ' + count;
      
      const ns = state.chart_netscore.length > 0 ? state.chart_netscore[state.chart_netscore.length-1] : 0;
      const nsText = ns > 0 ? "+" + ns.toFixed(2) : ns.toFixed(2);
      document.getElementById("val-netscore-top").textContent = nsText;
      
      let nsColor = "text-primary-600";
      let nsBias = "NEUTRAL";
      if (ns >= 0.65) { nsColor = "text-green-600"; nsBias = "BULLISH"; }
      else if (ns <= -0.65) { nsColor = "text-red-600"; nsBias = "BEARISH"; }
      
      document.getElementById("val-netscore-top").className = 'text-2xl font-bold tabular mb-1 ' + nsColor;
      document.getElementById("insight-bias").textContent = nsBias;
      document.getElementById("insight-bias").className = 'font-bold text-2xl uppercase ' + nsColor;
      
      const nsConf = Math.min(100, Math.abs(ns) * 100);
      document.getElementById("insight-conf-val").textContent = nsConf.toFixed(0) + "%";
      document.getElementById("insight-conf-text").textContent = nsConf.toFixed(0) + "% Confidence";
      const dashoffset = 251.2 - (251.2 * (nsConf / 100));
      document.getElementById("insight-conf-ring").style.strokeDashoffset = dashoffset;
      document.getElementById("insight-conf-ring").classList.remove("text-primary-500", "text-green-500", "text-red-500");
      document.getElementById("insight-conf-ring").classList.add(ns >= 0.65 ? "text-green-500" : (ns <= -0.65 ? "text-red-500" : "text-primary-500"));
      
      let fHtml = "";
      if (state.fundamentals.macro && state.fundamentals.macro.length > 0) {
        state.fundamentals.macro.forEach(m => fHtml += '<div class="flex justify-between items-center text-[11px] p-2 bg-canvas rounded-lg mb-2 border border-border"><span class="text-inkSec font-medium">' + m.name + '</span><span class="font-bold text-ink tabular bg-surface px-1.5 py-0.5 rounded border border-border">' + m.value + '%</span></div>');
      }
      if (state.fundamentals.news && state.fundamentals.news.length > 0) {
        state.fundamentals.news.slice(0,3).forEach(n => {
          let color = n.sentiment_label === "BULLISH" ? "text-green-600 bg-green-50 border-green-200" : (n.sentiment_label === "BEARISH" ? "text-red-600 bg-red-50 border-red-200" : "text-inkSec bg-canvas border-border");
          fHtml += '<div class="flex gap-3 mb-3 items-start border-b border-border pb-3 last:border-0 last:mb-0 last:pb-0"><div class="mt-0.5"><i data-lucide="newspaper" class="w-4 h-4 text-inkSec"></i></div><div class="flex-1"><div class="text-[11px] font-medium leading-tight text-ink mb-1.5 line-clamp-2">' + n.title + '</div><span class="text-[9px] font-bold ' + color + ' px-1.5 py-0.5 rounded border uppercase tracking-wider">' + n.sentiment_label + '</span></div></div>';
        });
      }
      document.getElementById("list-fundamentals").innerHTML = fHtml || '<div class="text-xs text-inkSec italic">Awaiting data...</div>';
      
      let pHtml = "";
      state.open_positions.forEach(p => {
        const sideColor = p.side === "BUY" ? "text-green-600 bg-green-50 border-green-200" : "text-red-600 bg-red-50 border-red-200";
        const pnlColor = p.unrealized_pnl >= 0 ? "text-green-600" : "text-red-600";
        const pnlText = p.unrealized_pnl >= 0 ? '+' + fmtUSD.format(p.unrealized_pnl) : fmtUSD.format(p.unrealized_pnl);
        pHtml += '<tr>' +
          '<td class="py-2.5 px-3 font-bold text-xs text-ink">' + p.symbol + '</td>' +
          '<td class="py-2.5 px-3"><span class="text-[9px] font-bold ' + sideColor + ' px-1.5 py-0.5 rounded border uppercase tracking-wider">' + p.side + '</span></td>' +
          '<td class="py-2.5 px-3 text-xs tabular text-inkSec">' + p.current_lot_size + ' L</td>' +
          '<td class="py-2.5 px-3 text-xs tabular text-inkSec">' + p.entry_price + '</td>' +
          '<td class="py-2.5 px-3 text-xs font-bold tabular text-right ' + pnlColor + '">' + pnlText + '</td>' +
        '</tr>';
      });
      document.getElementById("list-positions").innerHTML = pHtml || '<tr><td colspan="5" class="py-8 text-center text-xs text-inkSec italic">No active positions.</td></tr>';
      
      lucide.createIcons();
    }

    setInterval(() => { document.getElementById("clock").textContent = new Date().toISOString().split("T")[1].split(".")[0] + " UTC"; }, 1000);

    const ws = new WebSocket((window.location.protocol === "https:" ? "wss:" : "ws:") + "//" + window.location.host + "/ws");
    ws.onmessage = (e) => {
      if(e.data === "pong") return;
      try {
        const msg = JSON.parse(e.data);
        if(msg.type === "INITIAL_STATE") {
          state.equity = msg.data.equity; 
          state.peak_equity = msg.data.peak_equity; 
          state.agents = msg.data.agents || {}; 
          state.open_positions = msg.data.open_positions || [];
          if(msg.data.fundamentals) state.fundamentals = msg.data.fundamentals;
          if(msg.data.pending_tickets) msg.data.pending_tickets.forEach(t => state.pending_tickets[t.ticket_id] = t);
          if(msg.data.recent_cycles) msg.data.recent_cycles.forEach(c => { 
              state.chart_labels.push(c.timestamp.split("T")[1].substring(0,5)); 
              state.chart_price.push(c.snapshot_price); 
              state.chart_netscore.push(c.consensus_net_score); 
          });
          if(msg.data.status && msg.data.status.safe_mode) {
              document.getElementById("val-risk-status").textContent = "SAFE MODE";
              document.getElementById("val-risk-status").classList.add("text-red-600");
          }
          if(msg.data.price) {
              document.getElementById("chart-price-label").textContent = '$' + msg.data.price.toFixed(3);
          }
          renderUI(); 
          initChart();
          updatePendingTickets();
        } 
        else if (msg.type === "TRADE_ALERT") { state.pending_tickets[msg.data.ticket_id] = msg.data; updatePendingTickets(); }
        else if (msg.type === "TRADE_LIFECYCLE_EVENT") {
          if(msg.data.event === "POSITION_CLOSED") state.open_positions = state.open_positions.filter(p => p.position_id !== msg.data.position.position_id);
          else { const i = state.open_positions.findIndex(p => p.position_id === msg.data.position.position_id); if(i >= 0) state.open_positions[i] = msg.data.position; else state.open_positions.push(msg.data.position); }
          renderUI();
        }
        else if (msg.type === "CYCLE_COMPLETED") {
          const c = msg.data;
          state.chart_labels.push(c.timestamp.split("T")[1].substring(0,5)); 
          state.chart_price.push(c.snapshot_price); 
          state.chart_netscore.push(c.consensus_net_score);
          if(state.chart_labels.length > 50) { state.chart_labels.shift(); state.chart_price.shift(); state.chart_netscore.shift(); }
          if(mainChart) mainChart.update();
          renderUI();
        }
        else if (msg.type === "MARKET_TICK") {
          if (msg.data.bid) document.getElementById("chart-price-label").textContent = '$' + msg.data.bid.toFixed(3);
        }
      } catch(ex) { console.error(ex); }
    };
    setInterval(() => { if(ws.readyState === WebSocket.OPEN) ws.send("ping"); }, 15000);
  </script>
</body>
</html>'''

with open('aegis/dashboard/index.html', 'w', encoding='utf-8') as f:
    f.write(html_content)
