#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

chmod +x scripts/run_*.sh || true

./scripts/run_normal.sh
./scripts/run_tamper_runtime_file.sh
./scripts/run_tamper_event_delete.sh
./scripts/run_tamper_event_reorder.sh
./scripts/run_tamper_provenance.sh
./scripts/run_replay.sh

echo "[完成] 全部场景已跑完，结果见 results/*.json"

