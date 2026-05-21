#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/run_normal.sh

cp runtime/event_log.jsonl runtime/event_log.jsonl.bak
trap 'mv -f runtime/event_log.jsonl.bak runtime/event_log.jsonl' EXIT

# 删除事件日志第 3 行
awk 'NR!=3{print}' runtime/event_log.jsonl.bak > runtime/event_log.jsonl

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/tamper_event_delete.json >/dev/null || true

echo "[完成] 已生成 results/tamper_event_delete.json"

