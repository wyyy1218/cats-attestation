#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/run_normal.sh

cp supply_chain/provenance.json supply_chain/provenance.json.bak
trap 'mv -f supply_chain/provenance.json.bak supply_chain/provenance.json' EXIT

python3 - <<'PY'
import json
from pathlib import Path
path = Path("supply_chain/provenance.json")
obj = json.loads(path.read_text(encoding="utf-8"))
obj.setdefault("builder", {})["id"] = "evil-builder"
path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
PY

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/tamper_provenance.json >/dev/null || true

echo "[完成] 已生成 results/tamper_provenance.json"

