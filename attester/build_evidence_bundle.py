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
    nonce = (ROOT / "evidence/nonce.hex").read_text(encoding="utf-8").strip()
    event_root = (ROOT / "evidence/event_log_root.hex").read_text(encoding="utf-8").strip()

    bundle = {
        "evidence_version": "2.0",
        "attester_id": "local-node-001",
        "nonce": nonce,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tpm_quote": {
            "ak_pub": "keys/ak.pem",
            "quote_file": "evidence/quote.out",
            "signature_file": "evidence/sig.out",
            "pcr_file": "evidence/pcrs.sha256",
            "pcr_selection": "sha256:16",
        },
        "measurements": {
            "manifest_file": "baseline/manifest.json",
            "event_log_file": "runtime/event_log.jsonl",
            "shadow_pcr": event_root,
            "event_log_root": event_root,
        },
        "supply_chain": {
            "provenance_file": "supply_chain/provenance.json",
            "provenance_digest": sha256_file(ROOT / "supply_chain/provenance.json"),
        },
    }

    out = ROOT / "evidence/evidence_bundle.json"
    out.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(bundle, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
