#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

./scripts/stop_swtpm.sh
rm -rf swtpm-state/*
./scripts/start_swtpm.sh
source ./.tpm_env
./scripts/init_tpm_keys.sh

python3 supply_chain/generate_provenance.py >/dev/null
python3 baseline/generate_manifest.py >/dev/null

rm -f runtime/event_log.jsonl
python3 runtime/event_logger.py --type build --path workload/demo_app.py >/dev/null
python3 runtime/event_logger.py --type deploy --path workload/config.yaml >/dev/null
python3 runtime/event_logger.py --type dependency_check --path workload/requirements.txt >/dev/null
python3 runtime/event_logger.py --type execute_app --path workload/demo_app.py >/dev/null
python3 runtime/event_logger.py --type config_read --path workload/config.yaml >/dev/null

python3 attester/shadow_pcr.py >/dev/null
python3 attester/extend_pcr_from_event_log.py >/dev/null

python3 -m verifier.nonce >/dev/null
tpm2_flushcontext -t || true
tpm2_flushcontext -l || true
tpm2_flushcontext -s || true
python3 attester/quote.py >/dev/null
python3 attester/build_evidence_bundle.py >/dev/null

python3 -m verifier.verify_bundle \
  --bundle evidence/evidence_bundle.json \
  --policy policy/policy.yaml \
  --out results/normal.json >/dev/null

echo "[完成] 已生成 results/normal.json"

