"""Purple-blue-golden professional SOC frontend v2.0.0 — 8 layers (server-rendered, no external assets).

Charts from /api/v1/stats/series — no CDN, no tracking. Phase 2: SSE live
feed, analyst alert actions wired to the API, incident export, webhook status.
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="BankShield AI purple blue golden SOC frontend — defensive prototype, synthetic data only">
<meta name="theme-color" content="#4c1d95">
<title>BankShield AI — SOC Dashboard v2.0.0 · Professional Frontend — 8 Layers</title>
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
:root{--gold:#f2c14e;--gold2:#ffe29a;--purple:#8b5cf6;--blue:#2563eb;--cyan:#38bdf8;--text:#f7f2ff;--muted:#c9bfe8;--line:rgba(242,193,78,.38)}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{background:radial-gradient(900px 500px at 10% -10%,#6d28d9 0,transparent 55%),radial-gradient(900px 600px at 95% 0,#1d4ed8 0,transparent 55%),linear-gradient(145deg,#07051a,#160b3d 45%,#071a4d);color:var(--text);padding:0 22px 36px;min-height:100vh}
.topbar{position:sticky;top:0;z-index:20;display:flex;gap:14px;align-items:center;justify-content:space-between;padding:13px 4px;background:linear-gradient(90deg,rgba(76,29,149,.94),rgba(30,64,175,.94));border-bottom:1px solid var(--line);backdrop-filter:blur(14px)}
.brand{font-weight:900;color:var(--gold2)}nav{display:flex;gap:8px;flex-wrap:wrap}nav a{color:#fff;text-decoration:none;padding:8px 11px;border-radius:999px;border:1px solid rgba(255,255,255,.25)}nav a:hover,nav a:focus-visible{background:linear-gradient(90deg,var(--purple),var(--blue));outline:2px solid var(--gold)}
main{max-width:1440px;margin:0 auto}.hero{margin:26px 0 18px;padding:28px;border-radius:26px;background:linear-gradient(120deg,rgba(109,40,217,.9),rgba(37,99,235,.85) 58%,rgba(242,193,78,.3));border:1px solid var(--line);box-shadow:0 24px 70px rgba(0,0,0,.38)}
h1{color:#fff;font-size:clamp(32px,5vw,56px);line-height:1.02}h1 .accent{color:var(--gold2)}.sub{color:#ede9fe;font-size:clamp(15px,2vw,19px)}
.card,.panel{background:linear-gradient(155deg,rgba(43,22,102,.88),rgba(10,42,110,.82));border-color:var(--line);border-radius:18px;box-shadow:0 14px 36px rgba(0,0,0,.25)}
.card .n{color:var(--gold2);overflow-wrap:anywhere}.card .l,.note,.bar-row .name{color:var(--muted)}.panel h3,.section-title{color:var(--gold2)}
.grid{grid-template-columns:repeat(auto-fit,minmax(min(340px,100%),1fr));gap:16px}
button{background:linear-gradient(90deg,var(--gold),#f59e0b);color:#241047;border-radius:11px}button.ghost{background:linear-gradient(90deg,rgba(139,92,246,.3),rgba(37,99,235,.3));color:#fff;border-color:var(--gold)}button[aria-pressed="true"]{background:linear-gradient(90deg,var(--purple),var(--blue));color:#fff;box-shadow:inset 0 0 0 2px var(--gold)}
input,select{background:rgba(7,5,26,.9);color:var(--text);border-color:var(--line);border-radius:11px;max-width:100%}
.table-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:18px;background:rgba(13,10,42,.85)}table{min-width:760px;background:transparent}th{color:var(--gold2);background:linear-gradient(90deg,rgba(91,33,182,.7),rgba(29,78,216,.7))}
.bar{background:linear-gradient(90deg,var(--purple),var(--cyan),var(--gold));border-radius:999px}pre{background:rgba(7,5,26,.94);border:1px solid var(--line)}
canvas.chart{width:100%;height:220px;display:block;background:linear-gradient(160deg,rgba(76,29,149,.4),rgba(29,78,216,.32));border:1px solid rgba(255,255,255,.16);border-radius:14px}
.health-ring{width:150px;height:150px;border-radius:50%;display:grid;place-items:center;margin:8px auto;background:conic-gradient(var(--gold) calc(var(--score,0)*1%),rgba(255,255,255,.14) 0);position:relative}.health-ring:before{content:"";position:absolute;inset:14px;border-radius:50%;background:linear-gradient(145deg,#2e1065,#172554)}.health-ring strong{position:relative;font-size:34px;color:var(--gold2)}
.model-card{border:1px solid rgba(255,255,255,.17);border-radius:14px;padding:13px;margin:10px 0;background:rgba(255,255,255,.055)}.badge{display:inline-block;padding:3px 8px;border-radius:999px;background:linear-gradient(90deg,var(--purple),var(--blue));color:#fff;font-size:12px;font-weight:800}.badge.gold{background:linear-gradient(90deg,var(--gold),#f59e0b);color:#241047}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:14px 0}.toolbar input[type=search]{flex:1 1 240px}
:focus-visible{outline:3px solid var(--gold2);outline-offset:3px}.skip{background:var(--gold);color:#241047}
@media(max-width:900px){body{padding:0 14px 28px}.topbar{align-items:flex-start;flex-direction:column}.hero{padding:22px}.bar-row .name{width:120px}}
@media(max-width:640px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.card{padding:13px}.card .n{font-size:22px}button{width:100%;margin-right:0}.small{width:auto}nav a{padding:7px 9px;font-size:13px}.hero{border-radius:20px}canvas.chart{height:180px}}

/* ===== v2.0.0 Professional Frontend — Layer 1 design tokens ===== */
:root{--bs-purple:#7c3aed;--bs-purple-deep:#4c1d95;--bs-blue:#2563eb;--bs-blue-deep:#1e40af;--bs-gold:#f2c14e;--bs-gold-light:#ffe29a;--bs-cyan:#38bdf8;--bs-ink:#07051a;--bs-surface:rgba(24,16,64,.88);--bs-text:#f7f2ff;--bs-muted:#c9bfe8;--bs-danger:#ff5c5c;--bs-warning:#ffb84d;--bs-success:#7dd87d;--bs-radius-sm:10px;--bs-radius-md:14px;--bs-radius-lg:18px;--bs-radius-xl:26px;--bs-space-1:4px;--bs-space-2:8px;--bs-space-3:12px;--bs-space-4:16px;--bs-space-5:22px;--bs-space-6:28px;--bs-shadow-card:0 14px 36px rgba(0,0,0,.25);--bs-shadow-hero:0 24px 70px rgba(0,0,0,.38)}
.layer{scroll-margin-top:92px;margin:22px 0}
.layer-head{display:flex;flex-wrap:wrap;gap:10px;align-items:center;justify-content:space-between;margin:0 0 12px}
.layer-kicker{font-size:12px;font-weight:900;letter-spacing:.14em;text-transform:uppercase;color:var(--bs-gold-light)}
.layer-title{font-size:clamp(20px,2.4vw,28px);margin:2px 0;color:#fff}
.layer-summary{color:var(--bs-muted);max-width:860px;margin:4px 0 0}
.token-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.token{border:1px solid rgba(255,255,255,.18);border-radius:var(--bs-radius-md);padding:14px;background:rgba(255,255,255,.055)}
.swatch{height:42px;border-radius:var(--bs-radius-sm);margin-bottom:9px;border:1px solid rgba(255,255,255,.25)}
.status-pill{display:inline-flex;gap:8px;align-items:center;padding:7px 12px;border-radius:999px;border:1px solid var(--line);background:rgba(7,5,26,.55);color:var(--bs-gold-light);font-weight:800;font-size:13px}
.kpi-context{display:flex;flex-wrap:wrap;gap:10px;margin:-6px 0 18px}
.explain-bar{display:grid;grid-template-columns:minmax(130px,1fr) 2fr 64px;gap:10px;align-items:center;margin:7px 0;font-size:13px}
.explain-track{height:13px;border-radius:999px;background:rgba(255,255,255,.13);overflow:hidden}
.explain-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,var(--bs-purple),var(--bs-blue),var(--bs-gold))}
.explain-fill.negative{background:linear-gradient(90deg,var(--bs-success),var(--bs-cyan))}
.compliance-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
footer{margin-top:30px;padding:20px;border:1px solid var(--line);border-radius:var(--bs-radius-lg);background:linear-gradient(120deg,rgba(76,29,149,.75),rgba(30,64,175,.7));color:var(--bs-muted)}
/* Layer 2: desktop side-rail layout/navigation */
.side-rail{position:fixed;left:0;top:0;bottom:0;width:232px;z-index:30;padding:20px 14px;overflow:auto;background:linear-gradient(180deg,rgba(46,16,101,.97),rgba(23,37,84,.97));border-right:1px solid var(--line)}
.side-rail .rail-brand{color:var(--bs-gold-light);font-weight:900;line-height:1.25;margin-bottom:6px}
.side-rail .rail-sub{color:var(--bs-muted);font-size:12px;margin-bottom:18px}
.side-rail a{display:block;color:#fff;text-decoration:none;padding:10px 11px;border-radius:12px;margin:5px 0;border:1px solid transparent}
.side-rail a:hover,.side-rail a:focus-visible{background:linear-gradient(90deg,rgba(124,58,237,.75),rgba(37,99,235,.75));border-color:var(--bs-gold);outline:none}
.side-rail .rail-num{color:var(--bs-gold);font-weight:900;margin-right:7px}
@media(min-width:1181px){body{padding-left:254px}.topbar{margin-left:-8px}}
@media(max-width:1180px){.side-rail{position:static;width:auto;display:flex;gap:8px;align-items:center;overflow-x:auto;padding:10px 4px;border-right:0;border-bottom:1px solid var(--line)}.side-rail .rail-brand,.side-rail .rail-sub{display:none}.side-rail a{white-space:nowrap;margin:0}}
/* ===== Futuristic 4D depth: glass, parallax, glow (usable SOC) ===== */
body{perspective:1600px}
body:before{content:"";position:fixed;inset:-20%;z-index:-2;pointer-events:none;background:radial-gradient(620px 420px at 18% 12%,rgba(124,58,237,.5),transparent 62%),radial-gradient(700px 480px at 86% 8%,rgba(37,99,235,.48),transparent 62%),radial-gradient(520px 380px at 72% 88%,rgba(242,193,78,.2),transparent 62%);animation:bsAurora 18s ease-in-out infinite alternate}
body:after{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background-image:linear-gradient(rgba(255,255,255,.045) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.045) 1px,transparent 1px);background-size:44px 44px;mask-image:radial-gradient(ellipse at 50% 0,#000 0,transparent 72%);transform:perspective(900px) rotateX(58deg) translateY(-32%);transform-origin:top;opacity:.55}
@keyframes bsAurora{from{transform:translate3d(-2%,-1%,0) scale(1)}to{transform:translate3d(2%,2%,0) scale(1.06)}}
@keyframes bsGlowPulse{0%,100%{box-shadow:0 18px 48px rgba(0,0,0,.34),0 0 0 rgba(242,193,78,0)}50%{box-shadow:0 24px 64px rgba(0,0,0,.42),0 0 34px rgba(124,58,237,.34)}}
.hero{position:relative;overflow:hidden;transform-style:preserve-3d;animation:bsGlowPulse 7s ease-in-out infinite;background:linear-gradient(120deg,rgba(109,40,217,.82),rgba(37,99,235,.76) 58%,rgba(242,193,78,.32));backdrop-filter:blur(18px) saturate(1.25)}
.hero:before{content:"";position:absolute;inset:-60% -20%;background:conic-gradient(from 210deg,transparent,rgba(255,226,154,.22),transparent 28%,rgba(56,189,248,.2),transparent 55%);animation:bsAurora 12s linear infinite alternate;pointer-events:none}
.hero>*{position:relative;transform:translateZ(34px)}
.card,.panel,.token{position:relative;background:linear-gradient(155deg,rgba(76,29,149,.58),rgba(30,64,175,.5));backdrop-filter:blur(16px) saturate(1.22);box-shadow:0 18px 44px rgba(0,0,0,.34),inset 0 1px 0 rgba(255,255,255,.18);transform-style:preserve-3d;transition:transform .28s ease,box-shadow .28s ease,border-color .28s ease}
.card:hover,.panel:hover,.token:hover{border-color:rgba(255,226,154,.72);box-shadow:0 28px 64px rgba(0,0,0,.46),0 0 30px rgba(124,58,237,.3),inset 0 1px 0 rgba(255,255,255,.24)}
.tilt{will-change:transform}
.tilt>*{transform:translateZ(18px)}
.topbar,.side-rail{backdrop-filter:blur(18px) saturate(1.25);box-shadow:0 18px 44px rgba(0,0,0,.34)}
canvas.chart{box-shadow:inset 0 1px 0 rgba(255,255,255,.16),0 16px 36px rgba(0,0,0,.3)}
#ringviz svg,#graphviz svg{filter:drop-shadow(0 16px 22px rgba(0,0,0,.42));transform:perspective(1000px) rotateX(7deg);transform-origin:center bottom}
.health-ring{filter:drop-shadow(0 0 24px rgba(242,193,78,.36));transform:translateZ(26px)}
button{box-shadow:0 10px 24px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.35);transition:transform .18s ease,box-shadow .18s ease}
button:hover{transform:translateY(-2px);box-shadow:0 16px 32px rgba(0,0,0,.36),0 0 22px rgba(242,193,78,.28)}
.depth-badge{display:inline-block;padding:4px 10px;border-radius:999px;background:linear-gradient(90deg,var(--bs-purple),var(--bs-blue));border:1px solid var(--bs-gold);color:#fff;font-weight:900;letter-spacing:.08em}
@media (prefers-reduced-motion: reduce){body:before,.hero,.hero:before{animation:none!important}.card,.panel,.token,button{transition:none!important}.tilt{transform:none!important}#ringviz svg,#graphviz svg{transform:none}}
@media(max-width:640px){body:after{display:none}.hero>*{transform:none}.tilt>*{transform:none}}
</style></head><body>
<a class="skip" href="#alerts-heading" data-i18n="skip_to_alerts">Skip to alert queue</a>
<header class="topbar"><div class="brand">🛡️ BankShield AI · v2.0.0 Professional Frontend — 8 Layers</div><nav aria-label="Dashboard sections"><a href="#overview" data-i18n="overview">Overview</a><a href="#charts" data-i18n="live_charts">Live charts</a><a href="#fraud-rings" data-i18n="fraud_ring_graph">Fraud ring graph</a><a href="#models" data-i18n="model_monitoring">Model monitoring</a><a href="#alerts-heading" data-i18n="alert_queue">Analyst alert queue</a></nav><div role="group" aria-label="Language / Bhasha"><span data-i18n="language">Language</span>: <button class="small ghost" id="lang-en" aria-pressed="true" onclick="setLang('en')" aria-label="English">EN</button><button class="small ghost" id="lang-hi" aria-pressed="false" onclick="setLang('hi')" aria-label="Hindi (Roman)">HI</button></div></header>
<aside class="side-rail" id="layer-layout" data-layer="2" aria-label="Professional frontend 8 layers navigation">
<div class="rail-brand">BankShield AI<br>v2.0.0</div><div class="rail-sub">Professional SOC · Purple + Blue + Golden · synthetic data only</div>
<a href="#layer-design-system"><span class="rail-num">1</span><span data-i18n="design_system">Layer 1 · Design system</span></a>
<a href="#layer-layout"><span class="rail-num">2</span><span data-i18n="layout_navigation">Layer 2 · Layout &amp; navigation</span></a>
<a href="#overview"><span class="rail-num">3</span><span data-i18n="kpi_overview">Layer 3 · KPI overview</span></a>
<a href="#charts"><span class="rail-num">4</span><span data-i18n="live_feed">Layer 4 · Live charts &amp; feed</span></a>
<a href="#alerts-heading"><span class="rail-num">5</span><span data-i18n="alert_cases">Layer 5 · Alerts &amp; cases</span></a>
<a href="#fraud-rings"><span class="rail-num">6</span><span data-i18n="fraud_graph">Layer 6 · Fraud graph &amp; rings</span></a>
<a href="#models"><span class="rail-num">7</span><span data-i18n="explainability">Layer 7 · Models &amp; explainability</span></a>
<a href="#executive-compliance"><span class="rail-num">8</span><span data-i18n="executive_compliance">Layer 8 · Executive &amp; compliance</span></a>
</aside>
<main aria-label="BankShield SOC dashboard">
<section class="hero" id="overview"><h1>🛡️ BankShield <span class="accent">AI</span></h1><div class="sub" data-i18n="subtitle">Real-time bank fraud firewall — defensive prototype · synthetic data only · paisa jaane se pehle transaction roko</div><p class="note">v2.0.0 · Professional Frontend Upgrade — 8 Layers · Phase 5 Level 5 Final · Analyst Workflow · Purple + Blue + Golden SOC · <span class='depth-badge'>FUTURISTIC 4D DEPTH</span></p></section>
<section class="layer" id="layer-design-system" data-layer="1" aria-labelledby="layer1-title">
<div class="layer-head"><div><div class="layer-kicker">Layer 1 · Design system / tokens</div><h2 class="layer-title" id="layer1-title" data-i18n="professional_frontend">Professional frontend — 8 layers</h2><p class="layer-summary">Futuristic 4D glass depth with layered parallax and glow — one purple + blue + golden token system for colour, typography, spacing, radius and elevation across the whole SOC. Layer 2 adds the side-rail layout and sticky navigation.</p></div><span class="status-pill">● v2.0.0 · synthetic only</span></div>
<div class="token-grid" aria-label="Design tokens">
<div class="token"><div class="swatch" style="background:#7c3aed"></div><strong>Purple</strong><div class="note">#7c3aed · primary</div></div>
<div class="token"><div class="swatch" style="background:#2563eb"></div><strong>Blue</strong><div class="note">#2563eb · trust / data</div></div>
<div class="token"><div class="swatch" style="background:#f2c14e"></div><strong>Golden</strong><div class="note">#f2c14e · accent / action</div></div>
<div class="token"><div class="swatch" style="background:linear-gradient(90deg,#7c3aed,#2563eb,#f2c14e)"></div><strong>Gradient</strong><div class="note">purple → blue → golden</div></div>
<div class="token"><strong>Radius</strong><div class="note">10 / 14 / 18 / 26 px</div></div>
<div class="token"><strong>Breakpoints</strong><div class="note">640 / 900 / 1180 px</div></div>
</div></section>
<div class="layer" data-layer="3"><div class="layer-kicker">Layer 3 · KPI / overview</div></div><div class="cards" id="cards" aria-live="polite"></div><div class="kpi-context" id="kpiccontext" aria-live="polite"><span class="status-pill">Loading queue context…</span></div>
<div class="layer" data-layer="4"><div class="layer-kicker">Layer 4 · Live charts / feed</div></div><section class="grid" id="charts" aria-label="Live charts and health">
  <div class="panel"><h3 data-i18n="health_score">Health score</h3><div id="healthscore" class="note">Loading health…</div></div>
  <div class="panel"><h3 data-i18n="live_charts">Live charts</h3><canvas id="scoreChart" class="chart" role="img" aria-label="Live score distribution chart"></canvas><div class="note">Purple-blue-gold live chart from synthetic decision scores. Bars below are the accessible data view.</div></div>
  <div class="panel"><h3>Decision mix</h3><canvas id="decisionChart" class="chart" role="img" aria-label="Live decision mix chart"></canvas><div id="decisionLegend" class="note">Loading decisions…</div></div>
</section>
<section class="grid">
  <div class="panel" id="fraud-rings"><h3 data-i18n="fraud_ring_graph">Fraud ring graph</h3><div id="ringviz" class="note" aria-live="polite">Loading fraud-ring visualization…</div><div class="note">Golden transfer edges · blue shared-IP · purple shared-device. Review signal, not proof.</div></div>
  <div class="panel" id="models"><h3 data-i18n="model_monitoring">Model monitoring</h3><div id="modelmonitoring" class="note" aria-live="polite">Loading model monitoring…</div></div>
</section>
<section class="grid layer" data-layer="6" aria-label="Fraud ring evolution and forecast">
<div class="panel"><h3 data-i18n="ring_forecast">Ring evolution &amp; forecast</h3><div id="ringforecast" class="note" aria-live="polite">Loading ring evolution and forecast…</div><div class="note">Planning aid only — review signal, not proof, not a prediction about real people.</div></div>
<div class="panel"><h3 data-i18n="alert_correlation">Alert correlation</h3><div id="alertcorrelation" class="note" aria-live="polite">Loading alert correlation…</div></div>
</section>
<section class="grid layer" data-layer="7" aria-label="Model explainability">
<div class="panel"><h3>Explainability · SHAP-like contributions</h3><div id="explainability" class="note" aria-live="polite">Loading explainability simulation…</div><button class="small ghost" onclick="refreshExplainability()">Re-run explainability</button><div class="note">Transparent simulation weights — not a real SHAP explainer or trained model.</div></div>
<div class="panel"><h3>Model governance</h3><div class="note">Champion/challenger registry, A/B simulation, fairness audit and monitoring alerts all require analyst review. Nothing auto-retrains or auto-promotes.</div></div>
</section>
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
<div class="layer" data-layer="5"><div class="layer-kicker">Layer 5 · Alert queue / cases</div></div><h3 id="alerts-heading" class="section-title" tabindex="-1" data-i18n="alert_queue">Analyst alert queue</h3><div class="toolbar"><input id="alertsearch" type="search" data-i18n-placeholder="search_alerts" placeholder="Search alerts by account, status, priority" aria-label="Search alerts" oninput="renderAlerts()"><select id="alertpriority" aria-label="Filter by priority" onchange="renderAlerts()"><option value="">All priorities</option><option>P1</option><option>P2</option><option>P3</option></select><span id="alertcount" role="status" aria-live="polite"></span></div>
<div role="group" aria-label="Bulk alert actions">
<label><input type="checkbox" id="selectall" onchange="toggleAll(this)"> <span data-i18n="select_all">Select all alerts</span></label>
<select id="bulkaction" aria-label="Bulk action"><option value="assign">assign</option><option value="escalate">escalate</option><option value="release">release</option><option value="confirm_fraud">confirm fraud</option><option value="freeze">freeze</option></select>
<button class="small" onclick="bulkAction()" data-i18n="bulk_action">Bulk action on selected alerts</button>
<span id="bulkresult" role="status" aria-live="polite"></span></div>
<div class="table-wrap"><table aria-label="Analyst alert queue"><thead><tr><th scope="col">Select</th><th scope="col">ID</th><th>Priority</th><th>Severity</th><th>Account</th><th>Status</th><th>Assignee</th><th>Actions</th></tr></thead>
<tbody id="alerts"></tbody></table></div>
<pre id="demo" style="display:none"></pre>
<h3 class="section-title" data-i18n="recent_decisions">Recent decisions</h3>
<div class="table-wrap"><table aria-label="Recent decisions"><thead><tr><th>Transaction</th><th>Account</th><th>Amount (₹)</th><th>Score</th><th>Decision</th><th>Top signal</th></tr></thead>
<tbody id="rows"></tbody></table></div>
<section class="layer" id="executive-compliance" data-layer="8" aria-labelledby="layer8-title">
<div class="layer-head"><div><div class="layer-kicker">Layer 8 · Executive / compliance / accessibility polish</div><h2 class="layer-title" id="layer8-title" data-i18n="executive_summary">Executive summary</h2><p class="layer-summary">Board-ready synthetic summary and honest compliance mapping. Mapping is not certification, audit evidence or a compliance claim.</p></div><a class="status-pill" href="/executive">Open executive page ↗</a></div>
<div class="compliance-grid">
<div class="panel"><h3 data-i18n="executive_summary">Executive summary</h3><div id="executivesummary" class="note" aria-live="polite">Loading executive summary…</div></div>
<div class="panel"><h3 data-i18n="compliance_mapping">Compliance mapping (not certification)</h3><div id="compliancemapping" class="note" aria-live="polite">Loading compliance mapping…</div></div>
<div class="panel"><h3>Accessibility polish</h3><div class="note">Skip link · semantic landmarks · focus-visible · aria-live updates · labelled charts and graphs with data fallback · keyboard-operable controls · reduced-motion support · Roman Hindi toggle.</div></div>
</div></section>
<footer><strong>BankShield AI v2.0.0</strong> · Professional Frontend Upgrade — 8 Layers · Purple + Blue + Golden SOC<br>Defensive prototype · synthetic data only · no real bank system is connected.</footer><div class="note">Prototype only: all data is synthetic, no real bank system is connected.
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
    allAlerts=a; renderAlerts();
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
let allAlerts=[];
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function drawBars(id,values,labels){const c=document.getElementById(id);if(!c)return;const dpr=window.devicePixelRatio||1;const w=c.clientWidth||640,h=c.clientHeight||220;c.width=w*dpr;c.height=h*dpr;const x=c.getContext('2d');x.scale(dpr,dpr);x.clearRect(0,0,w,h);const max=Math.max(...values,1);const bw=w/Math.max(values.length,1);values.forEach((v,i)=>{const bh=(h-48)*v/max;const g=x.createLinearGradient(0,h-bh,0,h);g.addColorStop(0,'#f2c14e');g.addColorStop(.45,'#38bdf8');g.addColorStop(1,'#7c3aed');x.fillStyle=g;x.beginPath();if(x.roundRect)x.roundRect(i*bw+8,h-28-bh,Math.max(8,bw-16),bh,7);else x.rect(i*bw+8,h-28-bh,Math.max(8,bw-16),bh);x.fill();x.fillStyle='#f7f2ff';x.font='12px system-ui';x.textAlign='center';x.fillText(String(v),i*bw+bw/2,h-34-bh);x.fillStyle='#c9bfe8';x.fillText(labels[i]||'',i*bw+bw/2,h-8);});}
async function refreshFrontend(){
  try{const h=await (await fetch('/api/v1/phase5/health',{headers:headers()})).json();
    document.getElementById('healthscore').innerHTML=`<div class="health-ring" style="--score:${h.score}"><strong>${h.score}</strong></div><div style="text-align:center"><span class="badge gold">Grade ${esc(h.grade)}</span> <span class="badge">${esc(h.status)}</span></div><p>${Object.entries(h.components||{}).map(([k,v])=>`${esc(k)}: ${v}`).join(' · ')}</p><p>${esc(h.note||'')}</p>`;
  }catch(e){document.getElementById('healthscore').textContent='Health unavailable — enter API key if configured.';}
  try{const s=await (await fetch('/api/v1/stats',{headers:headers()})).json();const vals=[s.allowed||0,s.step_up||0,s.held||0,s.blocked||0];drawBars('decisionChart',vals,['Allow','Step-up','Hold','Block']);document.getElementById('decisionLegend').textContent=`Allow ${vals[0]} · Step-up ${vals[1]} · Hold ${vals[2]} · Block ${vals[3]}`;
    const series=await (await fetch('/api/v1/stats/series',{headers:headers()})).json();drawBars('scoreChart',series.score_histogram||[],(series.score_histogram||[]).map((_,i)=>String(i*10)));
  }catch(e){}
  try{const g=await (await fetch('/api/v1/graph/fraud-rings/visualization',{headers:headers()})).json();const el=document.getElementById('ringviz');
    if(!(g.nodes||[]).length){el.innerHTML='No fraud ring in this tenant yet — score linked synthetic transfers or run scenarios, then refresh. Empty graph is shown honestly.';}
    else{const W=g.canvas?.width||420,H=g.canvas?.height||440;const pos={};g.nodes.forEach(n=>pos[n.id]=n);const colors={transfer:'#f2c14e',shared_ip:'#38bdf8',shared_device:'#a78bfa'};
      const edges=(g.edges||[]).filter(e=>pos[e.source]&&pos[e.target]).map(e=>`<line x1="${pos[e.source].x}" y1="${pos[e.source].y}" x2="${pos[e.target].x}" y2="${pos[e.target].y}" stroke="${colors[e.type]||'#f2c14e'}" stroke-width="2.5" opacity=".9"><title>${esc(e.type)}</title></line>`).join('');
      const nodes=g.nodes.map(n=>`<g><circle cx="${n.x}" cy="${n.y}" r="${n.radius||12}" fill="${n.suspect?'#7c3aed':'#2563eb'}" stroke="#f2c14e" stroke-width="2.5"><title>${esc(n.id)} risk ${esc(n.risk_score??'')}</title></circle><text x="${n.x}" y="${n.y-(n.radius||12)-5}" fill="#f7f2ff" font-size="10" text-anchor="middle">${esc(String(n.id).slice(0,16))}</text></g>`).join('');
      el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Fraud ring graph with ${g.node_count} nodes and ${g.edge_count} edges">${edges}${nodes}</svg><div>${g.ring_count} ring(s) · ${g.node_count} nodes · ${g.edge_count} edges</div>`;}
  }catch(e){document.getElementById('ringviz').textContent='Fraud-ring graph unavailable — enter API key if configured.';}
  try{const m=await (await fetch('/api/v1/models/monitoring',{headers:headers()})).json();
    document.getElementById('modelmonitoring').innerHTML=(m.models||[]).map(model=>{const pts=(model.series||[]).map((p,i)=>`${i*12},${58-(p.f1*48)}`).join(' ');return `<article class="model-card"><strong>${esc(model.name)}</strong> <span class="badge ${model.health==='healthy'?'gold':''}">${esc(model.health)}</span><div>F1 ${model.latest?.f1} · PSI ${model.feature_psi} (${esc(model.psi_band)}) · p95 ${model.latest?.latency_p95_ms} ms · errors ${((model.latest?.error_rate||0)*100).toFixed(2)}%</div><svg viewBox="0 0 276 64" width="100%" role="img" aria-label="${esc(model.name)} F1 trend"><polyline points="${pts}" fill="none" stroke="#38bdf8" stroke-width="4" opacity=".55" transform="translate(0 3)"/><polyline points="${pts}" fill="none" stroke="#f2c14e" stroke-width="2.5"/></svg><div class="note">${(model.health_reasons||[]).map(esc).join(' · ')||'No threshold alert. Analyst review still required; no auto-retrain.'}</div></article>`;}).join('')||'No models registered.';
  }catch(e){document.getElementById('modelmonitoring').textContent='Model monitoring unavailable — enter API key if configured.';}
}
function renderAlerts(){
  const q=(document.getElementById('alertsearch')?.value||'').toLowerCase();const pr=document.getElementById('alertpriority')?.value||'';
  const rows=allAlerts.filter(x=>(!pr||x.priority===pr)&&(!q||JSON.stringify(x).toLowerCase().includes(q))).slice(0,25);
  const count=document.getElementById('alertcount');if(count)count.textContent=rows.length+' alert(s) shown';
  document.getElementById('alerts').innerHTML=rows.map(x=>`<tr><td><input type="checkbox" class="alertcheck" value="${x.id}" aria-label="Select alert ${x.id}"></td><td>${x.id}</td><td>${esc(x.priority||'P2')}</td><td>${esc(x.severity)}</td><td>${esc(x.account_id)}</td><td>${esc(x.status)}</td><td>${esc(x.assignee||'—')}</td><td>${['assign','escalate','release','confirm_fraud','freeze'].map(act=>`<button class="small ghost" onclick="alertAction(${x.id},'${act}')">${act.replace('_',' ')}</button>`).join('')}</td></tr>`).join('')||'<tr><td colspan="8">No matching alerts.</td></tr>';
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
        .map(e=>`<line x1="${pos[e.source][0]}" y1="${pos[e.source][1]}" x2="${pos[e.target][0]}" y2="${pos[e.target][1]}" stroke="#f2c14e" stroke-width="1.5"/>`).join('');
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
  document.documentElement.lang = lang==='hi' ? 'hi-Latn' : 'en'; try{localStorage.setItem('bankshield-lang',lang);}catch(e){} document.getElementById('lang-en')?.setAttribute('aria-pressed',String(lang==='en')); document.getElementById('lang-hi')?.setAttribute('aria-pressed',String(lang==='hi'));
  try{ const r=await (await fetch('/api/v1/i18n/labels?lang='+lang)).json();
    document.querySelectorAll('[data-i18n]').forEach(el=>{
      const v=r.labels[el.dataset.i18n]; if(v) el.textContent=v;}); document.querySelectorAll('[data-i18n-placeholder]').forEach(el=>{const v=r.labels[el.dataset.i18nPlaceholder]; if(v) el.placeholder=v;});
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

function initTilt(){
  if(window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if(!window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
  document.querySelectorAll('.hero,.card,.panel,.token').forEach(el=>{
    el.classList.add('tilt');
    el.addEventListener('pointermove',ev=>{
      const r=el.getBoundingClientRect();
      const x=(ev.clientX-r.left)/r.width-.5, y=(ev.clientY-r.top)/r.height-.5;
      el.style.transform=`perspective(1100px) rotateX(${(-y*5).toFixed(2)}deg) rotateY(${(x*6).toFixed(2)}deg) translateY(-3px)`;
    });
    el.addEventListener('pointerleave',()=>{el.style.transform='';});
  });
}
async function refreshProfessional(){
  try{const q=await (await fetch('/api/v1/analyst/queue-summary',{headers:headers()})).json();
    document.getElementById('kpiccontext').innerHTML=`<span class="status-pill">Open alerts: ${q.open_alerts??q.open??'—'}</span><span class="status-pill">P1: ${q.p1_open??q.p1_alerts??q.p1??'—'}</span><span class="status-pill">SLA breached: ${q.sla_breached_open??q.sla_breached??'—'}</span><span class="status-pill">Tenant: ${esc(document.getElementById('tenant')?.value||'default-bank')}</span>`;
  }catch(e){document.getElementById('kpiccontext').innerHTML='<span class="status-pill">Queue context needs API key if configured</span>';}
  try{const c=await (await fetch('/api/v1/alerts/correlation',{headers:headers()})).json();
    const clusters=c.clusters||c.correlations||[];
    document.getElementById('alertcorrelation').innerHTML=clusters.length?clusters.slice(0,5).map(x=>`<div><span class="badge">${esc(x.pattern||x.type||'cluster')}</span> ${esc(x.account_id||x.key||'')} · ${x.alert_count??(x.alert_ids||[]).length} alerts · score ${x.correlation_score??'—'}<div class="note">${esc(x.hypothesis||x.suggestion||x.dedupe_suggestion||'Review together as one case.')}</div></div>`).join(''):'No correlated alert clusters in this tenant yet.';
  }catch(e){document.getElementById('alertcorrelation').textContent='Alert correlation unavailable — enter API key if configured.';}
  try{const ev=await (await fetch('/api/v1/graph/fraud-rings/evolution?windows=4',{headers:headers()})).json();
    const fc=await (await fetch('/api/v1/graph/fraud-rings/forecast',{headers:headers()})).json();
    const rings=fc.forecasts||fc.rings||[];
    document.getElementById('ringforecast').innerHTML=`Tracked rings: ${(ev.tracked_rings||[]).length} · forecast rings: ${rings.length}`+(rings.slice(0,3).map(r=>`<div><span class="badge gold">${esc(r.ring_id||'ring')}</span> size ${r.current_size??r.size??'—'} · risk ${r.current_risk??r.risk_score??'—'} · ${esc(r.trend||r.recommendation||'watch')}</div>`).join('')||'<div class="note">Score linked synthetic transfers to form a ring, then refresh.</div>');
  }catch(e){document.getElementById('ringforecast').textContent='Ring evolution/forecast unavailable — enter API key if configured.';}
  refreshExplainability();
  try{const ex=await (await fetch('/api/v1/executive/summary',{headers:headers()})).json();
    document.getElementById('executivesummary').innerHTML=`Simulation: <strong>${ex.simulation?.passed}/${ex.simulation?.total}</strong> checks · detection at transaction #${ex.simulation?.detection_at_transaction} · ${ex.simulation?.protected_percent}% synthetic amount protected<br>Audit chain valid: ${ex.operations?.audit_chain_valid} · Queue: ${esc(JSON.stringify(ex.operations?.queue||{}))}<div class="note">${esc(ex.honest_scope||'Synthetic data only.')}</div>`;
  }catch(e){document.getElementById('executivesummary').textContent='Executive summary unavailable — enter API key if configured.';}
  try{const cm=await (await fetch('/api/v1/compliance/mapping',{headers:headers()})).json();
    const themes=cm.themes||cm.mapping||cm.mappings||[];
    document.getElementById('compliancemapping').innerHTML=`<span class="badge gold">Certified: NO</span> ${themes.length||cm.mapped_themes||9} themes mapped across RBI / PCI-DSS / ISO 27001.<div class="note">${esc(cm.disclaimer||cm.note||'Mapping only, not certification.')}</div>`+(Array.isArray(themes)?themes.slice(0,4).map(x=>`<div>• ${esc(x.theme||x.name||x.framework||'theme')}</div>`).join(''):'');
  }catch(e){document.getElementById('compliancemapping').textContent='Compliance mapping unavailable — enter API key if configured.';}
}
async function refreshExplainability(){
  const el=document.getElementById('explainability'); if(!el)return;
  try{const r=await fetch('/api/v1/models/isolation-forest/explain',{method:'POST',headers:{'Content-Type':'application/json',...headers()},body:JSON.stringify({features:{amount_vs_profile:.9,velocity_1h:.8,new_beneficiary:1,device_change:.4,geo_distance:.3,channel_risk:.6,account_age_trust:.7,trusted_payee_history:0}})});
    const d=await r.json(); if(!r.ok) throw new Error(d.detail||'explain failed');
    el.innerHTML=`<div><span class="badge gold">Score ${d.score}</span> <span class="badge">${esc(d.decision_band)}</span> baseline ${d.baseline_score} · additivity ${d.additivity_holds}</div><p>${esc(d.explanation)}</p>`+(d.contributions||[]).map(c=>`<div class="explain-bar"><span>${esc(c.feature)}</span><span class="explain-track"><span class="explain-fill ${c.contribution<0?'negative':''}" style="display:block;width:${Math.min(100,Math.abs(c.contribution)*3.2)}%"></span></span><strong>${c.contribution>0?'+':''}${c.contribution}</strong></div>`).join('');
  }catch(e){el.textContent='Explainability unavailable — enter API key if configured.';}
}
refresh=async function(){ await _refresh(); refreshAlerts(); refreshWebhook(); refreshPhase2(); refreshPhase3(); refreshSecurity(); refreshAdaptive(); refreshWorkflow(); refreshFrontend(); refreshProfessional(); initTilt(); };
refresh(); try{const saved=localStorage.getItem('bankshield-lang'); if(saved) setLang(saved);}catch(e){} setInterval(refresh, 10000); connectFeed(); window.addEventListener('resize',()=>refreshFrontend());
</main>
</script></body></html>
"""
