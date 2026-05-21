#!/usr/bin/env python3
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4096), b""):
            h.update(block)
    return h.hexdigest()


def main():
    files = [
        ("workload/demo_app.py", "application"),
        ("workload/config.yaml", "configuration"),
        ("workload/requirements.txt", "dependency"),
    ]

    trusted_files = []
    for rel, role in files:
        path = ROOT / rel
        trusted_files.append(
            {
                "path": rel,
                "role": role,
                "sha256": sha256_file(path),
            }
        )

    provenance_path = ROOT / "supply_chain/provenance.json"
    manifest = {
        "manifest_version": "2.0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "trusted_files": trusted_files,
        "trusted_provenance_digest": sha256_file(provenance_path),
        "policy_version": "2.0",
        "pcr_selection": "sha256:16",
    }

    out = ROOT / "baseline/manifest.json"
    out.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
