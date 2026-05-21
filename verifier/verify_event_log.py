#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .utils import (
    ROOT,
    ZERO_HEX_32,
    VerifyResult,
    canonical_json_bytes,
    compute_shadow_pcr_from_event_digests,
    read_json,
    read_jsonl,
    sha256_bytes,
)


def _recompute_event_digest(event: dict[str, Any]) -> str:
    if "event_digest" not in event:
        raise ValueError("missing field: event_digest")
    tmp = dict(event)
    tmp.pop("event_digest", None)
    return sha256_bytes(canonical_json_bytes(tmp))


def verify_event_log(
    *,
    event_log_path: Path,
    expected_root_hex: str,
) -> VerifyResult:
    events = read_jsonl(event_log_path)
    if not events:
        return VerifyResult(ok=False, details={"reason": "event log is empty"})

    problems: list[dict[str, Any]] = []
    recomputed_digests: list[str] = []

    # 序号连续、前序摘要链、逐项重算事件摘要
    for i, ev in enumerate(events):
        seq = ev.get("seq")
        expected_seq = i + 1
        if seq != expected_seq:
            problems.append(
                {
                    "kind": "seq_not_continuous",
                    "expected_seq": expected_seq,
                    "actual_seq": seq,
                }
            )

        prev = ev.get("prev_event_digest")
        if i == 0:
            if prev != ZERO_HEX_32:
                problems.append(
                    {
                        "kind": "first_prev_digest_invalid",
                        "expected": ZERO_HEX_32,
                        "actual": prev,
                    }
                )
        else:
            expected_prev = events[i - 1].get("event_digest")
            if prev != expected_prev:
                problems.append(
                    {
                        "kind": "prev_digest_mismatch",
                        "seq": seq,
                        "expected_prev": expected_prev,
                        "actual_prev": prev,
                    }
                )

        try:
            recomputed = _recompute_event_digest(ev)
        except (ValueError, TypeError) as e:
            problems.append({"kind": "event_digest_recompute_error", "seq": seq, "error": str(e)})
            continue

        actual = ev.get("event_digest")
        if actual != recomputed:
            problems.append(
                {
                    "kind": "event_digest_mismatch",
                    "seq": seq,
                    "expected": recomputed,
                    "actual": actual,
                }
            )
        recomputed_digests.append(recomputed)

    if recomputed_digests:
        recomputed_root = compute_shadow_pcr_from_event_digests(recomputed_digests)
    else:
        recomputed_root = ""

    if expected_root_hex and recomputed_root and expected_root_hex != recomputed_root:
        problems.append(
            {
                "kind": "event_log_root_mismatch",
                "expected_root": expected_root_hex,
                "recomputed_root": recomputed_root,
            }
        )

    ok = len(problems) == 0
    return VerifyResult(
        ok=ok,
        details={
            "event_count": len(events),
            "recomputed_root": recomputed_root,
            "expected_root": expected_root_hex,
            "problems": problems,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="runtime/event_log.jsonl")
    parser.add_argument("--bundle", default="evidence/evidence_bundle.json")
    args = parser.parse_args()

    bundle = read_json(ROOT / args.bundle)
    expected_root = (
        bundle.get("measurements", {}).get("event_log_root", "") if isinstance(bundle, dict) else ""
    )

    res = verify_event_log(event_log_path=ROOT / args.log, expected_root_hex=expected_root)
    print(json.dumps({"ok": res.ok, **res.details}, indent=2, ensure_ascii=False))
    raise SystemExit(0 if res.ok else 2)


if __name__ == "__main__":
    main()

