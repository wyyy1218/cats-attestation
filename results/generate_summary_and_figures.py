#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
FIG_DIR = ROOT / "figures"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    scenarios = [
        "normal",
        "tamper_runtime_file",
        "tamper_event_delete",
        "tamper_event_reorder",
        "tamper_provenance",
        "replay",
    ]

    rows: list[dict[str, Any]] = []
    for s in scenarios:
        p = RESULTS_DIR / f"{s}.json"
        if not p.exists():
            continue
        obj = read_json(p)
        claims = obj.get("claims", {}) if isinstance(obj, dict) else {}
        rows.append(
            {
                "Scenario": s,
                "Quote": claims.get("quote_valid"),
                "Nonce": claims.get("nonce_valid"),
                "Event_Log": claims.get("event_log_valid"),
                "Provenance": claims.get("provenance_valid"),
                "Runtime": claims.get("runtime_integrity_valid"),
                "TrustScore": obj.get("trust_score"),
                "RiskScore": obj.get("risk_score"),
                "Decision": obj.get("decision"),
            }
        )

    # 写入 Markdown 汇总表
    out_lines = []
    out_lines.append("# Experiment Summary\n")
    out_lines.append(
        "| Scenario | Quote | Nonce | Event Log | Provenance | Runtime | TrustScore | RiskScore | Decision |"
    )
    out_lines.append("|---|---|---|---|---|---|---:|---:|---|")
    for r in rows:
        out_lines.append(
            f"| {r['Scenario']} | {r['Quote']} | {r['Nonce']} | {r['Event_Log']} | {r['Provenance']} | {r['Runtime']} | {r['TrustScore']} | {r['RiskScore']} | {r['Decision']} |"
        )

    (RESULTS_DIR / "summary.md").write_text("\n".join(out_lines) + "\n", encoding="utf-8")

    # 导出柱状图
    FIG_DIR.mkdir(exist_ok=True)
    labels = [r["Scenario"] for r in rows]
    pretty_labels = [
        "Normal",
        "Tamper Runtime",
        "Delete Log",
        "Reorder Log",
        "Tamper Prov.",
        "Replay",
    ][: len(labels)]
    trust = [int(r["TrustScore"] or 0) for r in rows]
    risk = [int(r["RiskScore"] or 0) for r in rows]
    decisions = [str(r["Decision"]) for r in rows]

    # 图表字号与分辨率
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "axes.titlesize": 13,
            "axes.labelsize": 11,
            "xtick.labelsize": 10,
            "ytick.labelsize": 10,
            "legend.fontsize": 10,
            "figure.dpi": 150,
            "savefig.dpi": 400,
        }
    )

    decision_color = {
        "allow": "#2E8B57",
        "allow_with_warning": "#E69F00",
        "deny": "#C44E52",
    }
    bar_colors = [decision_color.get(d, "#4C72B0") for d in decisions]

    def bar_plot(
        values: list[int],
        title: str,
        ylabel: str,
        out: Path,
        ylim: tuple[int, int],
    ) -> None:
        fig, ax = plt.subplots(figsize=(10.5, 4.8))

        bars = ax.bar(pretty_labels, values, color=bar_colors, edgecolor="#2F2F2F", linewidth=0.6)

        ax.set_title(title, pad=10, fontweight="bold")
        ax.set_ylabel(ylabel)
        ax.set_xlabel("Scenario")
        ax.set_ylim(*ylim)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.35)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", rotation=18)

        # 柱顶标注数值
        y_span = ylim[1] - ylim[0]
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2.0,
                bar.get_height() + y_span * 0.015,
                f"{value}",
                ha="center",
                va="bottom",
                fontsize=9.5,
                color="#1F1F1F",
            )

        # 决策颜色图例
        legend_items = [
            plt.Rectangle((0, 0), 1, 1, color=decision_color["allow"], label="Allow"),
            plt.Rectangle((0, 0), 1, 1, color=decision_color["allow_with_warning"], label="Warning"),
            plt.Rectangle((0, 0), 1, 1, color=decision_color["deny"], label="Deny"),
        ]
        ax.legend(
            handles=legend_items,
            loc="upper right",
            frameon=True,
            framealpha=0.85,
            facecolor="white",
            edgecolor="#DDDDDD",
        )

        plt.tight_layout()
        plt.savefig(out, bbox_inches="tight", facecolor="white")
        plt.close()

    bar_plot(
        trust,
        "Trust Score Across Experimental Scenarios",
        "Trust Score",
        FIG_DIR / "trust_scores.png",
        (0, 105),
    )
    bar_plot(
        risk,
        "Risk Score Across Experimental Scenarios",
        "Risk Score",
        FIG_DIR / "risk_scores.png",
        (0, 85),
    )

    print("[完成] 已生成 results/summary.md")
    print("[完成] 已生成 figures/trust_scores.png")
    print("[完成] 已生成 figures/risk_scores.png")


if __name__ == "__main__":
    main()

