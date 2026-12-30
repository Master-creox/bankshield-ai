# Performance — v1.0.0

All numbers are from synthetic data on a single local process; treat
them as regression guards, not production capacity claims.

## What changed in v1.0.0

- **Health/security status caching:** `/api/v1/health` previously
  re-verified the full audit hash chain on every call. The security
  block is now cached for 5 seconds (`cache_hit` / `cache_ttl_seconds`
  in the response). Scoring decisions are never cached.
- **Gzip responses** for bodies ≥ 1 KiB (dashboard, incident exports,
  graph export) when the client sends `Accept-Encoding: gzip`.
- **Body-size cap** (256 KiB default) rejects abuse payloads before
  routing/validation work is spent on them.

## Reproduce

```bash
python benchmark.py     # scoring throughput/latency (synthetic)
python load_test.py     # in-process API load check
python demo.py          # 1,113-transaction replay correctness
```

Historical reference points: v0.4 benchmark reported ~5,770 txn/s
scoring (avg 0.169 ms) after warm-up; v0.7 load test reported 50/50
requests OK at ~44.5 rps in-process. Re-run on your hardware before
quoting numbers — cold start and SQLite fsync dominate small runs.

## Known bottlenecks (honest)

- SQLite writes (decisions, audit chain) are the write ceiling;
  Postgres is parsed/ready but not integration-verified.
- Velocity counters are SQLite-backed by default; the Redis-ready
  interface exists for a future verified backend.
- Single-process in-memory state (profiles, adaptive thresholds)
  means horizontal scaling needs the shared-store work first.
