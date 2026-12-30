# Compliance mapping (honest — NOT certification)

BankShield AI is a **synthetic-data defensive prototype**. This page maps
prototype controls to framework *themes* so a reviewer can see intent.
It is **not** RBI, PCI-DSS or ISO 27001 certification, audit evidence or
a compliance claim. Real compliance requires authorised auditors, real
systems, policies, evidence and ongoing assessment.

| Framework theme | Prototype control |
|---|---|
| RBI: real-time fraud monitoring & incident response | Risk scoring, alerts, cases, incident export, analyst-approved playbooks |
| RBI: access control & segregation of duties | RBAC viewer/analyst/admin; maker-checker same-device auto-hold |
| RBI: audit trail integrity | Hash-chained audit log + verify endpoint |
| PCI-DSS Req. 3 theme: protect stored data | Field encryption vault, masked listing, env-only keys |
| PCI-DSS Req. 8 theme: strong access control / MFA | MFA simulation, device binding, signed expiring sessions |
| PCI-DSS Req. 10 theme: logging & monitoring | Audit chain, SSE live feed, signed webhooks |
| ISO 27001 A.5/A.8: access control & asset protection | RBAC, multi-tenant isolation, encryption vault |
| ISO 27001 A.8: logging, monitoring & backup | Audit hash chain, checksummed backup/restore |
| ISO 27001: incident management | Cases, playbooks, PDF incident report |

Machine-readable version: `GET /api/v1/compliance/mapping`
(`certified: false` in every response).
