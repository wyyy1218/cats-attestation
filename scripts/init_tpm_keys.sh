#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

if [[ ! -f "$ROOT_DIR/.tpm_env" ]]; then
  echo "[ERROR] .tpm_env not found. Run ./scripts/start_swtpm.sh first."
  exit 1
fi

source "$ROOT_DIR/.tpm_env"

# 清理上次失败遗留的 TPM 会话/瞬态对象
tpm2_flushcontext -t >/dev/null 2>&1 || true
tpm2_flushcontext -l >/dev/null 2>&1 || true
tpm2_flushcontext -s >/dev/null 2>&1 || true

mkdir -p "$ROOT_DIR/keys"
cd "$ROOT_DIR/keys"

rm -f primary.ctx ek.ctx ek.pub ak.ctx ak.name ak.pub ak.pem

tpm2_createprimary -C o -c primary.ctx
tpm2_createek -c ek.ctx -G rsa -u ek.pub
tpm2_flushcontext -t >/dev/null 2>&1 || true

tpm2_createak \
  -C ek.ctx \
  -c ak.ctx \
  -G rsa \
  -g sha256 \
  -s rsassa \
  -u ak.pub \
  -n ak.name \
  -f pem

tpm2_readpublic \
  -c ak.ctx \
  -f pem \
  -o ak.pem

ls -lh primary.ctx ak.ctx ak.pub ak.name ak.pem
echo "[完成] AK 密钥已初始化"
