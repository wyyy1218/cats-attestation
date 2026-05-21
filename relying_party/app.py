#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import Flask, abort, redirect, render_template_string, request, url_for


ROOT = Path(__file__).resolve().parents[1]


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        if isinstance(obj, dict):
            events.append(obj)
    return events


def list_scenarios() -> list[str]:
    results_dir = ROOT / "results"
    if not results_dir.exists():
        return []
    names: list[str] = []
    for p in sorted(results_dir.glob("*.json")):
        names.append(p.stem)
    return names


def load_result(scenario: str) -> dict[str, Any]:
    path = ROOT / "results" / f"{scenario}.json"
    if not path.exists():
        raise FileNotFoundError(str(path))
    obj = _read_json(path)
    if not isinstance(obj, dict):
        raise ValueError("result json is not an object")
    obj["_path"] = str(path)
    return obj


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def index():
        scenarios = list_scenarios()
        if not scenarios:
            return render_template_string(
                "<h2>CATS Dashboard</h2><p>No results found in <code>results/</code>.</p>"
            )
        scenario = request.args.get("scenario") or scenarios[0]
        return redirect(url_for("view_result", scenario=scenario))

    @app.get("/result/<scenario>")
    def view_result(scenario: str):
        try:
            result = load_result(scenario)
        except Exception:
            abort(404)

        scenarios = list_scenarios()
        claims = result.get("claims", {}) if isinstance(result.get("claims"), dict) else {}
        violations = result.get("violations", []) if isinstance(result.get("violations"), list) else []
        actions = result.get("recommended_actions", []) if isinstance(result.get("recommended_actions"), list) else []

        # 时间线取自当前运行时日志（与证据包登记路径一致）
        timeline = _read_jsonl(ROOT / "runtime/event_log.jsonl")

        tpl = """
        <!doctype html>
        <html>
          <head>
            <meta charset="utf-8" />
            <title>CATS Dashboard</title>
            <style>
              body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }
              .row { display: flex; gap: 16px; flex-wrap: wrap; }
              .card { border: 1px solid #ddd; border-radius: 10px; padding: 14px 16px; min-width: 260px; }
              code { background: #f6f6f6; padding: 2px 6px; border-radius: 6px; }
              table { border-collapse: collapse; width: 100%; margin-top: 10px; }
              th, td { border: 1px solid #ddd; padding: 8px; font-size: 14px; vertical-align: top; }
              th { background: #fafafa; text-align: left; }
              .muted { color: #666; font-size: 13px; }
              .pill { display: inline-block; padding: 2px 10px; border-radius: 999px; border: 1px solid #ddd; }
            </style>
          </head>
          <body>
            <h2>CATS Dashboard</h2>
            <div class="muted">Result file: <code>{{ result["_path"] }}</code></div>

            <form method="get" action="{{ url_for('index') }}" style="margin-top: 12px;">
              <label>Scenario:</label>
              <select name="scenario">
                {% for s in scenarios %}
                  <option value="{{ s }}" {% if s == scenario %}selected{% endif %}>{{ s }}</option>
                {% endfor %}
              </select>
              <button type="submit">Open</button>
            </form>

            <div class="row" style="margin-top: 16px;">
              <div class="card">
                <div><b>attester_id</b>: <span class="pill">{{ result.get("attester_id") }}</span></div>
                <div><b>decision</b>: <span class="pill">{{ result.get("decision") }}</span></div>
                <div><b>level</b>: <span class="pill">{{ result.get("level") }}</span></div>
              </div>
              <div class="card">
                <div><b>trust_score</b>: <span class="pill">{{ result.get("trust_score") }}</span></div>
                <div><b>risk_score</b>: <span class="pill">{{ result.get("risk_score") }}</span></div>
                <div class="muted">timestamp: {{ result.get("timestamp") }}</div>
              </div>
            </div>

            <h3 style="margin-top: 22px;">Claims</h3>
            <table>
              <tr><th>Key</th><th>Value</th></tr>
              {% for k in claims_keys %}
                <tr><td>{{ k }}</td><td>{{ claims[k] }}</td></tr>
              {% endfor %}
            </table>

            <h3 style="margin-top: 22px;">Violations</h3>
            <table>
              <tr><th>rule_id</th><th>severity</th><th>reason</th><th>evidence</th></tr>
              {% if violations|length == 0 %}
                <tr><td colspan="4">no violations</td></tr>
              {% else %}
                {% for v in violations %}
                  <tr>
                    <td>{{ v.get("rule_id") }}</td>
                    <td>{{ v.get("severity") }}</td>
                    <td>{{ v.get("reason") }}</td>
                    <td><code>{{ v.get("evidence") }}</code></td>
                  </tr>
                {% endfor %}
              {% endif %}
            </table>

            <h3 style="margin-top: 22px;">Recommended actions</h3>
            <ul>
              {% if actions|length == 0 %}
                <li>none</li>
              {% else %}
                {% for a in actions %}
                  <li><code>{{ a }}</code></li>
                {% endfor %}
              {% endif %}
            </ul>

            <h3 style="margin-top: 22px;">Event timeline (runtime/event_log.jsonl)</h3>
            <table>
              <tr><th>seq</th><th>type</th><th>path</th><th>sha256</th><th>timestamp</th></tr>
              {% if timeline|length == 0 %}
                <tr><td colspan="5">no event log found</td></tr>
              {% else %}
                {% for e in timeline %}
                  <tr>
                    <td>{{ e.get("seq") }}</td>
                    <td>{{ e.get("type") }}</td>
                    <td><code>{{ e.get("path") }}</code></td>
                    <td class="muted"><code>{{ e.get("sha256") }}</code></td>
                    <td class="muted">{{ e.get("timestamp") }}</td>
                  </tr>
                {% endfor %}
              {% endif %}
            </table>
          </body>
        </html>
        """
        return render_template_string(
            tpl,
            scenario=scenario,
            scenarios=scenarios,
            result=result,
            claims=claims,
            claims_keys=sorted(claims.keys()),
            violations=violations,
            actions=actions,
            timeline=timeline,
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(host="127.0.0.1", port=5000, debug=True)

