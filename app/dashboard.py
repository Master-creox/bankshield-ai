"""Black-gold SOC dashboard (server-rendered, no external assets)."""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BankShield AI — SOC Dashboard</title>
<style>
  body{background:#0a0a0c;color:#f5eeda;font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:0;padding:24px}
  h1{color:#e8b93e;margin:0 0 4px} .sub{color:#b8ab8a;margin-bottom:20px}
  .cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin-bottom:20px}
  .card{background:#15151a;border:1px solid #e8b93e33;border-radius:12px;padding:16px}
  .card .n{font-size:28px;font-weight:700;color:#e8b93e}.card .l{color:#b8ab8a;font-size:13px}
  button{background:#e8b93e;color:#111;border:0;border-radius:8px;padding:12px 20px;font-weight:700;cursor:pointer}
  table{width:100%;border-collapse:collapse;background:#15151a;border-radius:12px;overflow:hidden}
  th,td{padding:10px 12px;text-align:left;border-bottom:1px solid #ffffff14;font-size:14px}
  th{color:#e8b93e}.BLOCK{color:#ff5c5c;font-weight:700}.HOLD{color:#ffb84d;font-weight:700}
  .STEP_UP{color:#ffe066;font-weight:700}.ALLOW{color:#7dd87d;font-weight:700}
  .note{color:#8a7f63;font-size:13px;margin-top:16px} pre{background:#15151a;padding:14px;border-radius:12px;overflow:auto}
</style></head><body>
<h1>🛡️ BankShield AI</h1>
<div class="sub">Real-time bank fraud firewall — defensive prototype · synthetic data only · paisa jaane se pehle transaction roko</div>
<div class="cards" id="cards"></div>
<button onclick="runDemo()">▶ Run 1,113-transaction attack simulation</button>
<pre id="demo" style="display:none"></pre>
<h3 style="color:#e8b93e">Recent decisions</h3>
<table><thead><tr><th>Transaction</th><th>Account</th><th>Amount (₹)</th><th>Score</th><th>Decision</th><th>Top signal</th></tr></thead>
<tbody id="rows"></tbody></table>
<div class="note">Prototype only: all data is synthetic, no real bank system is connected.
Decisions: 0–39 Allow · 40–64 Step-up · 65–84 Hold · 85–100 Block.</div>
<script>
async function refresh(){
  const s = await (await fetch('/api/v1/stats')).json();
  const cards = [['Scored',s.total],['Allowed',s.allowed],['Step-up',s.step_up],
                 ['Held',s.held],['Blocked',s.blocked],
                 ['Protected ₹', Number(s.protected).toLocaleString('en-IN')]];
  document.getElementById('cards').innerHTML =
    cards.map(c=>`<div class="card"><div class="n">${c[1]}</div><div class="l">${c[0]}</div></div>`).join('');
  const d = await (await fetch('/api/v1/decisions?limit=20')).json();
  document.getElementById('rows').innerHTML = d.map(r=>
    `<tr><td>${r.transaction_id}</td><td>${r.account_id}</td>`+
    `<td>${Number(r.amount).toLocaleString('en-IN')}</td><td>${r.score}</td>`+
    `<td class="${r.decision}">${r.decision}</td>`+
    `<td>${r.signals.length?r.signals[0].detail:'—'}</td></tr>`).join('');
}
async function runDemo(){
  const el=document.getElementById('demo'); el.style.display='block'; el.textContent='Running simulation…';
  const r = await (await fetch('/api/v1/demo/run',{method:'POST'})).json();
  el.textContent = JSON.stringify(r,null,2); refresh();
}
refresh();
</script></body></html>
"""
