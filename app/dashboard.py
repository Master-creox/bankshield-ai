"""Black-gold SOC dashboard v0.2 (server-rendered, no external assets).

Charts are drawn with inline SVG from /api/v1/stats/series — no CDN,
no tracking, works offline. Live auto-refresh every 10 seconds.
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BankShield AI — SOC Dashboard v0.2</title>
<style>
  body{background:#0a0a0c;color:#f5eeda;font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:0;padding:24px}
  h1{color:#e8b93e;margin:0 0 4px} .sub{color:#b8ab8a;margin-bottom:20px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:14px;margin-bottom:20px}
  .card{background:#15151a;border:1px solid #e8b93e33;border-radius:12px;padding:16px}
  .card .n{font-size:28px;font-weight:700;color:#e8b93e}.card .l{color:#b8ab8a;font-size:13px}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin-bottom:20px}
  .panel{background:#15151a;border:1px solid #e8b93e33;border-radius:12px;padding:16px}
  .panel h3{color:#e8b93e;margin:0 0 12px}
  button{background:#e8b93e;color:#111;border:0;border-radius:8px;padding:12px 20px;font-weight:700;cursor:pointer;margin-right:8px}
  button.ghost{background:transparent;color:#e8b93e;border:1px solid #e8b93e}
  input{background:#0a0a0c;color:#f5eeda;border:1px solid #e8b93e55;border-radius:8px;padding:11px}
  table{width:100%;border-collapse:collapse;background:#15151a;border-radius:12px;overflow:hidden}
  th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #ffffff14;font-size:14px}
  th{color:#e8b93e}.BLOCK{color:#ff5c5c;font-weight:700}.HOLD{color:#ffb84d;font-weight:700}
  .STEP_UP{color:#ffe066;font-weight:700}.ALLOW{color:#7dd87d;font-weight:700}
  .note{color:#8a7f63;font-size:13px;margin-top:16px} pre{background:#15151a;padding:14px;border-radius:12px;overflow:auto;max-height:420px}
  .bar-row{display:flex;align-items:center;gap:8px;margin:6px 0;font-size:13px}
  .bar-row .name{width:190px;color:#b8ab8a;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .bar{height:14px;background:#e8b93e;border-radius:4px;min-width:2px}
</style></head><body>
<h1>🛡️ BankShield AI <span style="font-size:16px;color:#b8ab8a">v0.2</span></h1>
<div class="sub">Real-time bank fraud firewall — defensive prototype · synthetic data only · paisa jaane se pehle transaction roko</div>
<div class="cards" id="cards"></div>
<div class="grid">
  <div class="panel"><h3>Score distribution</h3><div id="hist"></div></div>
  <div class="panel"><h3>Top signals</h3><div id="signals"></div></div>
  <div class="panel"><h3>Mule-graph suspects</h3><div id="mules"></div></div>
</div>
<button onclick="runDemo()">▶ Run 1,113-transaction attack simulation</button>
<button class="ghost" onclick="runScenarios()">▶ Run AI-attack scenarios</button>
<input id="apikey" type="password" placeholder="API key (if configured)" size="22">
<pre id="demo" style="display:none"></pre>
<h3 style="color:#e8b93e">Recent decisions</h3>
<table><thead><tr><th>Transaction</th><th>Account</th><th>Amount (₹)</th><th>Score</th><th>Decision</th><th>Top signal</th></tr></thead>
<tbody id="rows"></tbody></table>
<div class="note">Prototype only: all data is synthetic, no real bank system is connected.
Decisions: 0–39 Allow · 40–64 Step-up · 65–84 Hold · 85–100 Block.
ML anomaly is an assist signal (capped), never the sole blocker.</div>
<script>
function headers(){const k=document.getElementById('apikey').value;
  return k?{'X-API-Key':k}:{};}
function bars(el, items, max){
  el.innerHTML = items.map(i=>`<div class="bar-row"><div class="name">${i[0]}</div>`+
    `<div class="bar" style="width:${max?Math.max(2,i[1]/max*180):2}px"></div><div>${i[1]}</div></div>`).join('')
    || '<div class="note">No data yet — run the simulation.</div>';
}
async function refresh(){
  const s = await (await fetch('/api/v1/stats')).json();
  const cards = [['Scored',s.total],['Allowed',s.allowed],['Step-up',s.step_up],
                 ['Held',s.held],['Blocked',s.blocked],['Open alerts',s.open_alerts],
                 ['P1 alerts',s.p1_alerts],
                 ['Protected ₹', Number(s.protected).toLocaleString('en-IN')]];
  document.getElementById('cards').innerHTML =
    cards.map(c=>`<div class="card"><div class="n">${c[1]}</div><div class="l">${c[0]}</div></div>`).join('');
  const series = await (await fetch('/api/v1/stats/series')).json();
  const hist = series.score_histogram.map((v,i)=>[`${i*10}-${i*10+9}`, v]);
  bars(document.getElementById('hist'), hist, Math.max(...series.score_histogram,1));
  bars(document.getElementById('signals'),
       series.top_signals.map(t=>[t.rule,t.count]),
       Math.max(...series.top_signals.map(t=>t.count),1));
  const mules = await (await fetch('/api/v1/graph/mule-suspects')).json();
  document.getElementById('mules').innerHTML = mules.length
    ? mules.slice(0,6).map(m=>`<div class="bar-row"><div class="name">${m.account}</div>`+
      `<div class="bar" style="width:${m.risk_score*1.8}px"></div><div>${m.risk_score}</div></div>`).join('')
    : '<div class="note">No mule suspects yet.</div>';
  const d = await (await fetch('/api/v1/decisions?limit=20')).json();
  document.getElementById('rows').innerHTML = d.map(r=>
    `<tr><td>${r.transaction_id}</td><td>${r.account_id}</td>`+
    `<td>${Number(r.amount).toLocaleString('en-IN')}</td><td>${r.score}</td>`+
    `<td class="${r.decision}">${r.decision}</td>`+
    `<td>${r.signals.length?r.signals[0].detail:'—'}</td></tr>`).join('');
}
async function post(path){
  const el=document.getElementById('demo'); el.style.display='block'; el.textContent='Running…';
  const r = await fetch(path,{method:'POST',headers:headers()});
  el.textContent = JSON.stringify(await r.json(),null,2); refresh();
}
function runDemo(){post('/api/v1/demo/run');}
function runScenarios(){post('/api/v1/scenarios/run');}
refresh(); setInterval(refresh, 10000);
</script></body></html>
"""
