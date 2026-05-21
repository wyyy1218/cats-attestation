#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.table import Table


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def render_result(result: dict[str, Any]) -> None:
    console = Console()

    decision = result.get("decision")
    level = result.get("level")
    trust = result.get("trust_score")
    risk = result.get("risk_score")
    attester = result.get("attester_id")

    header = f"attester_id={attester}\ndecision={decision}\nlevel={level}\ntrust_score={trust}\nrisk_score={risk}"
    console.print(Panel(header, title="CATS Attestation Result", expand=False))

    claims = result.get("claims", {})
    if isinstance(claims, dict):
        t = Table(title="Claims", show_lines=False)
        t.add_column("Key")
        t.add_column("Value")
        for k in sorted(claims.keys()):
            t.add_row(str(k), str(claims[k]))
        console.print(t)

    violations = result.get("violations", [])
    t2 = Table(title="Violations", show_lines=True)
    t2.add_column("rule_id")
    t2.add_column("severity")
    t2.add_column("reason")
    t2.add_column("evidence")
    if isinstance(violations, list) and violations:
        for v in violations:
            if not isinstance(v, dict):
                continue
            t2.add_row(
                str(v.get("rule_id", "")),
                str(v.get("severity", "")),
                str(v.get("reason", "")),
                str(v.get("evidence", "")),
            )
    else:
        t2.add_row("-", "-", "no violations", "-")
    console.print(t2)

    actions = result.get("recommended_actions", [])
    t3 = Table(title="Recommended Actions", show_lines=True)
    t3.add_column("action")
    if isinstance(actions, list) and actions:
        for a in actions:
            t3.add_row(str(a))
    else:
        t3.add_row("none")
    console.print(t3)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--result", default="results/normal.json")
    args = parser.parse_args()

    path = Path(args.result)
    if not path.exists():
        raise SystemExit(f"result file not found: {path}")
    obj = _read_json(path)
    if not isinstance(obj, dict):
        raise SystemExit("result json is not an object")
    render_result(obj)


if __name__ == "__main__":
    main()

