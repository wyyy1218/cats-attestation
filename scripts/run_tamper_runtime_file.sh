#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/run_normal.sh

cp workload/config.yaml workload/config.yaml.bak
trap 'mv -f workload/config.yaml.bak workload/config.yaml' EXIT

# 篡改运行时配置（本场景不修改供应链侧材料文件）
python3 - <<'PY'
from pathlib import Path
p = Path("workload/config.yaml")
text = p.read_text(encoding="utf-8").splitlines()
out = []
changed = False
for line in text:
    if line.strip().startswith("debug:"):
        out.append("debug: true")
        changed = True
    else:
        out.append(line)
if not changed:
    out.append("debug: true")
p.write_text("\n".join(out) + "\n", encoding="utf-8")
PY

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/tamper_runtime_file.json >/dev/null || true

echo "[完成] 已生成 results/tamper_runtime_file.json"

