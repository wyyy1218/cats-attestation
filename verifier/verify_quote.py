#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any

from .utils import ROOT, VerifyResult, read_json


def verify_quote(
    *,
    ak_pub_pem: Path,
    quote_file: Path,
    sig_file: Path,
    pcr_file: Path,
    nonce_hex: str,
    hash_alg: str = "sha256",
) -> VerifyResult:
    cmd = [
        "tpm2_checkquote",
        "-u",
        str(ak_pub_pem),
        "-m",
        str(quote_file),
        "-s",
        str(sig_file),
        "-f",
        str(pcr_file),
        "-g",
        hash_alg,
        "-q",
        nonce_hex,
    ]

    try:
        proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    except FileNotFoundError as e:
        return VerifyResult(ok=False, details={"reason": "tpm2_checkquote not found", "error": str(e)})

    ok = proc.returncode == 0
    details: dict[str, Any] = {
        "cmd": " ".join(cmd),
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    return VerifyResult(ok=ok, details=details)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--bundle", default="evidence/evidence_bundle.json")
    args = parser.parse_args()

    bundle = read_json(ROOT / args.bundle)
    tpm_quote = bundle.get("tpm_quote", {}) if isinstance(bundle, dict) else {}
    ak_pub = ROOT / tpm_quote.get("ak_pub", "keys/ak.pem")
    quote_file = ROOT / tpm_quote.get("quote_file", "evidence/quote.out")
    sig_file = ROOT / tpm_quote.get("signature_file", "evidence/sig.out")
    pcr_file = ROOT / tpm_quote.get("pcr_file", "evidence/pcrs.sha256")
    nonce = bundle.get("nonce", "")

    res = verify_quote(
        ak_pub_pem=ak_pub,
        quote_file=quote_file,
        sig_file=sig_file,
        pcr_file=pcr_file,
        nonce_hex=nonce,
    )
    print(json.dumps({"ok": res.ok, **res.details}, indent=2, ensure_ascii=False))
    raise SystemExit(0 if res.ok else 2)


if __name__ == "__main__":
    main()

