#!/usr/bin/env python3
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(4096), b""):
            h.update(block)
    return h.hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def main():
    app = ROOT / "workload/demo_app.py"
    req = ROOT / "workload/requirements.txt"
    build_dir = ROOT / "build"
    build_dir.mkdir(exist_ok=True)

    started = now_iso()
    cmd = [sys.executable, "-m", "py_compile", str(app)]
    subprocess.run(cmd, check=True)
    finished = now_iso()

    pycache = app.parent / "__pycache__"
    pyc_files = sorted(pycache.glob("demo_app.*.pyc"))
    if not pyc_files:
        raise RuntimeError("pyc artifact not found")
    artifact = pyc_files[-1]

    provenance = {
        "predicateType": "https://slsa.dev/provenance/v1",
        "builder": {"id": "local-builder"},
        "buildType": "local-python-py_compile",
        "invocation": {
            "command": " ".join(cmd),
            "parameters": {
                "python_executable": sys.executable,
                "python_version": sys.version.split()[0],
            },
        },
        "materials": [
            {
                "uri": "workload/demo_app.py",
                "digest": {"sha256": sha256_file(app)},
            },
            {
                "uri": "workload/requirements.txt",
                "digest": {"sha256": sha256_file(req)},
            },
        ],
        "subject": [
            {
                "name": str(artifact.relative_to(ROOT)),
                "digest": {"sha256": sha256_file(artifact)},
            }
        ],
        "metadata": {
            "buildStartedOn": started,
            "buildFinishedOn": finished,
        },
    }

    out = ROOT / "supply_chain/provenance.json"
    out.write_text(json.dumps(provenance, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(provenance, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
