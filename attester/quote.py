#!/usr/bin/env python3
import argparse
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ak", default="keys/ak.ctx")
    parser.add_argument("--nonce", default="evidence/nonce.hex")
    parser.add_argument("--pcr", default="sha256:16")
    parser.add_argument("--quote", default="evidence/quote.out")
    parser.add_argument("--sig", default="evidence/sig.out")
    parser.add_argument("--pcrs", default="evidence/pcrs.sha256")
    args = parser.parse_args()

    nonce = Path(args.nonce).read_text(encoding="utf-8").strip()
    cmd = [
        "tpm2_quote",
        "-c",
        args.ak,
        "-l",
        args.pcr,
        "-q",
        nonce,
        "-m",
        args.quote,
        "-s",
        args.sig,
        "-o",
        args.pcrs,
        "-g",
        "sha256",
    ]

    print("[CMD]", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("[完成] quote 已生成")


if __name__ == "__main__":
    main()
