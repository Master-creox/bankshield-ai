"""Generate a CycloneDX-style SBOM from declared dependencies (stdlib only).

Usage: python scripts/generate_sbom.py [--output docs/sbom.cyclonedx.json]

Declared ranges come from pyproject.toml; installed versions/licenses are
read from importlib.metadata when the package is present in the current
environment. Nothing is downloaded and no vulnerability claim is made —
pair this with docs/dependency-audit.md.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def declared_dependencies() -> list[str]:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r"^dependencies\s*=\s*\[(.*?)\]", text, re.M | re.S)
    if not match:
        return []
    return re.findall(r'"([^"]+)"', match.group(1))


def component(spec: str) -> dict:
    name = re.split(r"[<>=!~;\[]", spec)[0].strip()
    entry = {"type": "library", "name": name,
             "properties": [{"name": "bankshield:declared-range",
                             "value": spec}]}
    try:
        dist = md.distribution(name)
        entry["version"] = dist.version
        entry["purl"] = f"pkg:pypi/{name.lower()}@{dist.version}"
        license_name = (dist.metadata.get("License-Expression")
                        or dist.metadata.get("License") or "").strip()
        if license_name and len(license_name) < 80:
            entry["licenses"] = [{"license": {"name": license_name}}]
    except md.PackageNotFoundError:
        entry["properties"].append(
            {"name": "bankshield:installed", "value": "not in this environment"})
    return entry


def build_sbom() -> dict:
    version = re.search(r'^version\s*=\s*"([^"]+)"',
                        (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
                        re.M).group(1)
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tools": [{"vendor": "BankShield AI",
                       "name": "scripts/generate_sbom.py"}],
            "component": {"type": "application", "name": "bankshield-ai",
                          "version": version,
                          "description": ("Defensive bank fraud firewall "
                                          "prototype — synthetic data only")},
        },
        "components": [component(s) for s in declared_dependencies()],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default=str(ROOT / "docs" / "sbom.cyclonedx.json"))
    args = parser.parse_args()
    sbom = build_sbom()
    Path(args.output).write_text(json.dumps(sbom, indent=2) + "\n",
                                  encoding="utf-8")
    print(f"wrote {args.output} with {len(sbom['components'])} components")


if __name__ == "__main__":
    main()
