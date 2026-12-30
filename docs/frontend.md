# BankShield AI Frontend — v1.9.0 Frontend Upgrade

Modern purple + blue + golden SOC frontend, served by FastAPI at `/`
with no external assets, no CDN and no tracking. Defensive prototype,
synthetic data only; no real bank system is connected.

## Theme

Rich purple (`#7c3aed`) and blue (`#2563eb`) gradients with golden
(`#f2c14e`) accents across the hero, sticky topbar, cards, panels,
tables, live charts, fraud-ring graph and model-monitoring sparklines.

## Layout

- Sticky topbar with section navigation and Hindi/English toggle
- Hero, KPI cards, health-score ring, live score + decision charts
- Fraud-ring graph visualization UI (golden transfer edges, blue
  shared-IP, purple shared-device; review signal, not proof)
- Model monitoring panels (F1 trend, PSI, latency p95, error rate;
  analyst review required, no auto-retrain)
- Alert queue UI with client-side search, priority filter, bulk actions
- Responsive breakpoints at 900px and 640px; tables scroll sideways
  on small screens instead of breaking the layout

## Accessibility

Skip link, visible focus, aria-live regions, labelled canvas charts
with accessible bar-data fallback, keyboard-operable buttons,
`prefers-reduced-motion` support, and Hindi labels in Roman script.

## APIs used

`GET /api/v1/frontend/config`, `/api/v1/stats`, `/api/v1/stats/series`,
`/api/v1/phase5/health`, `/api/v1/graph/fraud-rings/visualization`,
`/api/v1/models/monitoring`, `/api/v1/alerts`, `/api/v1/i18n/labels`,
and the SSE live feed at `/api/v1/events/stream`.
