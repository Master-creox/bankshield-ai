# Analyst workflow (v1.1.0)

Defensive prototype, **synthetic data only**. No real bank system is
connected. Scheduled exports are a **simulation**: nothing is emailed,
uploaded or written outside the local database.

## Bulk alert actions

`POST /api/v1/alerts/bulk-action` (analyst role, tenant-scoped)

```json
{"alert_ids": [12, 13, 14], "action": "assign",
 "actor": "analyst-a", "assignee": "analyst-b"}
```

Actions: `release`, `confirm_fraud`, `freeze`, `assign`, `escalate`,
`note`. Duplicate IDs are deduped, terminal alerts refuse non-note
actions, and every alert gets its own result row — partial failure is
reported per alert, never silent. Each action is audit-logged, plus one
bulk summary entry. Dashboard: tick alerts (or select-all), pick an
action, apply.

## Saved filters

- `POST /api/v1/filters` — save/update by (tenant, owner, name)
- `GET /api/v1/filters?owner=analyst-a` — list
- `GET /api/v1/filters/{id}/apply` — matching alerts
- `DELETE /api/v1/filters/{id}`

Criteria keys: `status`, `priority`, `severity`, `assignee`,
`account_contains`, `sla_breached_only`. Unknown keys are rejected
(422). Filters never cross tenants. `GET /api/v1/alerts` also accepts
`priority`, `severity`, `assignee`, `account_contains`, `limit`, and
every alert now carries `sla_breached`. Queue health:
`GET /api/v1/analyst/queue-summary`.

## Export scheduling (simulation)

- `POST /api/v1/exports/schedules` — `format` json/md/pdf,
  `cadence` hourly/daily/weekly, optional filter criteria
- `GET /api/v1/exports/schedules` — schedules + recent runs
- `POST /api/v1/exports/schedules/{id}/run` — run now (simulated)

A run records alert/decision counts and a SHA-256 checksum of the
simulated payload, advances `next_run_ts`, and is audit-logged.
`delivered` is always `false`: no email, no upload, no file leaves the
machine. Real delivery would need a mail/webhook integration and
owner approval first.

## Hindi / English dashboard

EN/HI toggle in the dashboard header, labels from
`GET /api/v1/i18n/labels?lang=en|hi`. Hindi uses Roman script
(Hinglish) so the whole team can read it without Devanagari.

## Accessibility

Skip-to-alert-queue link, visible `:focus-visible` outlines,
`aria-label`s on controls and per-alert checkboxes, `aria-live`
regions for the live feed and bulk results, table header scopes, and
`prefers-reduced-motion` support.
