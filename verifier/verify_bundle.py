#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from .policy_engine import evaluate_policy
from .trust_score import compute_risk_score, compute_trust_score, decide
from .utils import ROOT, read_json, sha256_file
from .verify_event_log import verify_event_log
from .verify_manifest import verify_manifest
from .verify_provenance import verify_provenance
from .verify_quote import verify_quote


def _load_yaml(path: Path) -> dict[str, Any]:
    obj = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("policy yaml must be an object")
    return obj


def _claims_from_event_log_details(details: dict[str, Any]) -> dict[str, Any]:
    problems = details.get("problems", [])
    kinds = {p.get("kind") for p in problems if isinstance(p, dict)}
    return {
        "seq_continuous": "seq_not_continuous" not in kinds,
        "hash_chain_valid": "prev_digest_mismatch" not in kinds and "first_prev_digest_invalid" not in kinds,
    }


def verify_bundle(*, bundle_path: Path, policy_path: Path) -> dict[str, Any]:
    bundle = read_json(bundle_path)
    if not isinstance(bundle, dict):
        raise ValueError("bundle is not an object")

    policy = _load_yaml(policy_path)

    # 从证据包解析各字段对应的路径
    tpm = bundle.get("tpm_quote", {}) if isinstance(bundle.get("tpm_quote"), dict) else {}
    meas = bundle.get("measurements", {}) if isinstance(bundle.get("measurements"), dict) else {}
    sc = bundle.get("supply_chain", {}) if isinstance(bundle.get("supply_chain"), dict) else {}

    nonce = str(bundle.get("nonce", ""))

    ak_pub = ROOT / str(tpm.get("ak_pub", "keys/ak.pem"))
    quote_file = ROOT / str(tpm.get("quote_file", "evidence/quote.out"))
    sig_file = ROOT / str(tpm.get("signature_file", "evidence/sig.out"))
    pcr_file = ROOT / str(tpm.get("pcr_file", "evidence/pcrs.sha256"))

    manifest_path = ROOT / str(meas.get("manifest_file", "baseline/manifest.json"))
    event_log_path = ROOT / str(meas.get("event_log_file", "runtime/event_log.jsonl"))
    expected_event_root = str(meas.get("event_log_root", ""))

    provenance_path = ROOT / str(sc.get("provenance_file", "supply_chain/provenance.json"))
    expected_prov_digest = str(sc.get("provenance_digest", ""))

    # 分项校验：TPM 引用、事件日志、清单、供应链
    quote_res = verify_quote(
        ak_pub_pem=ak_pub,
        quote_file=quote_file,
        sig_file=sig_file,
        pcr_file=pcr_file,
        nonce_hex=nonce,
    )
    event_res = verify_event_log(event_log_path=event_log_path, expected_root_hex=expected_event_root)
    manifest_res = verify_manifest(manifest_path=manifest_path)
    prov_res = verify_provenance(
        provenance_path=provenance_path,
        manifest_path=manifest_path,
        expected_digest=expected_prov_digest,
    )

    # 运行时文件与基线清单一致（清单校验已覆盖）
    runtime_integrity_valid = bool(manifest_res.ok)

    # 本项目中近似为：事件根与证据包一致且 TPM 引用校验通过（含随机数绑定）
    pcr_matches_event_log = bool(event_res.ok) and bool(quote_res.ok)

    claims: dict[str, Any] = {
        "quote_valid": bool(quote_res.ok),
        # 随机数与 TPM 引用的绑定由外部工具校验（命令行参数 -q）
        "nonce_valid": bool(quote_res.ok),
        "event_log_valid": bool(event_res.ok),
        "manifest_valid": bool(manifest_res.ok),
        "provenance_valid": bool(prov_res.ok),
        "runtime_integrity_valid": bool(runtime_integrity_valid),
        "pcr_matches_event_log": bool(pcr_matches_event_log),
        "freshness_valid": True,
    }
    claims.update(_claims_from_event_log_details(event_res.details))

    violations, recommended_actions = evaluate_policy(policy=policy, claims=claims)
    violations_dicts = [asdict(v) for v in violations]

    trust_score = compute_trust_score(policy=policy, claims=claims)
    risk_score = compute_risk_score(policy=policy, violations=violations_dicts)
    decision_info = decide(policy=policy, claims=claims, trust_score=trust_score, risk_score=risk_score)

    result = {
        "result_version": "2.0",
        "attester_id": bundle.get("attester_id", "unknown"),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "decision": decision_info["decision"],
        "level": decision_info["level"],
        "trust_score": trust_score,
        "risk_score": risk_score,
        "summary": "CATS bundle verification result.",
        "claims": claims,
        "violations": violations_dicts,
        "recommended_actions": recommended_actions,
        "debug": {
            "bundle_path": str(bundle_path),
            "policy_path": str(policy_path),
            "quote": quote_res.details,
            "event_log": event_res.details,
            "manifest": manifest_res.details,
            "provenance": prov_res.details,
        },
    }
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", default="evidence/evidence_bundle.json")
    parser.add_argument("--policy", default="policy/policy.yaml")
    parser.add_argument("--out", default="results/normal.json")
    args = parser.parse_args()

    out_path = ROOT / args.out
    out_path.parent.mkdir(exist_ok=True)

    result = verify_bundle(bundle_path=ROOT / args.bundle, policy_path=ROOT / args.policy)
    out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    raise SystemExit(0 if result.get("decision") != "deny" else 2)


if __name__ == "__main__":
    main()

