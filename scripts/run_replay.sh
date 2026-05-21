#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/run_normal.sh

# 保留旧 TPM 引用、签名与 PCR，仅换新随机数并重打包，校验应失败（随机数与引用不匹配）
python3 -m verifier.nonce >/dev/null
python3 attester/build_evidence_bundle.py >/dev/null

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/replay.json >/dev/null || true

echo "[完成] 已生成 results/replay.json"

