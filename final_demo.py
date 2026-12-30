"""Phase 4 Final demo: end-to-end attack simulation suite (synthetic).

Usage: python final_demo.py
Runs entirely in-process on generated data. No real bank, customer
or network is touched.
"""
import json

from app.final_suite import compliance_mapping, run_attack_simulation_suite

if __name__ == "__main__":
    result = run_attack_simulation_suite()
    for check in result["checks"]:
        mark = "PASS" if check["passed"] else "FAIL"
        print(f"[{mark}] {check['phase']}: {check['name']} — {check['detail']}")
    print(json.dumps(result["demo"], indent=2))
    mapping = compliance_mapping()
    print(f"\nCompliance themes mapped: {len(mapping['mapping'])} "
          f"(certified: {mapping['certified']} — mapping only)")
    print(f"\nResult: {result['passed']}/{result['total']} checks passed · "
          f"synthetic data only · defensive prototype")
