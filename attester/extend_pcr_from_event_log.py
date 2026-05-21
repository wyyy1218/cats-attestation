#!/usr/bin/env python3
import argparse
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default="evidence/event_log_root.hex")
    parser.add_argument("--pcr", default="16")
    args = parser.parse_args()

    digest = Path(args.root).read_text(encoding="utf-8").strip()
    cmd = ["tpm2_pcrextend", f"{args.pcr}:sha256={digest}"]
    print("[CMD]", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print(f"[完成] PCR {args.pcr} 已用事件日志根 {digest} 扩展")


if __name__ == "__main__":
    main()
