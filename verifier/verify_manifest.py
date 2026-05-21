#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .utils import ROOT, VerifyResult, read_json, sha256_file


REQUIRED_ROLES = {"application", "configuration", "dependency"}


def verify_manifest(*, manifest_path: Path) -> VerifyResult:
    manifest = read_json(manifest_path)
    if not isinstance(manifest, dict):
        return VerifyResult(ok=False, details={"reason": "manifest is not an object"})

    problems: list[dict[str, Any]] = []

    for field in ("manifest_version", "created_at", "trusted_files", "policy_version", "pcr_selection"):
        if field not in manifest:
            problems.append({"kind": "missing_field", "field": field})

    trusted_files = manifest.get("trusted_files", [])
    if not isinstance(trusted_files, list) or not trusted_files:
        problems.append({"kind": "trusted_files_invalid"})
        trusted_files = []

    roles: set[str] = set()
    for entry in trusted_files:
        if not isinstance(entry, dict):
            problems.append({"kind": "trusted_file_entry_invalid", "entry": entry})
            continue
        rel = entry.get("path")
        role = entry.get("role")
        expected = entry.get("sha256")
        if not isinstance(rel, str) or not rel:
            problems.append({"kind": "trusted_file_missing_path", "entry": entry})
            continue
        if not isinstance(role, str) or not role:
            problems.append({"kind": "trusted_file_missing_role", "path": rel})
        else:
            roles.add(role)
        if not isinstance(expected, str) or len(expected) != 64:
            problems.append({"kind": "trusted_file_missing_sha256", "path": rel, "expected": expected})
            continue

        abs_path = ROOT / rel
        if not abs_path.exists():
            problems.append({"kind": "trusted_file_missing_on_disk", "path": rel})
            continue

        actual = sha256_file(abs_path)
        if actual != expected:
            problems.append(
                {
                    "kind": "trusted_file_hash_mismatch",
                    "path": rel,
                    "expected": expected,
                    "actual": actual,
                }
            )

    missing_roles = sorted(REQUIRED_ROLES - roles)
    if missing_roles:
        problems.append({"kind": "role_coverage_missing", "missing_roles": missing_roles})

    ok = len(problems) == 0
    return VerifyResult(ok=ok, details={"problems": problems, "role_coverage": sorted(roles)})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="baseline/manifest.json")
    args = parser.parse_args()

    res = verify_manifest(manifest_path=ROOT / args.manifest)
    print(json.dumps({"ok": res.ok, **res.details}, indent=2, ensure_ascii=False))
    raise SystemExit(0 if res.ok else 2)


if __name__ == "__main__":
    main()

