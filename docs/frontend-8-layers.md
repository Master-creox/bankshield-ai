# BankShield AI Frontend — v2.0.0 Professional Upgrade in 8 Layers

Futuristic 4D purple + blue + golden SOC frontend, served by FastAPI
at `/` with no external assets, no CDN and no tracking. Defensive
prototype, synthetic data only; no real bank system is connected.

The 4D depth treatment is deliberately professional, not gimmick
overload: layered glassmorphism surfaces, animated aurora gradients
and glow, pointer tilt/parallax on cards (fine-pointer devices only),
depth shadows, a perspective fraud graph, and smooth motion that
fully respects `prefers-reduced-motion`.

## The 8 layers

### Layer 1 — Design system / tokens
One token system (`app/frontend.py`, `GET /api/v1/frontend/config`):
purple `#7c3aed`, blue `#2563eb`, golden `#f2c14e`, cyan, ink,
surface, text/muted, danger/warning/success; radius 10/14/18/26px;
spacing scale; typography scale; elevation shadows; breakpoints
640 / 900 / 1180px. A token strip on the dashboard shows the system.

### Layer 2 — Layout / navigation
Sticky glass topbar, desktop side-rail navigating all 8 layers
(collapses to a horizontal rail at 1180px), tenant + API-key
controls, Hindi/English (Roman) toggle persisted in the browser.

### Layer 3 — KPI / overview
Scored / allowed / step-up / held / blocked cards, open and P1
alerts, protected amount, plus live queue context (open, P1,
SLA-breached, tenant) from `/api/v1/analyst/queue-summary`.

### Layer 4 — Live charts / feed
Phase 5 health-score ring, score-distribution and decision-mix
canvas charts with accessible bar-data fallback, score histogram,
top signals, and the SSE live event feed with resume/reconnect.

### Layer 5 — Alert queue / cases
Searchable, priority-filtered analyst alert queue with bulk actions,
saved filters, export-schedule simulation, linked cases, and alert
correlation clusters (`/api/v1/alerts/correlation`).

### Layer 6 — Fraud graph / rings
Perspective fraud-ring SVG graph — golden transfer edges, blue
shared-IP, purple shared-device — plus ring evolution and forecast
context. Review signal, not proof; forecast is a planning aid, not
a prediction about real people.

### Layer 7 — Model monitoring / explainability
Model monitoring panels (F1 trend, PSI, latency p95, error rate,
honest health reasons, no auto-retrain) and SHAP-like additive
feature-contribution explainability with waterfall bars
(simulation weights, not a real SHAP explainer).

### Layer 8 — Executive / compliance / accessibility polish
Executive summary panel, honest RBI/PCI-DSS/ISO 27001 compliance
mapping (`certified: false` — mapping only, not certification),
incident JSON/Markdown/PDF exports, and accessibility polish: skip
link, semantic landmarks, focus-visible, aria-live regions, labelled
charts/graphs with data fallback, keyboard-operable controls and
reduced-motion support.

## APIs used

`GET /api/v1/frontend/config` (tokens + 8-layer catalogue + depth
contract), `/api/v1/stats`, `/api/v1/stats/series`,
`/api/v1/analyst/queue-summary`, `/api/v1/phase5/health`,
`/api/v1/alerts`, `/api/v1/alerts/correlation`, `/api/v1/cases`,
`/api/v1/graph/fraud-rings/visualization`,
`/api/v1/graph/fraud-rings/evolution`,
`/api/v1/graph/fraud-rings/forecast`, `/api/v1/models/monitoring`,
`POST /api/v1/models/{name}/explain`, `/api/v1/executive/summary`,
`/api/v1/compliance/mapping`, `/api/v1/i18n/labels`, and the SSE
live feed at `/api/v1/events/stream`.
