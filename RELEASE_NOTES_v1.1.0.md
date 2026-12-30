# BankShield AI v1.1.0 — Analyst Workflow Upgrade

Defensive bank fraud firewall **prototype, synthetic data only**. Not
production banking software. Not published to PyPI (pending owner
account/approval).

## What's new

- **Bulk alert actions** — one action (assign/escalate/release/
  confirm_fraud/freeze/note) across up to 100 alerts, tenant-scoped,
  deduped, per-alert success/failure results, fully audited.
- **Saved filters** — per-analyst named filters (status, priority,
  severity, assignee, account search, SLA-breached), apply/delete,
  tenant isolation; alert list gained matching query filters and an
  `sla_breached` flag; analyst queue-summary endpoint.
- **Export scheduling simulation** — hourly/daily/weekly incident
  export schedules with filter criteria; simulated runs record counts
  + SHA-256 checksum and advance next-run time. Nothing is emailed or
  uploaded; `delivered` is always false.
- **Hindi/English dashboard toggle** — EN/HI labels via
  `/api/v1/i18n/labels`; Hindi in Roman script (Hinglish).
- **Accessibility** — skip link, focus-visible outlines, aria labels
  and live regions, table scopes, reduced-motion support.
- Dashboard workflow panels: saved filters, export schedules, bulk
  selection with select-all.

## Verification

- 137 tests passing (127 previous + 10 new v1.1 workflow tests).
- Demo unchanged: 1,113 synthetic transactions, detection at
  transaction #1, 100% protected, normal traffic 0 held/blocked.
- API remains `/api/v1` frozen — additive endpoints only.
