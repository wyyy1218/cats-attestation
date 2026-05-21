#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TPM_STATE_DIR="$ROOT_DIR/swtpm-state"

mkdir -p "$TPM_STATE_DIR"

if pgrep -f "swtpm socket.*2321" >/dev/null 2>&1; then
  echo "[INFO] swtpm already running"
else
  swtpm socket \
    --tpm2 \
    --tpmstate dir="$TPM_STATE_DIR" \
    --ctrl type=tcp,port=2322 \
    --server type=tcp,port=2321 \
    --flags startup-clear \
    --daemon
  echo "[INFO] swtpm started"
fi

echo 'export TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=2321"' > "$ROOT_DIR/.tpm_env"

source "$ROOT_DIR/.tpm_env"

tpm2_startup -c >/dev/null 2>&1 || true
tpm2_getcap properties-fixed | sed -n '1,12p'
