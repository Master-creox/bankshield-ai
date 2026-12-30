# Changelog

## v2.0.0 — 2026-12-30 (Professional Frontend Upgrade — 8 Layers)
- Futuristic 4D purple + blue + golden SOC frontend rebuilt in
  8 professional layers, still server-rendered with no external
  assets, no CDN, no tracking
- Layer 1 design system/tokens (app/frontend.py manifest with
  colour/typography/spacing/radius/elevation/breakpoints) and
  Layer 2 layout/navigation (sticky glass topbar, desktop
  side-rail for all 8 layers, tenant/API-key, EN/HI Roman toggle)
- Layer 3 KPI/overview with live queue context; Layer 4 live
  charts/feed (health ring, canvas charts + bar fallback, SSE)
- Layer 5 alert queue/cases (search, priority filter, bulk
  actions, saved filters, cases, alert correlation panel)
- Layer 6 fraud graph/rings (perspective SVG graph, evolution +
  forecast context; review signal, not proof)
- Layer 7 model monitoring/explainability (F1/PSI/latency/error
  panels, SHAP-like contribution waterfall, no auto-retrain)
- Layer 8 executive/compliance/accessibility polish (executive
  summary, honest compliance mapping not certification, incident
  exports, skip link/focus/aria-live/reduced-motion)
- 4D depth: layered glassmorphism, animated aurora gradients and
  glow, pointer tilt/parallax cards, depth shadows, perspective
  graph; motion disabled under prefers-reduced-motion
- GET /api/v1/frontend/config now returns tokens + 8-layer
  catalogue + depth contract; docs/frontend-8-layers.md, SBOM
  regenerated
- 244 tests; synthetic-data prototype, not PyPI-published

## v1.9.0 — 2026-12-30 (Frontend Upgrade)
- Modern purple + blue + golden SOC frontend: rich gradients with
  golden accents across dashboard, charts, tables and graph
- Responsive layout (900px/640px), sticky topbar navigation, hero,
  KPI cards, health-score ring
- Live score-distribution and decision-mix canvas charts with
  accessible bar fallback; SSE live feed preserved
- Alert queue UI: search, priority filter, live count, bulk actions
- Fraud-ring graph visualization UI and model-monitoring panels
  wired to the Phase 5 APIs (review signal, no auto-retrain)
- Hindi/English (Roman) toggle extended + persisted; accessibility
  (skip link, focus, aria-live, reduced motion)
- GET /api/v1/frontend/config manifest, docs/frontend.md, SBOM
  regenerated
- 232 tests; synthetic-data prototype, not PyPI-published

## v1.8.0 — 2026-12-30 (Phase 5 Level 5 Final Advance Upgrade)
- Unified Phase 5 control center: one read-only tenant-scoped API
  aggregating stream plumbing (broker lag, backpressure/DLQ,
  exactly-once, schema registry, windows), graph risk (rings,
  evolution, forecast), model health (registry, monitoring,
  fairness) and SOC operations (queue, SLA, correlation, audit
  chain, incident timeline), with checksum
- Stream+graph+model+operations health score: transparent weighted
  score (30/25/25/20) with grade, status, labelled point deductions
  and recommended actions (analyst-attention indicator, not a
  safety certification, no auto-action)
- Final all-level simulation: 20 labelled checks combining Phase 5,
  Upgrade 1 and Levels 2-5 in one isolated synthetic run; fresh
  in-process instances, live state never polluted, seed-repeatable
- Executive Phase 5 report: health, level catalogue, final
  simulation result and snapshots as JSON + Markdown
- Dashboard Phase 5 Level 5 Final branding/panels,
  docs/phase5-level-5-final.md, SBOM regenerated
- 225 tests; synthetic-data prototype, not PyPI-published

## v1.7.0 — 2026-12-30 (Phase 5 Upgrade Level 4)
- Stream windowing/aggregation simulation: event-time tumbling,
  hopping and session windows per key, watermark + allowed lateness
  (late events counted and reported, never silently merged), bounded
  ingest buffer, checksummed aggregates
- Fraud-ring risk forecasting: least-squares linear-trend
  extrapolation of ring size/amount/risk over evolution history,
  fit R2 + confidence labels, growing high-risk rings flagged for
  priority review (planning aid, not a prediction about real people)
- Model monitoring dashboard data: seeded synthetic series per
  champion (precision/recall/F1 drift, latency p50/p95, throughput,
  error rate, feature PSI), threshold alerts for analyst review,
  nothing auto-retrains or auto-promotes
- Incident timeline reconstruction: tenant-scoped chronological
  merge of synthetic decisions/alerts/cases/audit, phase
  classification, gaps/duration, JSON + Markdown, checksum
- Dashboard Phase 5 Upgrade Level 4 branding/panels,
  docs/phase5-upgrade-level-4.md, SBOM regenerated
- 211 tests; synthetic-data prototype, not PyPI-published

## v1.6.0 — 2026-12-30 (Phase 5 Upgrade Level 3)
- Stream schema registry simulation: versioned subjects with
  BACKWARD/FORWARD/FULL compatibility gates, incompatible
  registrations refused with reasons, SHA-256 fingerprints, payload
  validation with unknown-field warnings
- Fraud-ring temporal evolution: cumulative time-window snapshots,
  Jaccard member-overlap tracking, formed/expanded/stable events,
  new-member lists and ring growth (review signal, not proof)
- Model fairness audit simulation: synthetic operational cohorts
  (channel/account age only, no protected attributes), selection
  rate/TPR/FPR gaps, four-fifths ratio, pass/review verdict with
  findings (not fairness certification)
- SOC shift handover report: tenant-scoped queue/SLA/case/watchlist
  snapshot with next actions, JSON + Markdown, checksum
- Dashboard Phase 5 Upgrade Level 3 branding/panels,
  docs/phase5-upgrade-level-3.md, SBOM regenerated
- 194 tests; synthetic-data prototype, not PyPI-published

## v1.5.0 — 2026-12-30 (Phase 5 Upgrade Level 2)
- Stream exactly-once simulation: idempotent producer (producer_id +
  sequence dedupe) + consumer dedupe ledger; producer retries and
  crash/replay re-deliveries never apply a record twice, duplicates
  always counted
- Fraud-ring case linking: dry-run plan maps each ring to one SOC case
  with matching open alerts; idempotent apply, tenant-scoped
- SHAP-like explainability simulation: additive feature contributions
  (baseline + contributions = score), unknown features rejected,
  transparent simulation weights (not a real SHAP explainer)
- Analyst SLA escalation engine: breached/near-breach/unassigned-P1
  plan, analyst → SOC lead → duty manager ladder, audited apply capped
  at 3 auto-escalations per alert
- Dashboard Phase 5 Upgrade Level 2 branding/panels,
  docs/phase5-upgrade-level-2.md, SBOM regenerated
- 177 tests; synthetic-data prototype, not PyPI-published

## v1.4.0 — 2026-12-30 (Phase 5 Upgrade 1)
- Stream backpressure simulation: bounded in-process queue, pressure
  levels (normal/elevated/critical), reject policy (never silent drop)
  and drop-oldest policy (drops counted), burst-vs-consumer simulation
- Dead-letter queue: poison/schema-violating records retry up to max
  attempts, park with failure reason, analyst inspection + audited
  replay with optional schema fix
- Fraud ring visualization data: SVG-ready nodes/edges, deterministic
  circular layout, transfer/shared-device/shared-IP edge types
- Model A/B test simulation: champion vs challenger, stable hash
  bucketing, synthetic outcomes, inconclusive on small samples,
  auto_promoted always false (no real traffic split)
- Alert correlation engine: same-account + same-type burst clusters,
  correlation score, hypothesis, dedupe suggestion
- Dashboard Phase 5 Upgrade 1 branding/panels,
  docs/phase5-upgrade-1.md, SBOM regenerated
- 163 tests; synthetic-data prototype, not PyPI-published

## v1.3.0 — 2026-12-30 (Phase 5)
- Real-time streaming simulation: Kafka-like in-process broker with
  topics, partitions, offsets, consumer groups, poll/commit and lag
- Fraud ring detection via union-find graph clustering (transfers +
  shared device/IP), ring risk score and explanation
- Customer risk journey timeline (decisions + alerts, peak/latest, trend)
- ML model registry simulation: champion/challenger, synthetic metrics,
  promotion, drift check; no real bank training data
- Dashboard Phase 5 branding/panels, docs/phase5.md, SBOM regenerated
- Synthetic-data prototype; not PyPI-published

## v1.2.0 — 2026-12-30 (Phase 4 Final Upgrade)
- End-to-end attack simulation suite (GET /api/v1/simulation/suite,
  python final_demo.py): all phases in one defensive synthetic run,
  17/17 checks, SHA-256 checksum, audited + live-feed event
- Executive summary dashboard (/executive +
  GET /api/v1/executive/summary)
- Honest compliance mapping (GET /api/v1/compliance/mapping,
  docs/compliance-mapping.md): RBI/PCI-DSS/ISO 27001 themes,
  certified=false — mapping only, not certification
- Final docs index (docs/index.md) + demo script (docs/demo-script.md)
- Dashboard v1.2.0 Phase 4 Final branding, SBOM regenerated
- 144 tests; synthetic-data prototype, not PyPI-published

## v1.1.0 — 2026-12-30 (Analyst Workflow Upgrade)
- Bulk alert actions: up to 100 alerts, tenant-scoped, deduped,
  per-alert results (partial failure never silent), audited
- Saved filters per analyst (status/priority/severity/assignee/
  account search/SLA-breached), apply/delete, tenant isolation;
  alert list filters + sla_breached flag; queue-summary endpoint
- Export scheduling simulation: hourly/daily/weekly schedules,
  simulated runs with counts + SHA-256 checksum, next-run advance;
  nothing emailed/uploaded, delivered always false
- Hindi/English dashboard toggle (Roman Hindi labels,
  GET /api/v1/i18n/labels)
- Accessibility: skip link, focus-visible, aria labels/live regions,
  table scopes, reduced-motion support
- Dashboard workflow panels (filters, schedules, bulk select)
- 137 tests; synthetic-data prototype, not PyPI-published

## v1.0.0 — 2026-12-30 (Phase 4 Upgrade: Stable)
- Stable-release hardening: request body-size cap (256 KiB default,
  413 beyond, BANKSHIELD_MAX_BODY_BYTES), safe X-Request-Id
  allow-list, numeric input bounds (amount/session-risk/liveness/
  counters) with 422 outside range
- Final security review (docs/security-review-v1.md): dangerous-sink
  grep clean, auth/RBAC review, admin GET /api/v1/security/review
  production-readiness checklist that always reports
  production_ready=false for this synthetic-data prototype
- Performance: 5s TTL cache for health security block (labelled),
  gzip responses >=1 KiB, docs/performance.md
- SBOM (CycloneDX, docs/sbom.cyclonedx.json + scripts/generate_sbom.py)
  and dependency audit (pip-audit: no known vulnerabilities,
  2026-12-30; docs/dependency-audit.md)
- Migration guide v0.9.0 -> v1.0.0 (docs/migration-v1.md), no breaking
  API changes, no DB migration required
- Package metadata final (classifiers, docs/changelog URLs, version
  1.0.0); NOT published to PyPI — pending owner account/approval
- GET /api/v1/release/info manifest, dashboard v1.0.0 branding
- 127 tests

## v0.9.0 — 2026-12-29 (Phase 4: Adaptive AI Defence)
- Attacker behaviour profiling: hashed actor fingerprints, tactic
  classification (credential stuffing, account takeover, mule operator,
  deepfake social engineering, chatbot manipulation, adaptive splitter,
  insider collusion), tenant-scoped, no raw identifiers stored
- Adaptive thresholds per tenant+channel: analyst confirm/release moves
  step-up/hold bands 1 point per 3 same outcomes inside hard bounds;
  block band fixed; engine decisions use adapted bands
- Deepfake/voice-approval risk simulation: voice-clone probability,
  voice/video liveness, lip-sync mismatch signals with auto-hold +
  call-back guidance (detector inputs simulated, no real model)
- Banking-chatbot prompt-injection guard: instruction override, system
  prompt extraction, OTP extraction, transfer/limit bypass, fake
  authority, obfuscation patterns incl. Hinglish; raw input hashed,
  never echoed/stored
- Federated-learning simulation across tenants: aggregate clipped
  weight deltas only, raw-data fields rejected, minimum cohort 3,
  Laplace noise (differential-privacy simulation), poisoning contained
- Graph risk propagation: mule risk decays across neighbours, engine
  signal for payees near mule shapes, propagation endpoint
- Automated response playbooks (6) with mandatory analyst approval;
  execution simulated, audited, webhook on approval
- Red-team simulation scenarios: threshold probing, deepfake voice,
  chatbot injection, federated poisoning, graph layering (defensive,
  synthetic only)
- Dashboard Phase 4 panel, rule version 5.0.0, 115 tests

## v0.8.0 — 2026-12-29 (Phase 1+2 Final)
- Phase 1 Final: rule version 4.0.0 accuracy tuning, false-positive
  guardrails (trusted-pattern + weak-signals-only caps, critical signals
  never dampened), per-decision explainability report, GET /api/v1/rules
  rule versioning + changelog
- Phase 2 Final: SSE reconnect/resume (Last-Event-ID replay, gap event,
  dedupe), webhook retry queue with exponential backoff + dead-letter log,
  incident export completeness (percent/sections/counts/dead letters/
  audit chain), dashboard backoff reconnect with resume
- 100 tests

## v0.7.0 — 2026-12-29 (Phase 3 Final)
- API v1 stability freeze notes (additive changes only; breaking = /api/v2)
- pyproject.toml package-ready + `bankshield` CLI (serve/demo/scenarios/config-check/version); not published to PyPI
- Config validation endpoint + CLI check (issues/warnings, no secret values)
- Health/readiness endpoints, graceful error format, X-Request-Id tracing + process time
- Docs pages: quickstart, architecture, security, API, API stability
- Load test script; velocity SQLite snapshot thread-safety fix
- 92 tests

## v0.6.0 — 2026-12-29 (Phase 3 Upgrade)
- WAF middleware: SQLi/XSS/path-traversal/command-injection/SSRF pattern
  blocking (block/log modes) with audit + live-feed events
- Security headers: CSP, nosniff, frame-deny, referrer/permissions
  policy, HSTS on HTTPS, API no-store, request IDs
- Field-level encryption vault: Fernet when cryptography installed,
  else stdlib HMAC authenticated encryption; env key, masked listing,
  audited admin reveal; transaction sensitive_reference stored encrypted
- MFA simulation: hashed OTP, 5-min expiry, 3 attempts + lockout,
  device binding/revoke, signed expiring revocable session tokens,
  session check on transactions
- Audit hash chain: tamper/delete detection + verify endpoint
- Backup/restore: SHA-256 checksummed export/import, tamper refused
- Dashboard enterprise security panel, pentest checklist docs
- 84 tests

## v0.5.0 — 2026-12-29 (Phase 3)
- Multi-tenant bank isolation via X-Tenant-Id (decisions/alerts/cases/
  profiles/velocity/graph tenant-scoped, cross-tenant = not found)
- Payment channel risk profiles: UPI/IMPS/NEFT/RTGS/card/net+mobile banking
  (limits, velocity norms, RTGS high-value call-back signal)
- SIM-swap + device-change signals, SIM+device combo, high-value auto-hold
- Beneficiary cooling-period enforcement per channel (window + cap -> HOLD)
- Customer risk profile (rating/KYC/account age/dormancy + recommendation)
- Mule graph JSON export + dashboard SVG network visualization
- PDF incident report export (stdlib PDF generator, draft only)
- Python SDK client (stdlib) + example, OpenAPI schema examples + docs
- 67 tests

## v0.4.0 — 2026-12-29 (Phase 2 Upgrade)
- Analyst RBAC: viewer/analyst/admin env API keys (legacy key = admin)
- Case management linking alerts (create/link/assign/escalate/close, audit)
- Threat-intel IP/CIDR blocklist import + check (local file, synthetic sample)
- Geo-velocity impossible-travel check (haversine speed)
- Customer notification templates hold/block/step-up EN+Hinglish (preview only)
- Feedback loop: analyst decisions adjust signal weights, clamped ±5, audited
- Phase 2 hardening: SSE auth accepts any valid role key, incident report
  includes cases/threat-intel/feedback, case/threat-intel events on live feed
- Performance benchmark script + results (5770.0 txn/s synthetic)
- Postgres-ready database URL abstraction (SQLite default verified)
- 55 tests

## v0.3.0 — 2026-12-29 (Phase 2)
- SSE real-time event stream + dashboard live feed
- Persistent velocity counters (SQLite default, Redis-ready interface)
- Signed webhook alert notifications (HMAC-SHA256, env-configured)
- Analyst alert actions wired in dashboard UI
- Incident report export (JSON + Markdown draft)
- Render deployment config (render.yaml, health check, secret prompts)
- 42 tests

## v0.2.0 — 2026-12-29
- Isolation-forest anomaly assist (pure stdlib, capped + explained)
- Mule graph: fan-in/out, chains, rapid pass-through, shared infra
- Behaviour profiles learned from ALLOWed transactions only
- Alert workflow: priority, SLA, assign, escalate, notes, audit log
- Admin API-key auth (env based) + per-IP rate limiting
- Docker + docker-compose (non-root, healthcheck)
- Dashboard charts + live auto-refresh + mule suspects panel
- 5 AI-attack scenarios endpoint; 28 tests

## v0.1.0 — 2026-12-29
- Phase 1 MVP: login + transaction risk engine, maker-checker integrity,
  bot/AI-attack signals, decisions, SOC dashboard, 1,113-txn demo, 14 tests
