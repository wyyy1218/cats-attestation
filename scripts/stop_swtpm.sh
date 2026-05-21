#!/usr/bin/env bash
set -euo pipefail
pkill -f "swtpm socket.*2321" || true
echo "[INFO] swtpm stopped if it was running"
