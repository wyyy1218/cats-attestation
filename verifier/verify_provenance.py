#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .utils import ROOT, VerifyResult, read_json, sha256_file


EXPECTED_PREDICATE = "https://slsa.dev/provenance/v1"
EXPECTED_BUILDER_ID = "local-builder"


def verify_provenance(*, provenance_path: Path, manifest_path: Path, expected_digest: str) -> VerifyResult:
    prov = read_json(provenance_path)
    manifest = read_json(manifest_path)
    if not isinstance(prov, dict):
        return VerifyResult(ok=False, details={"reason": "provenance is not an object"})
    if not isinstance(manifest, dict):
        return VerifyResult(ok=False, details={"reason": "manifest is not an object"})

    problems: list[dict[str, Any]] = []

    if prov.get("predicateType") != EXPECTED_PREDICATE:
        problems.append(
            {
                "kind": "predicateType_mismatch",
                "expected": EXPECTED_PREDICATE,
                "actual": prov.get("predicateType"),
            }
        )

    builder_id = (prov.get("builder") or {}).get("id") if isinstance(prov.get("builder"), dict) else None
    if builder_id != EXPECTED_BUILDER_ID:
        problems.append({"kind": "builder_id_mismatch", "expected": EXPECTED_BUILDER_ID, "actual": builder_id})

    actual_digest = sha256_file(provenance_path)
    if expected_digest and expected_digest != actual_digest:
        problems.append(
            {
                "kind": "bundle_provenance_digest_mismatch",
                "expected": expected_digest,
                "actual": actual_digest,
            }
        )

    manifest_digest = manifest.get("trusted_provenance_digest")
    if isinstance(manifest_digest, str) and manifest_digest != actual_digest:
        problems.append(
            {
                "kind": "manifest_trusted_provenance_digest_mismatch",
                "expected": manifest_digest,
                "actual": actual_digest,
            }
        )

    # 材料列表中记录的哈希与磁盘文件一致
    materials = prov.get("materials", [])
    if not isinstance(materials, list) or not materials:
        problems.append({"kind": "materials_missing"})
        materials = []

    for m in materials:
        if not isinstance(m, dict):
            continue
        uri = m.get("uri")
        dig = (m.get("digest") or {}).get("sha256") if isinstance(m.get("digest"), dict) else None
        if not isinstance(uri, str) or not isinstance(dig, str):
            problems.append({"kind": "material_entry_invalid", "entry": m})
            continue
        path = ROOT / uri
        if not path.exists():
            problems.append({"kind": "material_missing_on_disk", "uri": uri})
            continue
        actual = sha256_file(path)
        if actual != dig:
            problems.append(
                {"kind": "material_digest_mismatch", "uri": uri, "expected": dig, "actual": actual}
            )

    # 制品条目中的哈希与磁盘文件一致
    subject = prov.get("subject", [])
    if not isinstance(subject, list) or not subject:
        problems.append({"kind": "subject_missing"})
        subject = []

    for s in subject:
        if not isinstance(s, dict):
            continue
        name = s.get("name")
        dig = (s.get("digest") or {}).get("sha256") if isinstance(s.get("digest"), dict) else None
        if not isinstance(name, str) or not isinstance(dig, str):
            problems.append({"kind": "subject_entry_invalid", "entry": s})
            continue
        path = ROOT / name
        if not path.exists():
            problems.append({"kind": "subject_missing_on_disk", "name": name})
            continue
        actual = sha256_file(path)
        if actual != dig:
            problems.append({"kind": "subject_digest_mismatch", "name": name, "expected": dig, "actual": actual})

    ok = len(problems) == 0
    return VerifyResult(ok=ok, details={"problems": problems, "actual_digest": actual_digest})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", default="evidence/evidence_bundle.json")
    args = parser.parse_args()

    bundle = read_json(ROOT / args.bundle)
    prov_rel = (bundle.get("supply_chain") or {}).get("provenance_file")
    expected_digest = (bundle.get("supply_chain") or {}).get("provenance_digest", "")
    manifest_rel = (bundle.get("measurements") or {}).get("manifest_file")

    res = verify_provenance(
        provenance_path=ROOT / prov_rel,
        manifest_path=ROOT / manifest_rel,
        expected_digest=expected_digest,
    )
    print(json.dumps({"ok": res.ok, **res.details}, indent=2, ensure_ascii=False))
    raise SystemExit(0 if res.ok else 2)


if __name__ == "__main__":
    main()

