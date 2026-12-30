# BankShield AI v1.9.0 — Frontend Upgrade

Modern purple + blue + golden SOC frontend for the BankShield AI
defensive bank fraud firewall prototype.

## What's new

- Rich purple/blue gradients with golden accents throughout the
  dashboard, charts, tables and fraud-ring graph
- Responsive layout (900px / 640px breakpoints), sticky topbar with
  section navigation, hero and KPI cards
- Live charts: score distribution and decision mix canvases with
  accessible bar-data fallback, plus Phase 5 health-score ring
- Alert queue UI: client-side search, priority filter, live count,
  bulk actions preserved
- Fraud ring graph visualization UI: golden transfer edges, blue
  shared-IP, purple shared-device (review signal, not proof)
- Model monitoring panels: F1 trend sparklines, PSI, latency and
  error-rate with honest health reasons (no auto-retrain)
- Hindi/English (Roman) toggle extended to the new panels and
  persisted in the browser; accessibility: skip link, focus-visible,
  aria-live, reduced-motion support
- `GET /api/v1/frontend/config` frontend manifest

Synthetic data only; prototype, not production banking software.
Not published to PyPI — package publish remains pending owner
account/approval.
