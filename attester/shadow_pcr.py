#!/usr/bin/env python3
import argparse
import hashlib
import json
from pathlib import Path

ZERO_BYTES = bytes.fromhex("00" * 32)


def read_events(path: Path) -> list[dict]:
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def compute_shadow_pcr(events: list[dict]) -> str:
    pcr = ZERO_BYTES
    for event in events:
        digest = bytes.fromhex(event["event_digest"])
        pcr = hashlib.sha256(pcr + digest).digest()
    return pcr.hex()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="runtime/event_log.jsonl")
    parser.add_argument("--out", default="evidence/event_log_root.hex")
    args = parser.parse_args()

    events = read_events(Path(args.log))
    root = compute_shadow_pcr(events)

    out = Path(args.out)
    out.parent.mkdir(exist_ok=True)
    out.write_text(root + "\n", encoding="utf-8")
    print(root)


if __name__ == "__main__":
    main()
