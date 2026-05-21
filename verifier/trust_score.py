#!/usr/bin/env python3
from __future__ import annotations

from typing import Any


def compute_trust_score(*, policy: dict[str, Any], claims: dict[str, Any]) -> int:
    weights = policy.get("weights", {})
    if not isinstance(weights, dict):
        weights = {}

    mapping = {
        "tpm_quote": bool(claims.get("quote_valid")) and bool(claims.get("nonce_valid")),
        "event_log_integrity": bool(claims.get("event_log_valid")),
        "provenance": bool(claims.get("provenance_valid")),
        "runtime_integrity": bool(claims.get("runtime_integrity_valid")),
        "freshness": bool(claims.get("freshness_valid", True)),
    }

    score = 0
    for k, ok in mapping.items():
        w = int(weights.get(k, 0) or 0)
        score += w if ok else 0
    return max(0, min(100, score))


def compute_risk_score(*, policy: dict[str, Any], violations: list[dict[str, Any]]) -> int:
    sev_weights = policy.get("severity_weights", {})
    if not isinstance(sev_weights, dict):
        sev_weights = {}

    total = 0
    for v in violations:
        sev = (v.get("severity") if isinstance(v, dict) else None) or "low"
        total += int(sev_weights.get(sev, 0) or 0)
    return max(0, total)


def decide(*, policy: dict[str, Any], claims: dict[str, Any], trust_score: int, risk_score: int) -> dict[str, str]:
    required = policy.get("required", {})
    if not isinstance(required, dict):
        required = {}

    # 策略「必选项」为真而对应声明为假时直接否决
    for k in ("quote_valid", "nonce_valid", "pcr_matches_event_log"):
        req = required.get(k)
        if req is True and not bool(claims.get(k)):
            return {"decision": "deny", "level": "Untrusted"}

    thresholds = policy.get("thresholds", {})
    if not isinstance(thresholds, dict):
        thresholds = {}

    trusted_th = int(thresholds.get("trusted", 90) or 90)
    warning_th = int(thresholds.get("warning", 70) or 70)

    if trust_score >= trusted_th and risk_score <= 10:
        return {"decision": "allow", "level": "Trusted"}
    if trust_score >= warning_th and risk_score <= 30:
        return {"decision": "allow_with_warning", "level": "Warning"}
    return {"decision": "deny", "level": "Untrusted"}

