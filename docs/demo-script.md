# Demo Script — BankShield AI v1.2.0 (5 minutes)

Audience: recruiter / reviewer. Honest line first: **synthetic-data
defensive prototype, not production banking software, no certification.**

1. **Problem (30s):** Dec 2026 Indian bank incidents — attackers log in
   like real users and move money to mule accounts. Behaviour is visible.
2. **Attack replay (60s):** `python demo.py` — 1,113 synthetic
   transactions, detection at transaction #1, 100% synthetic amount
   protected, normal vendor traffic 0 held/blocked.
3. **Full simulation suite (60s):** `python final_demo.py` or
   `GET /api/v1/simulation/suite` — every phase checked in one run:
   maker-checker, SIM-swap, cooling, WAF, chatbot guard, deepfake
   guard, red-team scenarios. All synthetic, in-process only.
4. **Executive view (60s):** open `/executive` — simulation score,
   operations, audit-chain status, compliance mapping (not certified).
5. **SOC dashboard (60s):** open `/` — live feed, alerts, bulk actions,
   Hindi/English toggle, mule graph, adaptive defence panel.
6. **Close (30s):** 140+ tests, SBOM, dependency audit, stable v1 API.
   Package metadata ready; PyPI publish pending owner approval.
   Mission: "Hume India hi nahi, Indians ko bhi protection dena hai."
