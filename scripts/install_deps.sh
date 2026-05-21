#!/usr/bin/env bash
set -euo pipefail

sudo apt update
sudo apt install -y \
  swtpm \
  swtpm-tools \
  tpm2-tools \
  tpm2-abrmd \
  openssl \
  python3 \
  python3-pip \
  python3-venv \
  jq \
  tree

python3 -m pip install --user pyyaml rich flask matplotlib

echo "[完成] 依赖已安装"
