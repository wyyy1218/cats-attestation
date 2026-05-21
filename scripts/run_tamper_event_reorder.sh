#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/run_normal.sh

cp runtime/event_log.jsonl runtime/event_log.jsonl.bak
trap 'mv -f runtime/event_log.jsonl.bak runtime/event_log.jsonl' EXIT

# 交换日志第 4、5 行顺序
awk 'NR==4{l4=$0; next} NR==5{print; print l4; next} {print}' runtime/event_log.jsonl.bak > runtime/event_log.jsonl

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/tamper_event_reorder.json >/dev/null || true

echo "[完成] 已生成 results/tamper_event_reorder.json"

