#!/usr/bin/env python3
import argparse
import secrets
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bytes", type=int, default=32)
    parser.add_argument("--out", default="evidence/nonce.hex")
    args = parser.parse_args()

    nonce = secrets.token_hex(args.bytes)
    out = Path(args.out)
    out.parent.mkdir(exist_ok=True)
    out.write_text(nonce + "\n", encoding="utf-8")
    print(nonce)


if __name__ == "__main__":
    main()
