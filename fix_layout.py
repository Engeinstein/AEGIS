import sys

# We use double curly braces {{ }} if we were using .format(), but here we use a raw string literal to prevent python/powershell escaping issues.
html_content = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>AEGIS Trading Terminal</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <script src="https://unpkg.com/lucide@latest"></script>
  <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <script>
    tailwind.config = {
      theme: {
        extend: {
          colors: {
            bg: "#0B0E14",
            surface: "#131722",
            surfaceHighlight: "#1E222D",
            border: "#2A2E39",
            textMain: "#D1D4DC",
            textMuted: "#787B86",
            accent: "#2962FF",
            accentHover: "#1E53E5",
            up: "#089981",
            down: "#F23645",
            purpleMain: "#7B61FF",
          },
          fontFamily: {
            sans: ['Inter', 'sans-serif'],
          },
          boxShadow: {
            'glow': '0 0 15px var(--tw-shadow-color)',
          }
        }
      }
    }
  </script>
  <style>
    body { background-color: #0B0E14; color: #D1D4DC; font-variant-numeric: tabular-nums; }
    .card { background-color: #131722; border: 1px solid #2A2E39; border-radius: 0.75rem; }
    /* Scrollbar */
    ::-webkit-scrollbar { width: 4px; height: 4px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: #2A2E39; border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: #787B86; }
    
    .pulse-ring {
      position: absolute;
      top: 50%; left: 50%;
      transform: translate(-50%, -50%);
      width: 100%; height: 100%;
      border-radius: 50%;
      box-shadow: 0 0 20px #7B61FF, inset 0 0 20px #7B61FF;
      animation: pulse 2s infinite;
    }
    @keyframes pulse {
      0% { transform: translate(-50%, -50%) scale(0.95); box-shadow: 0 0 0 0 rgba(123, 97, 255, 0.7); }
      70% { transform: translate(-50%, -50%) scale(1); box-shadow: 0 0 0 10px rgba(123, 97, 255, 0); }
      100% { transform: translate(-50%, -50%) scale(0.95); box-shadow: 0 0 0 0 rgba(123, 97, 255, 0); }
    }
  </style>
</head>
<body class="flex h-screen overflow-hidden text-[13px] font-sans antialiased">
  
  <!-- Left Sidebar -->
  <aside class="w-[220px] flex-shrink-0 border-r border-border bg-bg flex flex-col justify-between h-full z-20">
    <div class="flex-1 overflow-hidden flex flex-col">
      <div class="h-14 flex items-center px-5 gap-3 shrink-0">
        <div class="text-accent"><i data-lucide="layers" class="w-5 h-5"></i></div>
        <div>
          <h1 class="font-bold text-white text-sm tracking-wide leading-tight">AEGIS</h1>
          <div class="text-[8px] text-accent uppercase tracking-widest font-semibold">Trading Terminal</div>
        </div>
      </div>
      <nav class="flex-1 overflow-y-auto px-3 py-2 space-y-0.5">
        <a href="#" class="flex items-center gap-3 px-3 py-2 bg-accent text-white rounded-lg font-medium transition-colors"><i data-lucide="home" class="w-4 h-4"></i> Dashboard</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="bar-chart-2" class="w-4 h-4"></i> Markets</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="star" class="w-4 h-4"></i> Watchlist</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="activity" class="w-4 h-4"></i> Signals</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="cpu" class="w-4 h-4"></i> AI Copilot</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="newspaper" class="w-4 h-4"></i> News & Insights</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="git-branch" class="w-4 h-4"></i> Strategy Builder</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="briefcase" class="w-4 h-4"></i> Portfolio</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="shield-check" class="w-4 h-4"></i> Risk Management</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="calendar" class="w-4 h-4"></i> Calendar</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="history" class="w-4 h-4"></i> Backtesting</a>
        <a href="#" class="flex items-center gap-3 px-3 py-2 hover:bg-surfaceHighlight rounded-lg text-textMuted hover:text-textMain font-medium transition-colors"><i data-lucide="settings" class="w-4 h-4"></i> Settings</a>
      </nav>
    </div>
    
    <div class="p-3 shrink-0 space-y-3">
      <div class="card p-3 relative overflow-hidden group">
         <div class="absolute inset-0 bg-gradient-to-br from-purpleMain/10 to-transparent"></div>
         <div class="absolute -right-4 -top-4 w-12 h-12 bg-purpleMain/20 rounded-full blur-xl group-hover:bg-purpleMain/30 transition-all"></div>
         <div class="relative">
           <div class="flex items-center gap-1.5 mb-1 text-purpleMain">
             <i data-lucide="hexagon" class="w-4 h-4 fill-purpleMain/20"></i><span class="text-[10px] font-bold tracking-wide text-white">AEGIS PRO</span>
           </div>
           <p class="text-[9px] text-textMuted mb-2 leading-tight">Unlock advanced AI insights & features</p>
           <button class="w-full py-1.5 bg-gradient-to-r from-purpleMain to-accent hover:opacity-90 text-white text-[10px] font-bold rounded-lg transition-opacity flex justify-center items-center gap-1.5">
             Upgrade Now <i data-lucide="arrow-right" class="w-3 h-3"></i>
           </button>
         </div>
      </div>
      
      <div class="flex items-center gap-2 px-1">
        <div class="w-1.5 h-1.5 rounded-full bg-up shadow-glow shadow-up/50"></div>
        <div class="flex-1">
          <div class="text-[10px] text-textMain font-medium">Market Open</div>
          <div class="text-[8px] text-textMuted">Closes in 04:32:15</div>
        </div>
      </div>
    </div>
  </aside>

  <!-- Center Content -->
  <div class="flex-1 flex flex-col min-w-0 overflow-hidden bg-bg">
    
    <!-- Top Header -->
    <header class="h-14 flex items-center justify-between px-5 shrink-0 z-10 border-b border-border/50">
      <div class="relative w-80 group">
        <i data-lucide="search" class="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-textMuted group-focus-within:text-accent transition-colors"></i>
        <input type="text" placeholder="Search markets, assets, news..." class="w-full bg-surface border border-border rounded-lg pl-9 pr-4 py-1.5 text-xs focus:outline-none focus:border-accent text-textMain transition-colors shadow-inner">
      </div>
      <div class="flex items-center gap-4">
        <button class="flex items-center gap-1.5 px-3 py-1 bg-accent/10 hover:bg-accent/20 text-accent border border-accent/20 rounded-full transition-colors">
          <i data-lucide="cpu" class="w-3.5 h-3.5"></i><span class="text-[10px] font-bold tracking-wide">AI Copilot</span>
        </button>
        <div class="flex items-center gap-2 text-textMuted">
          <div class="relative cursor-pointer hover:text-textMain transition-colors p-1.5"><i data-lucide="bell" class="w-4 h-4"></i><span class="absolute top-1 right-1 w-1.5 h-1.5 bg-down rounded-full shadow-glow shadow-down/50"></span></div>
          <div class="relative cursor-pointer hover:text-textMain transition-colors p-1.5"><i data-lucide="mail" class="w-4 h-4"></i><span class="absolute top-1 right-1 w-1.5 h-1.5 bg-down rounded-full shadow-glow shadow-down/50"></span></div>
          <i data-lucide="settings" class="w-4 h-4 cursor-pointer hover:text-textMain transition-colors p-1.5"></i>
        </div>
        <div class="flex items-center gap-3 border-l border-border pl-4">
          <div class="relative">
            <div class="w-7 h-7 rounded-full bg-purpleMain/20 text-purpleMain flex items-center justify-center text-[10px] font-bold border border-purpleMain/30">NK</div>
            <div class="absolute bottom-0 right-0 w-2 h-2 bg-up border-[1.5px] border-bg rounded-full"></div>
          </div>
          <i data-lucide="menu" class="w-4 h-4 text-textMuted cursor-pointer hover:text-textMain"></i>
        </div>
      </div>
    </header>
    
    <!-- Main Dashboard Scrollable Area -->
    <main class="flex-1 overflow-y-auto p-4 flex flex-col gap-3">
      
      <!-- Row 1: Stat Cards (Height reduced to 80px) -->
      <div class="grid grid-cols-4 gap-3 shrink-0">
         <div class="card p-3 flex flex-col justify-between h-[80px] relative overflow-hidden group hover:border-border/80 transition-colors">
           <div class="relative z-10">
             <div class="text-[10px] text-textMuted mb-0.5">Total Portfolio</div>
             <div class="text-lg font-bold text-white mb-0.5">,430.50</div>
             <div class="text-[9px] text-up font-medium">+4.35% (24H)</div>
           </div>
           <div class="absolute bottom-0 left-0 right-0 h-10 opacity-80"><canvas id="spark-1"></canvas></div>
         </div>
         <div class="card p-3 flex flex-col justify-between h-[80px] relative overflow-hidden group hover:border-border/80 transition-colors">
           <div class="relative z-10">
             <div class="text-[10px] text-textMuted mb-0.5">Daily P/L</div>
             <div class="text-lg font-bold text-up mb-0.5">,387.20</div>
             <div class="text-[9px] text-up font-medium">+3.62%</div>
           </div>
           <div class="absolute bottom-0 left-0 right-0 h-10 opacity-80"><canvas id="spark-2"></canvas></div>
         </div>
         <div class="card p-3 flex flex-col justify-between h-[80px] relative overflow-hidden group hover:border-border/80 transition-colors">
           <div class="relative z-10">
             <div class="text-[10px] text-textMuted mb-0.5">Unrealized P/L</div>
             <div class="text-lg font-bold text-up mb-0.5">,450.75</div>
             <div class="text-[9px] text-up font-medium">+8.91%</div>
           </div>
           <div class="absolute bottom-0 left-0 right-0 h-10 opacity-80"><canvas id="spark-3"></canvas></div>
         </div>
         <div class="card p-3 flex justify-between items-center h-[80px] hover:border-border/80 transition-colors">
           <div>
             <div class="text-[10px] text-textMuted mb-0.5">Buying Power</div>
             <div class="text-lg font-bold text-white mb-0.5">,890.20</div>
           </div>
           <div class="w-8 h-8 rounded-full border border-accent text-accent flex items-center justify-center bg-accent/5"><i data-lucide="dollar-sign" class="w-4 h-4"></i></div>
         </div>
      </div>
      
      <!-- Row 2: Main Chart & Analysis Split (Height reduced to 340px) -->
      <div class="flex gap-3 shrink-0 h-[340px]">
        
        <!-- Left: Chart Area (70%) -->
        <div class="card p-4 flex-1 flex flex-col">
          <div class="flex justify-between items-start mb-3">
             <div class="flex items-center gap-2.5">
               <div class="w-7 h-7 rounded bg-[#F7931A]/10 flex items-center justify-center text-[#F7931A]"><i data-lucide="bitcoin" class="w-4 h-4"></i></div>
               <div>
                 <div class="flex items-center gap-2">
                   <span class="font-bold text-white text-sm">BTC/USDT</span>
                   <span class="text-[9px] text-textMuted">Bitcoin / Tether</span>
                 </div>
                 <div class="flex items-baseline gap-2 mt-0.5">
                   <span class="text-xl font-bold text-white">,892.45</span>
                   <span class="text-[10px] text-up font-medium">+2.45%</span>
                 </div>
               </div>
             </div>
             
             <div class="flex items-center gap-3">
               <div class="flex bg-surfaceHighlight rounded p-0.5 border border-border">
                 <button class="px-2 py-0.5 text-[9px] font-medium text-textMuted hover:text-white rounded transition-colors">1H</button>
                 <button class="px-2 py-0.5 text-[9px] font-medium text-textMuted hover:text-white rounded transition-colors">4H</button>
                 <button class="px-2 py-0.5 text-[9px] font-medium bg-accent text-white rounded shadow-sm">1D</button>
                 <button class="px-2 py-0.5 text-[9px] font-medium text-textMuted hover:text-white rounded transition-colors">1W</button>
                 <button class="px-2 py-0.5 text-[9px] font-medium text-textMuted hover:text-white rounded transition-colors">1M</button>
               </div>
               <div class="flex gap-1.5 text-textMuted">
                 <button class="p-1 hover:text-white hover:bg-surfaceHighlight rounded transition-colors"><i data-lucide="candlestick-chart" class="w-3.5 h-3.5"></i></button>
                 <button class="p-1 hover:text-white hover:bg-surfaceHighlight rounded transition-colors"><i data-lucide="sliders-horizontal" class="w-3.5 h-3.5"></i></button>
                 <button class="p-1 hover:text-white hover:bg-surfaceHighlight rounded transition-colors"><i data-lucide="maximize" class="w-3.5 h-3.5"></i></button>
               </div>
             </div>
          </div>
          <div class="flex-1 relative w-full mt-1 border-t border-border/50 pt-2"><canvas id="mainChart"></canvas></div>
        </div>
        
        <!-- Right: AI Market Insight (30%) -->
        <div class="card w-[280px] p-4 flex flex-col shrink-0 bg-gradient-to-b from-surface to-bg">
          <h3 class="text-xs font-medium text-white mb-4">AI Market Insight</h3>
          
          <div class="flex justify-between items-center mb-4 pb-4 border-b border-border/50">
             <div>
               <div class="text-[9px] text-textMuted mb-0.5">Market Bias</div>
               <div class="font-bold text-xl text-up tracking-wide drop-shadow-[0_0_8px_rgba(8,153,129,0.5)]">BULLISH</div>
               <div class="text-[9px] text-up mt-1 flex items-center gap-1"><div class="w-1 h-1 rounded-full bg-up"></div> High Confidence</div>
             </div>
             <div class="relative w-14 h-14">
               <svg class="w-14 h-14 transform -rotate-90" viewBox="0 0 100 100">
                 <circle class="text-surfaceHighlight stroke-current" stroke-width="8" cx="50" cy="50" r="40" fill="transparent"></circle>
                 <circle class="text-up stroke-current" stroke-width="8" stroke-linecap="round" cx="50" cy="50" r="40" fill="transparent" stroke-dasharray="251.2" stroke-dashoffset="45.2"></circle>
               </svg>
               <div class="absolute inset-0 flex flex-col items-center justify-center">
                 <span class="text-xs font-bold text-white leading-none mt-1">82%</span>
                 <span class="text-[6px] text-textMuted mt-0.5">Confidence</span>
               </div>
             </div>
          </div>
          
          <div class="space-y-3 flex-1 text-[10px]">
             <div class="flex gap-2">
               <i data-lucide="play" class="w-2.5 h-2.5 text-up fill-up mt-0.5 shrink-0"></i>
               <div><div class="text-textMain font-medium">Short Term (1-3 Days)</div><div class="text-up">Bullish</div></div>
             </div>
             <div class="flex gap-2">
               <i data-lucide="play" class="w-2.5 h-2.5 text-up fill-up mt-0.5 shrink-0"></i>
               <div><div class="text-textMain font-medium">Mid Term (1-4 Weeks)</div><div class="text-up">Bullish</div></div>
             </div>
             <div class="flex gap-2">
               <i data-lucide="chevron-right" class="w-2.5 h-2.5 text-textMuted mt-0.5 shrink-0"></i>
               <div class="text-textMain"><span class="text-textMuted">Key Level:</span> ,200</div>
             </div>
             <div class="flex gap-2">
               <i data-lucide="chevron-right" class="w-2.5 h-2.5 text-textMuted mt-0.5 shrink-0"></i>
               <div class="text-textMain"><span class="text-textMuted">Next Target:</span> ,500</div>
             </div>
             <div class="flex gap-2">
               <i data-lucide="chevron-right" class="w-2.5 h-2.5 text-textMuted mt-0.5 shrink-0"></i>
               <div class="text-textMain"><span class="text-textMuted">Stop Level:</span> ,300</div>
             </div>
          </div>
          
          <button class="w-full py-2 mt-3 bg-accent hover:bg-accentHover text-white text-[10px] font-medium rounded-lg transition-colors flex justify-center items-center gap-1.5">
             View Full Analysis <i data-lucide="arrow-right" class="w-3 h-3"></i>
          </button>
        </div>
      </div>
      
      <!-- Row 3: Quick Actions (Height reduced to 80px) -->
      <div class="grid grid-cols-4 gap-3 shrink-0">
        <button class="card p-3 hover:border-border/80 transition-colors flex flex-col h-[80px] justify-between group">
          <div class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded flex items-center justify-center text-accent"><i data-lucide="line-chart" class="w-4 h-4"></i></div>
            <div class="text-left"><div class="font-medium text-white text-xs">Analyze</div><div class="text-[9px] text-textMuted mt-0.5">AI chart analysis</div></div>
          </div>
          <div class="text-left text-textMuted group-hover:text-accent transition-colors"><i data-lucide="plus" class="w-3 h-3"></i></div>
        </button>
        
        <button class="card p-3 hover:border-border/80 transition-colors flex flex-col h-[80px] justify-between group">
          <div class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded flex items-center justify-center text-purpleMain"><i data-lucide="radio" class="w-4 h-4"></i></div>
            <div class="text-left"><div class="font-medium text-white text-xs">Signals</div><div class="text-[9px] text-textMuted mt-0.5">Top trading signals</div></div>
          </div>
          <div class="text-left text-textMuted group-hover:text-purpleMain transition-colors"><i data-lucide="plus" class="w-3 h-3"></i></div>
        </button>
        
        <button class="card p-3 hover:border-border/80 transition-colors flex flex-col h-[80px] justify-between group">
          <div class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded flex items-center justify-center text-up"><i data-lucide="briefcase" class="w-4 h-4"></i></div>
            <div class="text-left"><div class="font-medium text-white text-xs">Portfolio</div><div class="text-[9px] text-textMuted mt-0.5">Track performance</div></div>
          </div>
          <div class="text-left text-textMuted group-hover:text-up transition-colors"><i data-lucide="plus" class="w-3 h-3"></i></div>
        </button>
        
        <button class="card p-3 hover:border-border/80 transition-colors flex flex-col h-[80px] justify-between group">
          <div class="flex items-center gap-2.5">
            <div class="w-7 h-7 rounded flex items-center justify-center text-[#F7931A]"><i data-lucide="newspaper" class="w-4 h-4"></i></div>
            <div class="text-left"><div class="font-medium text-white text-xs">News</div><div class="text-[9px] text-textMuted mt-0.5">Market intelligence</div></div>
          </div>
          <div class="text-left text-textMuted group-hover:text-[#F7931A] transition-colors"><i data-lucide="plus" class="w-3 h-3"></i></div>
        </button>
      </div>

      <!-- Row 4: Market Overview Grid (Height reduced) -->
      <div class="card p-4 shrink-0 flex flex-col bg-gradient-to-b from-surface to-bg min-h-[140px]">
        <div class="flex justify-between items-center mb-3">
          <h3 class="text-xs font-medium text-white">Market Overview</h3>
          <div class="flex gap-4 text-[10px] font-medium text-textMuted">
            <button class="text-white">Crypto</button>
            <button class="hover:text-textMain transition-colors">Stocks</button>
            <button class="hover:text-textMain transition-colors">Forex</button>
            <button class="hover:text-textMain transition-colors">Commodities</button>
            <button class="hover:text-textMain transition-colors flex items-center gap-1">Indices <i data-lucide="chevron-down" class="w-2.5 h-2.5"></i></button>
          </div>
        </div>
        
        <div class="flex gap-3 overflow-x-auto pb-1 scrollbar-hide">
          <div class="w-40 shrink-0 bg-surfaceHighlight border border-border rounded-lg p-2.5 flex flex-col justify-between h-20 hover:border-border/80 transition-colors">
            <div class="flex items-center gap-1.5">
              <div class="w-3.5 h-3.5 rounded-full bg-[#F7931A]/20 flex items-center justify-center text-[#F7931A] text-[6px] font-bold"><i data-lucide="bitcoin" class="w-2.5 h-2.5"></i></div>
              <span class="text-[10px] font-bold text-white">BTC/USDT</span>
            </div>
            <div class="flex justify-between items-end">
              <div><div class="text-xs font-bold text-white">,892.45</div><div class="text-[9px] text-up">+2.45%</div></div>
              <div class="w-12 h-6"><canvas id="spark-mo-1"></canvas></div>
            </div>
          </div>
          <div class="w-40 shrink-0 bg-surfaceHighlight border border-border rounded-lg p-2.5 flex flex-col justify-between h-20 hover:border-border/80 transition-colors">
            <div class="flex items-center gap-1.5">
              <div class="w-3.5 h-3.5 rounded-full bg-[#627EEA]/20 flex items-center justify-center text-[#627EEA] text-[6px] font-bold"><i data-lucide="gem" class="w-2.5 h-2.5"></i></div>
              <span class="text-[10px] font-bold text-white">ETH/USDT</span>
            </div>
            <div class="flex justify-between items-end">
              <div><div class="text-xs font-bold text-white">,456.78</div><div class="text-[9px] text-up">+1.85%</div></div>
              <div class="w-12 h-6"><canvas id="spark-mo-2"></canvas></div>
            </div>
          </div>
          <div class="w-40 shrink-0 bg-surfaceHighlight border border-border rounded-lg p-2.5 flex flex-col justify-between h-20 hover:border-border/80 transition-colors">
            <div class="flex items-center gap-1.5">
              <div class="w-3.5 h-3.5 rounded-full bg-[#14F195]/20 flex items-center justify-center text-[#14F195] text-[6px] font-bold">S</div>
              <span class="text-[10px] font-bold text-white">SOL/USDT</span>
            </div>
            <div class="flex justify-between items-end">
              <div><div class="text-xs font-bold text-white">.34</div><div class="text-[9px] text-down">-1.23%</div></div>
              <div class="w-12 h-6"><canvas id="spark-mo-3"></canvas></div>
            </div>
          </div>
          <div class="w-40 shrink-0 bg-surfaceHighlight border border-border rounded-lg p-2.5 flex flex-col justify-between h-20 hover:border-border/80 transition-colors">
            <div class="flex items-center gap-1.5">
              <div class="w-3.5 h-3.5 rounded-full bg-[#FFD700]/20 flex items-center justify-center text-[#FFD700] text-[6px] font-bold">A</div>
              <span class="text-[10px] font-bold text-white">XAU/USD</span>
            </div>
            <div class="flex justify-between items-end">
              <div><div class="text-xs font-bold text-white">,352.45</div><div class="text-[9px] text-up">+0.65%</div></div>
              <div class="w-12 h-6"><canvas id="spark-mo-4"></canvas></div>
            </div>
          </div>
          <div class="w-40 shrink-0 bg-surfaceHighlight border border-border rounded-lg p-2.5 flex flex-col justify-between h-20 hover:border-border/80 transition-colors">
            <div class="flex items-center gap-1.5">
              <div class="w-3.5 h-3.5 rounded-full bg-accent/20 flex items-center justify-center text-accent text-[6px] font-bold">E</div>
              <span class="text-[10px] font-bold text-white">EUR/USD</span>
            </div>
            <div class="flex justify-between items-end">
              <div><div class="text-xs font-bold text-white">1.0876</div><div class="text-[9px] text-up">+0.12%</div></div>
              <div class="w-12 h-6"><canvas id="spark-mo-5"></canvas></div>
            </div>
          </div>
        </div>
      </div>
  
    </main>
  </div>

  <!-- Right Panel (Fixed layout with internal scrolling for news) -->
  <aside class="w-[300px] flex-shrink-0 border-l border-border bg-bg flex flex-col h-full z-20">
    <div class="p-4 flex flex-col gap-4 h-full">
      
      <!-- AI Copilot Widget (Pinned top) -->
      <div class="card p-4 relative overflow-hidden text-center flex-shrink-0 border-purpleMain/30">
        <div class="absolute inset-0 bg-gradient-to-b from-purpleMain/10 to-transparent"></div>
        <div class="relative z-10 flex flex-col items-center">
          <div class="w-full flex justify-between items-center mb-3">
             <div class="flex items-center gap-1.5 text-purpleMain"><i data-lucide="cpu" class="w-3.5 h-3.5"></i><span class="text-[10px] font-bold uppercase tracking-wider">NEXUS Copilot</span></div>
             <div class="text-[8px] text-textMuted">Your AI Trading Assistant</div>
          </div>
          
          <div class="relative w-16 h-16 my-4">
            <div class="pulse-ring"></div>
            <div class="absolute inset-0 rounded-full border border-purpleMain/30"></div>
            <div class="absolute inset-1 rounded-full border border-purpleMain/50"></div>
            <div class="absolute inset-0 flex items-center justify-center">
              <div class="w-8 h-8 rounded-full bg-purpleMain shadow-[0_0_10px_#7B61FF] flex items-center justify-center text-white">
                <i data-lucide="mic" class="w-4 h-4"></i>
              </div>
            </div>
            <svg class="absolute inset-0 w-full h-full animate-spin" style="animation-duration: 3s;" viewBox="0 0 100 100">
               <circle class="text-purpleMain stroke-current" stroke-width="2" stroke-linecap="round" cx="50" cy="50" r="48" fill="transparent" stroke-dasharray="80 220"></circle>
            </svg>
          </div>
          
          <div class="text-[10px] text-textMain mb-3">How can I help you today?</div>
          
          <button class="w-full py-2 bg-gradient-to-r from-purpleMain to-[#5B41E5] hover:opacity-90 text-white text-[10px] font-bold rounded-full transition-opacity shadow-[0_4px_15px_rgba(123,97,255,0.3)] flex justify-center items-center gap-1.5 mb-3">
             <i data-lucide="mic" class="w-2.5 h-2.5"></i> Start Voice Chat
          </button>
          
          <div class="grid grid-cols-2 gap-1.5 w-full">
             <button class="py-1 px-1.5 bg-surfaceHighlight hover:bg-border border border-border rounded text-[8px] text-textMuted hover:text-textMain transition-colors flex items-center justify-center gap-1"><i data-lucide="message-square" class="w-2.5 h-2.5"></i> Market Summary</button>
             <button class="py-1 px-1.5 bg-surfaceHighlight hover:bg-border border border-border rounded text-[8px] text-textMuted hover:text-textMain transition-colors flex items-center justify-center gap-1"><i data-lucide="target" class="w-2.5 h-2.5"></i> Check My Alerts</button>
             <button class="py-1 px-1.5 bg-surfaceHighlight hover:bg-border border border-border rounded text-[8px] text-textMuted hover:text-textMain transition-colors flex items-center justify-center gap-1"><i data-lucide="bar-chart" class="w-2.5 h-2.5"></i> Analyze BTC</button>
             <button class="py-1 px-1.5 bg-surfaceHighlight hover:bg-border border border-border rounded text-[8px] text-textMuted hover:text-textMain transition-colors flex items-center justify-center gap-1"><i data-lucide="calendar" class="w-2.5 h-2.5"></i> Earnings Calendar</button>
          </div>
        </div>
      </div>

      <!-- Market Sentiment List (Pinned middle) -->
      <div class="flex-shrink-0">
        <h3 class="text-xs font-medium text-white mb-0.5">Market Sentiment</h3>
        <div class="text-[9px] text-textMuted mb-3">Overall Market Outlook</div>
        
        <div class="flex items-center gap-4">
           <div class="flex flex-col items-center">
             <div class="text-[10px] font-bold text-up tracking-wide mb-1">BULLISH</div>
             <div class="relative w-16 h-16">
               <svg class="w-16 h-16 transform -rotate-180" viewBox="0 0 100 100">
                 <path d="M 10 50 A 40 40 0 0 1 90 50" class="text-surfaceHighlight stroke-current" stroke-width="8" fill="transparent" stroke-linecap="round"></path>
                 <path d="M 10 50 A 40 40 0 0 1 90 50" class="text-up stroke-current" stroke-width="8" fill="transparent" stroke-linecap="round" stroke-dasharray="125.6" stroke-dashoffset="37.68"></path>
               </svg>
               <div class="absolute inset-x-0 bottom-4 flex justify-center items-end">
                 <span class="text-sm font-bold text-white leading-none">68%</span>
               </div>
             </div>
           </div>
           
           <div class="flex-1 space-y-2 text-[9px]">
             <div class="flex justify-between items-center"><span class="text-textMuted">News Sentiment</span><span class="text-up font-medium">72%</span></div>
             <div class="flex justify-between items-center"><span class="text-textMuted">Social Sentiment</span><span class="text-up font-medium">58%</span></div>
             <div class="flex justify-between items-center"><span class="text-textMuted">Sector Momentum</span><span class="text-up font-medium">65%</span></div>
             <div class="flex justify-between items-center"><span class="text-textMuted">AI Confidence</span><span class="text-up font-medium">68%</span></div>
           </div>
        </div>
      </div>

      <!-- Top News List (Scrollable bottom section) -->
      <div class="flex-1 flex flex-col min-h-0 pt-2 border-t border-border/50">
        <div class="flex justify-between items-center mb-3 shrink-0">
           <h3 class="text-xs font-medium text-white">Top News</h3>
           <span class="text-[9px] text-accent font-medium cursor-pointer hover:text-accentHover">View All</span>
        </div>
        <div class="space-y-3 overflow-y-auto pr-1 flex-1">
           <!-- News Item 1 -->
           <div class="flex gap-2.5 items-start group cursor-pointer">
             <div class="w-10 h-10 rounded bg-surfaceHighlight shrink-0 overflow-hidden relative">
               <div class="absolute inset-0 bg-gradient-to-br from-orange-500/20 to-transparent"></div>
               <i data-lucide="image" class="w-3.5 h-3.5 text-textMuted absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2"></i>
             </div>
             <div class="flex-1 min-w-0">
               <div class="text-[10px] font-medium text-textMain leading-snug mb-1 group-hover:text-accent transition-colors line-clamp-2">NVIDIA hits record high as AI demand fuels chip boom</div>
               <div class="flex items-center gap-1.5 text-[8px]">
                 <span class="text-textMuted">Reuters &bull; 2m</span>
                 <span class="text-up">NVDA</span>
                 <span class="text-up">Bullish</span>
               </div>
             </div>
             <i data-lucide="bookmark" class="w-3 h-3 text-textMuted hover:text-white shrink-0 mt-0.5"></i>
           </div>
           <!-- News Item 2 -->
           <div class="flex gap-2.5 items-start group cursor-pointer">
             <div class="w-10 h-10 rounded bg-surfaceHighlight shrink-0 overflow-hidden relative">
               <div class="absolute inset-0 bg-gradient-to-br from-blue-500/20 to-transparent"></div>
               <i data-lucide="image" class="w-3.5 h-3.5 text-textMuted absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2"></i>
             </div>
             <div class="flex-1 min-w-0">
               <div class="text-[10px] font-medium text-textMain leading-snug mb-1 group-hover:text-accent transition-colors line-clamp-2">Fed signals rate cuts later this year; markets rally</div>
               <div class="flex items-center gap-1.5 text-[8px]">
                 <span class="text-textMuted">Bloomberg &bull; 15m</span>
                 <span class="text-textMuted">FED</span>
                 <span class="text-[#F7931A]">Neutral</span>
               </div>
             </div>
             <i data-lucide="bookmark" class="w-3 h-3 text-textMuted hover:text-white shrink-0 mt-0.5"></i>
           </div>
           <!-- News Item 3 -->
           <div class="flex gap-2.5 items-start group cursor-pointer">
             <div class="w-10 h-10 rounded bg-surfaceHighlight shrink-0 overflow-hidden relative">
               <div class="absolute inset-0 bg-gradient-to-br from-[#F7931A]/20 to-transparent"></div>
               <i data-lucide="image" class="w-3.5 h-3.5 text-textMuted absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2"></i>
             </div>
             <div class="flex-1 min-w-0">
               <div class="text-[10px] font-medium text-textMain leading-snug mb-1 group-hover:text-accent transition-colors line-clamp-2">Bitcoin breaks  as ETF inflows surge</div>
               <div class="flex items-center gap-1.5 text-[8px]">
                 <span class="text-textMuted">CoinDesk &bull; 25m</span>
                 <span class="text-up">BTC</span>
                 <span class="text-up">Bullish</span>
               </div>
             </div>
             <i data-lucide="bookmark" class="w-3 h-3 text-textMuted hover:text-white shrink-0 mt-0.5"></i>
           </div>
           <!-- News Item 4 -->
           <div class="flex gap-2.5 items-start group cursor-pointer">
             <div class="w-10 h-10 rounded bg-surfaceHighlight shrink-0 overflow-hidden relative">
               <div class="absolute inset-0 bg-gradient-to-br from-red-500/20 to-transparent"></div>
               <i data-lucide="image" class="w-3.5 h-3.5 text-textMuted absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2"></i>
             </div>
             <div class="flex-1 min-w-0">
               <div class="text-[10px] font-medium text-textMain leading-snug mb-1 group-hover:text-accent transition-colors line-clamp-2">Oil prices climb on supply concerns in Middle East</div>
               <div class="flex items-center gap-1.5 text-[8px]">
                 <span class="text-textMuted">CNBC &bull; 35m</span>
                 <span class="text-textMuted">OIL</span>
                 <span class="text-[#F7931A]">Neutral</span>
               </div>
             </div>
             <i data-lucide="bookmark" class="w-3 h-3 text-textMuted hover:text-white shrink-0 mt-0.5"></i>
           </div>
        </div>
      </div>
      
    </div>
  </aside>

  <script>
    lucide.createIcons();
    
    // --- Mock Data & Charts ---
    Chart.defaults.font.family = '"Inter", sans-serif';
    Chart.defaults.color = "#787B86";
    Chart.defaults.borderColor = "#2A2E39";

    const generateSparkData = (points, volatility) => {
        let val = 100;
        return Array.from({length: points}, () => {
            val = val + (Math.random() - 0.5) * volatility;
            return val;
        });
    };

    const sparkOptions = {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
      scales: { x: { display: false }, y: { display: false } },
      layout: { padding: 0 },
      elements: { point: { radius: 0 }, line: { borderWidth: 1.5, tension: 0.4 } }
    };

    // Top cards sparks
    new Chart(document.getElementById("spark-1"), { type: "line", data: { labels: Array(30).fill(''), datasets: [{ data: generateSparkData(30, 2), borderColor: "#7B61FF" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-2"), { type: "line", data: { labels: Array(30).fill(''), datasets: [{ data: generateSparkData(30, 1), borderColor: "#089981" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-3"), { type: "line", data: { labels: Array(30).fill(''), datasets: [{ data: generateSparkData(30, 1.5), borderColor: "#089981" }] }, options: sparkOptions });

    // Market Overview sparks
    new Chart(document.getElementById("spark-mo-1"), { type: "line", data: { labels: Array(20).fill(''), datasets: [{ data: generateSparkData(20, 2), borderColor: "#089981" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-mo-2"), { type: "line", data: { labels: Array(20).fill(''), datasets: [{ data: generateSparkData(20, 1.5), borderColor: "#089981" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-mo-3"), { type: "line", data: { labels: Array(20).fill(''), datasets: [{ data: generateSparkData(20, 2), borderColor: "#F23645" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-mo-4"), { type: "line", data: { labels: Array(20).fill(''), datasets: [{ data: generateSparkData(20, 0.5), borderColor: "#089981" }] }, options: sparkOptions });
    new Chart(document.getElementById("spark-mo-5"), { type: "line", data: { labels: Array(20).fill(''), datasets: [{ data: generateSparkData(20, 0.2), borderColor: "#089981" }] }, options: sparkOptions });

    // Main Candlestick mock
    const ctxMain = document.getElementById("mainChart").getContext("2d");
    const labels = Array.from({length: 60}, (_, i) => i);
    const mockPrices = generateSparkData(60, 5);
    const mockVolume = Array.from({length: 60}, () => Math.random() * 100);
    
    const volGradient = ctxMain.createLinearGradient(0, 0, 0, 400);
    volGradient.addColorStop(0, 'rgba(41, 98, 255, 0.2)');
    volGradient.addColorStop(1, 'rgba(41, 98, 255, 0)');

    new Chart(ctxMain, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                { label: 'Price', data: mockPrices, borderColor: '#2962FF', borderWidth: 2, pointRadius: 0, tension: 0.2, yAxisID: 'y' },
                { label: 'Volume', type: 'bar', data: mockVolume, backgroundColor: volGradient, yAxisID: 'y1', barPercentage: 0.8, categoryPercentage: 0.9 }
            ]
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: { mode: 'index', intersect: false },
            scales: {
                x: { display: true, grid: { display: true, color: '#1E222D' }, ticks: { display: false } },
                y: { type: 'linear', display: true, position: 'right', grid: { color: '#1E222D' }, ticks: { callback: (val) => val.toFixed(2), font: { size: 10 } } },
                y1: { type: 'linear', display: false, position: 'left', min: 0, max: 300 }
            },
            plugins: { legend: { display: false } }
        }
    });
  </script>
</body>
</html>'''

with open(r'C:\Users\tonyk\Downloads\AEGIS\aegis\dashboard\index.html', 'w', encoding='utf-8') as f:
    f.write(html_content)
