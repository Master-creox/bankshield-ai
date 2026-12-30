# BankShield AI v1.2.0 — Phase 4 Final Upgrade

Final Phase 4 upgrade of the defensive bank fraud firewall prototype.
**Synthetic data only.** Not production banking software, and the
compliance mapping below is **not certification**.

## What's new
- **End-to-end attack simulation suite** (`GET /api/v1/simulation/suite`,
  `python final_demo.py`): every phase checked in one defensive run —
  1,113-transaction replay (detection at #1, 100% synthetic amount
  protected, normal traffic clean), maker-checker auto-hold, SIM-swap,
  beneficiary cooling, WAF SQLi block, chatbot prompt-injection guard,
  deepfake voice guard and all red-team scenarios. In-process only;
  no real system is touched. Result carries a SHA-256 checksum.
- **Executive summary dashboard** (`/executive` +
  `GET /api/v1/executive/summary`): simulation score, operations,
  audit-chain status and compliance-mapping summary in one view.
- **Honest compliance mapping** (`GET /api/v1/compliance/mapping`,
  `docs/compliance-mapping.md`): prototype controls mapped to
  RBI / PCI-DSS / ISO 27001 themes with `certified: false` everywhere.
  Mapping is not certification, audit evidence or a compliance claim.
- **Final docs index** (`docs/index.md`) and **demo script**
  (`docs/demo-script.md`) for a 5-minute reviewer walkthrough.
- Dashboard branding v1.2.0 Phase 4 Final; SBOM regenerated.

## Verification
- Full test suite passing (see README for current count).
- Demo unchanged: 1,113 attempted, detection at transaction #1,
  100% synthetic amount protected, normal traffic 0 held/blocked.
- PyPI: **not published** — pending owner account/approval.
