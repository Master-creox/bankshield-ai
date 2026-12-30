# BankShield AI v2.0.0 — Professional Frontend Upgrade — 8 Layers

Professional, futuristic 4D purple + blue + golden SOC frontend for
the BankShield AI defensive bank fraud firewall prototype, rebuilt
in 8 layers.

## What's new

- **Layer 1 — Design system / tokens:** one token system in
  `app/frontend.py` (colour, typography, spacing, radius, elevation,
  breakpoints 640/900/1180px), exposed via
  `GET /api/v1/frontend/config` with the full layer catalogue
- **Layer 2 — Layout / navigation:** sticky glass topbar, desktop
  side-rail navigating all 8 layers, tenant/API-key controls,
  Hindi/English (Roman) toggle
- **Layer 3 — KPI / overview:** decision KPI cards, protected
  amount, live queue context (open/P1/SLA-breached)
- **Layer 4 — Live charts / feed:** health-score ring, score and
  decision canvas charts with bar fallback, SSE live feed
- **Layer 5 — Alert queue / cases:** search, priority filter, bulk
  actions, saved filters, cases, alert correlation panel
- **Layer 6 — Fraud graph / rings:** perspective ring graph (golden
  transfer, blue shared-IP, purple shared-device), evolution and
  forecast context — review signal, not proof
- **Layer 7 — Model monitoring / explainability:** F1/PSI/latency/
  error panels plus SHAP-like additive contribution waterfall
  (simulation weights, no auto-retrain)
- **Layer 8 — Executive / compliance / accessibility polish:**
  executive summary, honest compliance mapping (not certification),
  incident exports, skip link, focus-visible, aria-live,
  reduced-motion support
- **Futuristic 4D depth:** layered glassmorphism, animated aurora
  gradients and glow, pointer tilt/parallax cards, depth shadows
  and perspective graph — professional and usable, with motion
  fully disabled under `prefers-reduced-motion`

Synthetic data only; prototype, not production banking software.
Not published to PyPI — package publish remains pending owner
account/approval.
