# Changelog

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
