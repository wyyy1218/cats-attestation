#!/usr/bin/env python3
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZERO = "0" * 64


def canonical(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4096), b""):
            h.update(block)
    return h.hexdigest()


def read_events(log_path: Path) -> list[dict]:
    if not log_path.exists():
        return []
    events = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            events.append(json.loads(line))
    return events


def append_event(event_type: str, rel_path: str):
    log_path = ROOT / "runtime/event_log.jsonl"
    log_path.parent.mkdir(exist_ok=True)

    events = read_events(log_path)
    seq = len(events) + 1
    prev = events[-1]["event_digest"] if events else ZERO

    target = ROOT / rel_path
    event = {
        "seq": seq,
        "type": event_type,
        "path": rel_path,
        "sha256": sha256_file(target),
        "prev_event_digest": prev,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    event["event_digest"] = sha256_bytes(canonical(event))

    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")

    print(json.dumps(event, indent=2, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True)
    parser.add_argument("--path", required=True)
    args = parser.parse_args()
    append_event(args.type, args.path)


if __name__ == "__main__":
    main()
