#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/start_swtpm.sh
./scripts/init_tpm_keys.sh

echo "[完成] 环境已初始化"
