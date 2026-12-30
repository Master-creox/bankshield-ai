"""Black-gold SOC dashboard v1.8.0 Phase 5 Level 5 Final Advance Upgrade (server-rendered, no external assets).

Charts from /api/v1/stats/series — no CDN, no tracking. Phase 2: SSE live
feed, analyst alert actions wired to the API, incident export, webhook status.
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BankShield AI — SOC Dashboard v1.8.0</title>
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
  .small{padding:6px 10px;font-size:12px;margin:2px}
  #feed{max-height:260px;overflow:auto;font-size:13px}
  #feed div{padding:6px 0;border-bottom:1px solid #ffffff14}
  .live{color:#7dd87d;font-weight:700}
  :focus-visible{outline:3px solid #7dd87d;outline-offset:2px}
  .skip{position:absolute;left:-9999px;top:0;background:#e8b93e;color:#111;padding:10px 16px;font-weight:700}
  .skip:focus{left:12px;top:12px;z-index:10}
  select{background:#0a0a0c;color:#f5eeda;border:1px solid #e8b93e55;border-radius:8px;padding:10px}
  @media (prefers-reduced-motion: reduce){*{animation:none!important;transition:none!important}}
</style></head><body>
<a class="skip" href="#alerts-heading" data-i18n="skip_to_alerts">Skip to alert queue</a>
<div role="group" aria-label="Language / Bhasha" style="text-align:right"><span data-i18n="language">Language</span>: <button class="small ghost" onclick="setLang('en')" aria-label="English">EN</button><button class="small ghost" onclick="setLang('hi')" aria-label="Hindi (Roman)">HI</button></div>
<main aria-label="BankShield SOC dashboard">
<h1>🛡️ BankShield AI <span style="font-size:16px;color:#b8ab8a">v1.8.0 · Phase 5 Level 5 Final · Analyst Workflow · Control Center · Health Score · Final Simulation · Executive Report</span></h1>
<div class="sub" data-i18n="subtitle">Real-time bank fraud firewall — defensive prototype · synthetic data only · paisa jaane se pehle transaction roko</div>
<div class="cards" id="cards"></div>
<div class="grid">
  <div class="panel"><h3 data-i18n="score_distribution">Score distribution</h3><div id="hist"></div></div>
  <div class="panel"><h3 data-i18n="top_signals">Top signals</h3><div id="signals"></div></div>
  <div class="panel"><h3>Mule-graph suspects</h3><div id="mules"></div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 · Real-time streaming simulation</h3><div class="note">Kafka-like in-process topics, partitions, offsets, consumer-group lag. Simulation only — no real Kafka cluster. API: /api/v1/stream/status · /simulate</div></div>
  <div class="panel"><h3>Phase 5 · Fraud ring detection</h3><div class="note">Graph clustering over transfers + shared device/IP. Review signal, not proof. API: /api/v1/graph/fraud-rings</div></div>
  <div class="panel"><h3>Phase 5 · ML model registry</h3><div class="note">Champion/challenger versions, synthetic metrics, drift check. No real bank training data. API: /api/v1/models/registry</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 Upgrade 1 · Stream backpressure + dead-letter</h3><div class="note">Bounded queue, pressure levels, reject/drop-oldest policy, poison records retry then dead-letter queue with analyst replay. Simulation only. API: /api/v1/stream/backpressure/status · /api/v1/stream/dead-letter</div></div>
  <div class="panel"><h3>Phase 5 Upgrade 1 · Fraud ring visualization</h3><div class="note">SVG-ready nodes/edges with deterministic layout: transfers, shared device/IP. Review signal, not proof. API: /api/v1/graph/fraud-rings/visualization</div></div>
  <div class="panel"><h3>Phase 5 Upgrade 1 · Model A/B test + alert correlation</h3><div class="note">Champion vs challenger synthetic A/B (no real traffic split, no auto-promotion) and same-account / type-burst alert correlation for SOC triage. API: /api/v1/models/{name}/ab-test · /api/v1/alerts/correlation</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 Upgrade Level 2 · Exactly-once stream</h3><div class="note">Idempotent producer + consumer dedupe ledger simulation: retries and crash-replay never apply a record twice; duplicates counted, never silent. API: /api/v1/stream/exactly-once/status · /simulate</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 2 · Fraud ring case linking</h3><div class="note">Each detected ring maps to one SOC case with matching open alerts linked; dry-run plan first, applying is idempotent. Review signal, not proof. API: /api/v1/graph/fraud-rings/case-links</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 2 · SHAP-like explainability + SLA escalation</h3><div class="note">Additive feature contributions (baseline + contributions = score, simulation weights) and SLA escalation ladder analyst → SOC lead → duty manager. API: /api/v1/models/{name}/explain · /api/v1/analyst/sla-escalations</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 Upgrade Level 3 · Schema registry</h3><div class="note">Versioned stream schemas with BACKWARD/FORWARD/FULL compatibility gates and payload validation. Incompatible registrations are refused with reasons. Simulation only. API: /api/v1/stream/schema-registry</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 3 · Fraud ring evolution</h3><div class="note">Cumulative time-window snapshots track rings as they form and expand (member-overlap tracking). Review signal, not proof. API: /api/v1/graph/fraud-rings/evolution</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 3 · Fairness audit + shift handover</h3><div class="note">Synthetic operational-cohort fairness audit (four-fifths ratio, FPR/TPR gaps; not certification) and SOC shift handover report with watchlist and next actions. API: /api/v1/models/{name}/fairness-audit · /api/v1/analyst/shift-handover</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 Upgrade Level 4 · Stream windowing</h3><div class="note">Event-time tumbling/hopping/session window aggregation with watermark and allowed lateness; late events counted, never silently merged. Simulation only. API: /api/v1/stream/windows/status · /simulate</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 4 · Fraud ring risk forecast</h3><div class="note">Linear-trend extrapolation of ring size/amount/risk over evolution history with confidence labels. Planning aid, not proof, not a prediction about real people. API: /api/v1/graph/fraud-rings/forecast</div></div>
  <div class="panel"><h3>Phase 5 Upgrade Level 4 · Model monitoring + incident timeline</h3><div class="note">Seeded synthetic monitoring series (F1 drift, latency, PSI, error rate; alerts need analyst review, no auto-retrain) and tenant-scoped incident timeline reconstruction. API: /api/v1/models/monitoring · /api/v1/incident/timeline</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Phase 5 Level 5 Final · Unified control center</h3><div class="note">One read-only API over every Phase 5 level: stream plumbing, graph risk, model health and SOC operations for the tenant. API: /api/v1/phase5/control-center</div></div>
  <div class="panel"><h3>Phase 5 Level 5 Final · Health score</h3><div class="note">Transparent stream+graph+model+operations score with labelled deductions and recommended actions. Analyst-attention indicator, not certification. API: /api/v1/phase5/health</div></div>
  <div class="panel"><h3>Phase 5 Level 5 Final · Final simulation + executive report</h3><div class="note">Isolated all-level simulation (20 checks) and executive Phase 5 report in JSON/Markdown. Synthetic only, no auto-action. API: POST /api/v1/phase5/final-simulation · GET /api/v1/phase5/executive-report</div></div>
</div>
<button onclick="runDemo()" data-i18n="run_demo">▶ Run 1,113-transaction attack simulation</button>
<button class="ghost" onclick="runScenarios()">▶ Run AI-attack scenarios</button>
<button class="ghost" onclick="exportIncident('json')">⬇ Incident JSON</button>
<button class="ghost" onclick="exportIncident('md')">⬇ Incident Markdown</button>
<button class="ghost" onclick="exportIncident('pdf')">⬇ Incident PDF</button>
<input id="tenant" placeholder="Tenant ID (bank)" value="default-bank" size="18" onchange="refresh()">
<button class="ghost" onclick="webhookTest()">Webhook test</button>
<input id="apikey" type="password" placeholder="API key (if configured)" size="22">
<div class="grid" style="margin-top:20px">
  <div class="panel"><h3>Cases (linked alerts)</h3><div id="cases" class="note">Loading…</div></div>
  <div class="panel"><h3>Threat intel + feedback weights</h3><div id="intel" class="note">Loading…</div></div>
  <div class="panel"><h3>Live event feed <span class="live" id="livestate">● connecting…</span></h3><div id="feed" aria-live="polite" aria-label="Live event feed"></div></div>
  <div class="panel"><h3>Webhook notifications</h3><div id="webhook" class="note">Checking…</div></div>
</div>
<div class="grid">
  <div class="panel"><h3>Mule network graph (tenant-scoped)</h3><div id="graphviz" class="note">Loading graph…</div></div>
  <div class="panel"><h3>Payment channel risk profiles</h3><div id="channels" class="note">Loading channels…</div></div>
  <div class="panel"><h3>🛡️ Enterprise security layers (v0.6–v0.8)</h3><div id="security" class="note">Loading security status…</div>
  <button class="small ghost" onclick="verifyChain()">Verify audit chain</button>
  <button class="small ghost" onclick="exportBackup()">⬇ Backup export</button></div>
</div>
<div class="grid">
  <div class="panel"><h3>🧠 Adaptive AI defence (Phase 4 Upgrade)</h3><div id="adaptive" class="note">Loading adaptive status…</div>
  <button class="small ghost" onclick="runRedteam()">▶ Red-team simulations</button>
  <button class="small ghost" onclick="federatedSim()">▶ Federated round (sim)</button></div>
  <div class="panel"><h3>Attacker behaviour profiles</h3><div id="attackers" class="note">Loading…</div></div>
  <div class="panel"><h3>Response playbooks (analyst approval)</h3><div id="playbooks" class="note">Loading…</div></div>
</div>
<div class="grid">
  <div class="panel"><h3 data-i18n="saved_filters">Saved filters</h3>
  <div id="filters" class="note">Loading…</div>
  <input id="filtername" placeholder="Filter name" aria-label="Filter name" size="16">
  <select id="filterstatus" aria-label="Filter status"><option value="">Any status</option><option>OPEN</option><option>RELEASED</option><option>CONFIRMED_FRAUD</option><option>FROZEN</option></select>
  <button class="small ghost" onclick="saveFilter()" data-i18n="save_filter">Save filter</button></div>
  <div class="panel"><h3 data-i18n="export_schedules">Export schedules (simulation)</h3>
  <div id="schedules" class="note">Loading…</div>
  <input id="schedname" placeholder="Schedule name" aria-label="Schedule name" size="16">
  <select id="schedcadence" aria-label="Export cadence"><option>hourly</option><option selected>daily</option><option>weekly</option></select>
  <button class="small ghost" onclick="createSchedule()" data-i18n="schedule_export">Schedule export</button>
  <div class="note">Simulation only — nothing is emailed or uploaded.</div></div>
</div>
<h3 id="alerts-heading" tabindex="-1" style="color:#e8b93e" data-i18n="alert_queue">Analyst alert queue</h3>
<div role="group" aria-label="Bulk alert actions">
<label><input type="checkbox" id="selectall" onchange="toggleAll(this)"> <span data-i18n="select_all">Select all alerts</span></label>
<select id="bulkaction" aria-label="Bulk action"><option value="assign">assign</option><option value="escalate">escalate</option><option value="release">release</option><option value="confirm_fraud">confirm fraud</option><option value="freeze">freeze</option></select>
<button class="small" onclick="bulkAction()" data-i18n="bulk_action">Bulk action on selected alerts</button>
<span id="bulkresult" role="status" aria-live="polite"></span></div>
<table aria-label="Analyst alert queue"><thead><tr><th scope="col">Select</th><th scope="col">ID</th><th>Priority</th><th>Severity</th><th>Account</th><th>Status</th><th>Assignee</th><th>Actions</th></tr></thead>
<tbody id="alerts"></tbody></table>
<pre id="demo" style="display:none"></pre>
<h3 style="color:#e8b93e" data-i18n="recent_decisions">Recent decisions</h3>
<table><thead><tr><th>Transaction</th><th>Account</th><th>Amount (₹)</th><th>Score</th><th>Decision</th><th>Top signal</th></tr></thead>
<tbody id="rows"></tbody></table>
<div class="note">Prototype only: all data is synthetic, no real bank system is connected.
Adaptive thresholds · attacker profiling · deepfake/voice guard · chatbot prompt-injection guard · federated simulation · graph risk propagation · playbooks with analyst approval · WAF + security headers · field encryption vault · MFA + device binding · audit hash chain · backup/restore · Multi-tenant isolation · channels UPI/IMPS/NEFT/RTGS/card · SIM-swap + beneficiary cooling · Decisions: 0–39 Allow · 40–64 Step-up · 65–84 Hold · 85–100 Block.
ML anomaly is an assist signal (capped), never the sole blocker. RBAC: viewer reads, analyst acts, admin runs demo/scenarios. Customer notifications are preview-only.</div>
<script>
function headers(){const k=document.getElementById('apikey').value;
  const t=document.getElementById('tenant')?.value||'default-bank';
  return {'X-Tenant-Id':t, ...(k?{'X-API-Key':k}:{})};}
function bars(el, items, max){
  el.innerHTML = items.map(i=>`<div class="bar-row"><div class="name">${i[0]}</div>`+
    `<div class="bar" style="width:${max?Math.max(2,i[1]/max*180):2}px"></div><div>${i[1]}</div></div>`).join('')
    || '<div class="note">No data yet — run the simulation.</div>';
}
async function refresh(){
  const s = await (await fetch('/api/v1/stats',{headers:headers()})).json();
  const cards = [['Scored',s.total],['Allowed',s.allowed],['Step-up',s.step_up],
                 ['Held',s.held],['Blocked',s.blocked],['Open alerts',s.open_alerts],
                 ['P1 alerts',s.p1_alerts],
                 ['Protected ₹', Number(s.protected).toLocaleString('en-IN')]];
  document.getElementById('cards').innerHTML =
    cards.map(c=>`<div class="card"><div class="n">${c[1]}</div><div class="l">${c[0]}</div></div>`).join('');
  const series = await (await fetch('/api/v1/stats/series',{headers:headers()})).json();
  const hist = series.score_histogram.map((v,i)=>[`${i*10}-${i*10+9}`, v]);
  bars(document.getElementById('hist'), hist, Math.max(...series.score_histogram,1));
  bars(document.getElementById('signals'),
       series.top_signals.map(t=>[t.rule,t.count]),
       Math.max(...series.top_signals.map(t=>t.count),1));
  const mules = await (await fetch('/api/v1/graph/mule-suspects',{headers:headers()})).json();
  document.getElementById('mules').innerHTML = mules.length
    ? mules.slice(0,6).map(m=>`<div class="bar-row"><div class="name">${m.account}</div>`+
      `<div class="bar" style="width:${m.risk_score*1.8}px"></div><div>${m.risk_score}</div></div>`).join('')
    : '<div class="note">No mule suspects yet.</div>';
  const d = await (await fetch('/api/v1/decisions?limit=20',{headers:headers()})).json();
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
async function alertAction(id, action){
  const body={action:action, actor:'dashboard-analyst'};
  if(action==='assign') body.assignee='dashboard-analyst';
  const r=await fetch('/api/v1/alerts/'+id+'/action',{method:'POST',
    headers:{'Content-Type':'application/json',...headers()},
    body:JSON.stringify(body)});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2); refresh();
}
async function refreshAlerts(){
  try{
    const a=await (await fetch('/api/v1/alerts',{headers:headers()})).json();
    if(!Array.isArray(a)) throw new Error('auth');
    document.getElementById('alerts').innerHTML=a.slice(0,15).map(x=>
      `<tr><td><input type="checkbox" class="alertcheck" value="${x.id}" aria-label="Select alert ${x.id}"></td><td>${x.id}</td><td>${x.priority||'P2'}</td><td>${x.severity}</td>`+
      `<td>${x.account_id}</td><td>${x.status}</td><td>${x.assignee||'—'}</td>`+
      `<td>${['assign','escalate','release','confirm_fraud','freeze'].map(act=>
        `<button class="small ghost" onclick="alertAction(${x.id},'${act}')">${act.replace('_',' ')}</button>`).join('')}</td></tr>`).join('')
      || '<tr><td colspan="8">No alerts yet — run the simulation.</td></tr>';
  }catch(e){
    document.getElementById('alerts').innerHTML=
      '<tr><td colspan="8">Enter API key to load the alert queue.</td></tr>';
  }
}
async function refreshWebhook(){
  try{
    const w=await (await fetch('/api/v1/webhooks/status',{headers:headers()})).json();
    document.getElementById('webhook').textContent = w.enabled
      ? `Enabled · signed=${w.signed} · ${w.deliveries.length} recent deliveries`
      : 'Not configured — set BANKSHIELD_WEBHOOK_URL (+ BANKSHIELD_WEBHOOK_SECRET for HMAC signing).';
  }catch(e){ document.getElementById('webhook').textContent='Enter API key to view webhook status.'; }
}
async function webhookTest(){
  const r=await fetch('/api/v1/webhooks/test',{method:'POST',headers:headers()});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2); refreshWebhook();
}
async function exportIncident(kind){
  const r=await fetch('/api/v1/incident/report.'+kind,{headers:headers()});
  const text=kind==='pdf'?'':await r.text();
  const blob=kind==='pdf'?await r.blob():new Blob([text],{type:kind==='json'?'application/json':'text/markdown'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob);
  a.download='bankshield-incident-report.'+kind; a.click();
}
let feedRetryMs=1000, lastEventId=0;
function connectFeed(){
  const k=document.getElementById('apikey').value;
  const qs=new URLSearchParams();
  if(k) qs.set('api_key',k);
  if(lastEventId) qs.set('last_event_id',lastEventId);
  const src=new EventSource('/api/v1/events/stream'+(qs.toString()?'?'+qs:''));
  const feed=document.getElementById('feed');
  src.onopen=()=>{feedRetryMs=1000;document.getElementById('livestate').textContent='● live (SSE, resume id '+lastEventId+')';};
  src.onerror=()=>{document.getElementById('livestate').textContent='● reconnecting in '+(feedRetryMs/1000)+'s…';
    src.close(); setTimeout(connectFeed,feedRetryMs);
    feedRetryMs=Math.min(feedRetryMs*2,30000);};
  src.addEventListener('replay_gap',()=>{refresh();});
  ['transaction_scored','login_scored','alert_action','demo_run','webhook_test','case_created','case_action','case_alert_linked','threat_intel_imported','feedback_reset','waf_block','chatbot_guard_block','bulk_alert_action','playbook_run_created','playbook_run_approved','federated_simulate','adaptive_threshold_feedback','mfa_challenge','mfa_verified','vault_store','backup_imported'].forEach(t=>{
    src.addEventListener(t,ev=>{
      const e=JSON.parse(ev.data); if(e.id) lastEventId=Math.max(lastEventId,e.id);
      const div=document.createElement('div');
      div.textContent=`${e.ts} · ${e.type} · ${JSON.stringify(e.data)}`;
      feed.prepend(div);
      while(feed.children.length>40) feed.lastChild.remove();
      refresh();
    });
  });
}
const _refresh=refresh;
async function refreshPhase2(){
  try{
    const c=await (await fetch('/api/v1/cases',{headers:headers()})).json();
    document.getElementById('cases').innerHTML = Array.isArray(c)&&c.length
      ? c.slice(0,6).map(x=>`#${x.id} ${x.title} · ${x.status} · ${x.priority} · ${x.alert_count} alerts`).join('<br>')
      : 'No cases yet — create one from the API (analyst role).';
    const t=await (await fetch('/api/v1/threat-intel',{headers:headers()})).json();
    const f=await (await fetch('/api/v1/feedback/weights',{headers:headers()})).json();
    document.getElementById('intel').innerHTML =
      `Blocklist entries: ${t.entries ?? '—'}<br>Feedback-adjusted rules: ${(f.weights||[]).length}` +
      ((f.weights||[]).slice(0,5).map(w=>`<br>${w.rule}: ${w.adjustment>0?'+':''}${w.adjustment}`).join(''));
  }catch(e){ document.getElementById('cases').textContent='Enter API key (viewer+) to load cases.'; }
}
async function refreshPhase3(){
  try{
    const g=await (await fetch('/api/v1/graph/export',{headers:headers()})).json();
    const nodes=(g.nodes||[]).slice(0,18);
    if(!nodes.length){document.getElementById('graphviz').textContent='No graph edges for this tenant yet — score transactions or run demo.';}
    else{
      const pos={}; const cx=260,cy=150,R=115;
      nodes.forEach((n,i)=>{const a=2*Math.PI*i/nodes.length;pos[n.id]=[cx+R*Math.cos(a),cy+R*Math.sin(a)];});
      const edges=(g.edges||[]).filter(e=>pos[e.source]&&pos[e.target]).slice(0,60)
        .map(e=>`<line x1="${pos[e.source][0]}" y1="${pos[e.source][1]}" x2="${pos[e.target][0]}" y2="${pos[e.target][1]}" stroke="#e8b93e66" stroke-width="1.5"/>`).join('');
      const circles=nodes.map(n=>`<g><circle cx="${pos[n.id][0]}" cy="${pos[n.id][1]}" r="${n.suspect?13:9}" fill="${n.suspect?'#ff5c5c':'#e8b93e'}"/><text x="${pos[n.id][0]}" y="${pos[n.id][1]-16}" fill="#f5eeda" font-size="9" text-anchor="middle">${n.id.slice(0,14)}</text></g>`).join('');
      document.getElementById('graphviz').innerHTML=
        `<svg viewBox="0 0 520 300" width="100%">${edges}${circles}</svg>`+
        `<div class="note">${g.summary.accounts} accounts · ${g.summary.edges} transfers · ${g.summary.suspects} suspects (red)</div>`;
    }
    const ch=await (await fetch('/api/v1/channels')).json();
    document.getElementById('channels').innerHTML=ch.channels.map(c=>
      `${c.label}: limit ₹${Number(c.max_amount).toLocaleString('en-IN')} · cooling ${c.cooling_minutes}m / cap ₹${Number(c.cooling_cap).toLocaleString('en-IN')}`).join('<br>');
  }catch(e){document.getElementById('graphviz').textContent='Graph unavailable.';}
}
async function refreshSecurity(){
  try{
    const sec=await (await fetch('/api/v1/security/status',{headers:headers()})).json();
    document.getElementById('security').innerHTML=
      `WAF: ${sec.waf_enabled?'ON':'OFF'} (${sec.waf_mode}) · blocked ${sec.waf_events.blocked}/${sec.waf_events.total} events<br>`+
      `Field encryption: ${sec.field_encryption.mode} · ${sec.field_encryption.key_source}<br>`+
      `MFA: OTP ${sec.mfa.otp_ttl_seconds}s expiry · max ${sec.mfa.otp_max_attempts} attempts · device binding<br>`+
      `Audit hash chain: ${sec.audit_chain.verified?'✅ verified':'❌ BROKEN'} (${sec.audit_chain.checked} entries)<br>`+
      `Headers: ${sec.security_headers.join(' · ')}`;
  }catch(e){document.getElementById('security').textContent='Enter API key (viewer+) to load security status.';}
}
async function verifyChain(){
  const r=await fetch('/api/v1/security/audit-chain/verify',{headers:headers()});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2);
}
async function exportBackup(){
  const r=await fetch('/api/v1/security/backup/export',{headers:headers()});
  const blob=new Blob([await r.text()],{type:'application/json'});
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob);
  a.download='bankshield-backup.json'; a.click();
}
async function refreshAdaptive(){
  try{
    const a=await (await fetch('/api/v1/adaptive/status',{headers:headers()})).json();
    const adapted=(a.thresholds||[]).filter(t=>t.adapted).length;
    document.getElementById('adaptive').innerHTML=
      `Tracked attacker actors: ${a.attackers.tracked_actors} · tactics: ${Object.entries(a.attackers.tactics_observed).map(([k,v])=>k+'×'+v).join(', ')||'none yet'}<br>`+
      `Adaptive threshold sets: ${(a.thresholds||[]).length} (${adapted} adapted from base 40/65/85)<br>`+
      `Federated learning: round ${a.federated.round} · cohort ${a.federated.cohort_size}/${a.federated.min_cohort} · raw data shared: never (simulation)<br>`+
      `Playbook runs: ${a.playbooks.runs} · approval required: yes`;
    const atk=await (await fetch('/api/v1/adaptive/attackers',{headers:headers()})).json();
    document.getElementById('attackers').innerHTML=Array.isArray(atk)&&atk.length
      ? atk.slice(0,6).map(x=>`${x.fingerprint} · ${x.primary_tactic} · risk ${x.actor_risk} · ${x.events} events · ${x.accounts_targeted} accounts`).join('<br>')
      : 'No attacker profiles yet — run scenarios or score a suspicious login.';
    const pb=await (await fetch('/api/v1/playbooks',{headers:headers()})).json();
    const runs=await (await fetch('/api/v1/playbooks/runs',{headers:headers()})).json();
    document.getElementById('playbooks').innerHTML=
      (pb.playbooks||[]).map(b=>`• ${b.title}`).join('<br>')+
      `<br><span class="note">Runs: ${Array.isArray(runs)?runs.length:0} · execution only after analyst approval (simulated)</span>`;
  }catch(e){document.getElementById('adaptive').textContent='Enter API key (viewer+) to load adaptive status.';}
}
async function runRedteam(){
  const names=['redteam_threshold_probing','redteam_deepfake_voice','redteam_chatbot_injection','redteam_federated_poisoning','redteam_graph_layering'];
  const el=document.getElementById('demo'); el.style.display='block'; el.textContent='Running red-team simulations…';
  const out={};
  for(const n of names){ const r=await fetch('/api/v1/scenarios/'+n+'/run',{method:'POST',headers:headers()}); out[n]=await r.json(); }
  el.textContent=JSON.stringify(out,null,2); refresh();
}
async function federatedSim(){
  const r=await fetch('/api/v1/federated/simulate?tenants=4',{method:'POST',headers:headers()});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2); refresh();
}
async function setLang(lang){
  document.documentElement.lang = lang==='hi' ? 'hi-Latn' : 'en';
  try{ const r=await (await fetch('/api/v1/i18n/labels?lang='+lang)).json();
    document.querySelectorAll('[data-i18n]').forEach(el=>{
      const v=r.labels[el.dataset.i18n]; if(v) el.textContent=v;});
  }catch(e){}
}
function toggleAll(box){document.querySelectorAll('.alertcheck').forEach(c=>c.checked=box.checked);}
async function bulkAction(){
  const ids=[...document.querySelectorAll('.alertcheck:checked')].map(c=>Number(c.value));
  const out=document.getElementById('bulkresult');
  if(!ids.length){out.textContent='No alerts selected.';return;}
  const r=await fetch('/api/v1/alerts/bulk-action',{method:'POST',
    headers:{'Content-Type':'application/json',...headers()},
    body:JSON.stringify({alert_ids:ids,action:document.getElementById('bulkaction').value,
      actor:'dashboard-analyst',assignee:'dashboard-analyst'})});
  const j=await r.json();
  out.textContent = j.succeeded!==undefined ? `Bulk: ${j.succeeded} ok, ${j.failed} failed` : JSON.stringify(j);
  refresh();
}
async function refreshWorkflow(){
  try{
    const f=await (await fetch('/api/v1/filters',{headers:headers()})).json();
    document.getElementById('filters').innerHTML = Array.isArray(f)&&f.length
      ? f.map(x=>`#${x.id} ${x.name} · ${JSON.stringify(x.criteria)} <button class="small ghost" onclick="applyFilter(${x.id})">Apply</button>`).join('<br>')
      : 'No saved filters yet.';
    const s=await (await fetch('/api/v1/exports/schedules',{headers:headers()})).json();
    document.getElementById('schedules').innerHTML = (s.schedules||[]).length
      ? s.schedules.map(x=>`#${x.id} ${x.name} · ${x.format}/${x.cadence} · next ${x.next_run_ts} <button class="small ghost" onclick="runSchedule(${x.id})">Run now (sim)</button>`).join('<br>')
      : 'No export schedules yet (simulation).';
  }catch(e){document.getElementById('filters').textContent='Enter API key to load workflow.';}
}
async function saveFilter(){
  const name=document.getElementById('filtername').value||'My filter';
  const status=document.getElementById('filterstatus').value;
  await fetch('/api/v1/filters',{method:'POST',headers:{'Content-Type':'application/json',...headers()},
    body:JSON.stringify({name:name,owner:'dashboard-analyst',criteria:status?{status:status}:{}})});
  refreshWorkflow();
}
async function applyFilter(id){
  const r=await fetch('/api/v1/filters/'+id+'/apply',{headers:headers()});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2);
}
async function createSchedule(){
  const name=document.getElementById('schedname').value||'Daily incident export';
  await fetch('/api/v1/exports/schedules',{method:'POST',headers:{'Content-Type':'application/json',...headers()},
    body:JSON.stringify({name:name,owner:'dashboard-analyst',format:'json',
      cadence:document.getElementById('schedcadence').value,criteria:{status:'OPEN'}})});
  refreshWorkflow();
}
async function runSchedule(id){
  const r=await fetch('/api/v1/exports/schedules/'+id+'/run',{method:'POST',headers:headers()});
  const el=document.getElementById('demo'); el.style.display='block';
  el.textContent=JSON.stringify(await r.json(),null,2); refreshWorkflow();
}
refresh=async function(){ await _refresh(); refreshAlerts(); refreshWebhook(); refreshPhase2(); refreshPhase3(); refreshSecurity(); refreshAdaptive(); refreshWorkflow(); };
refresh(); setInterval(refresh, 10000); connectFeed();
</main>
</script></body></html>
"""
