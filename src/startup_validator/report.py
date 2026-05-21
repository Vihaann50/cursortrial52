from __future__ import annotations

import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from startup_validator.models import ValidationReport, Verdict

VERDICT_COLOR = {
    Verdict.STRONG: "green",
    Verdict.PROMISING: "cyan",
    Verdict.MIXED: "yellow",
    Verdict.WEAK: "red",
    Verdict.PASS: "bright_red",
}


def render_markdown(report: ValidationReport) -> str:
    lines = [
        "# Startup Idea Validation Report",
        "",
        f"**Overall:** {report.overall_verdict.value.upper()} ({report.overall_score}/100)",
        "",
        "## Executive Summary",
        report.executive_summary,
        "",
        "## Unanimous Strengths",
    ]
    lines.extend(f"- {s}" for s in report.unanimous_strengths) or ["- (none)"]
    lines.extend(["", "## Critical Risks"])
    lines.extend(f"- {r}" for r in report.critical_risks) or ["- (none)"]
    lines.extend(["", "## Recommended Experiments (2–4 weeks)"])
    lines.extend(f"- {e}" for e in report.experiments) or ["- (none)"]
    lines.extend(["", "## Agent Panel"])
    for r in report.agent_reviews:
        lines.extend(
            [
                "",
                f"### {r.agent_name} — {r.verdict.value} ({r.score}/100)",
                r.summary,
                "",
                "**Strengths**",
            ]
        )
        lines.extend(f"- {s}" for s in r.strengths)
        lines.extend(["", "**Concerns**"])
        lines.extend(f"- {c}" for c in r.concerns)
        lines.extend(["", "**Key questions**"])
        lines.extend(f"- {q}" for q in r.key_questions)
    lines.append("")
    return "\n".join(lines)


def print_report(report: ValidationReport, console: Console | None = None) -> None:
    console = console or Console()
    color = VERDICT_COLOR.get(report.overall_verdict, "white")
    console.print(
        Panel(
            report.executive_summary,
            title=f"[bold {color}]{report.overall_verdict.value.upper()}[/] — {report.overall_score}/100",
            subtitle="Startup Validator",
        )
    )

    table = Table(title="Agent Panel")
    table.add_column("Lens")
    table.add_column("Verdict")
    table.add_column("Score")
    table.add_column("Summary", overflow="fold")
    for r in report.agent_reviews:
        c = VERDICT_COLOR.get(r.verdict, "white")
        table.add_row(
            r.agent_name,
            f"[{c}]{r.verdict.value}[/{c}]",
            str(r.score),
            r.summary[:120] + ("…" if len(r.summary) > 120 else ""),
        )
    console.print(table)

    if report.critical_risks:
        console.print("\n[bold red]Critical risks[/]")
        for risk in report.critical_risks:
            console.print(f"  • {risk}")

    if report.experiments:
        console.print("\n[bold cyan]Run these experiments[/]")
        for exp in report.experiments:
            console.print(f"  • {exp}")


def write_outputs(report: ValidationReport, out_dir: Path) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / "validation_report.md"
    json_path = out_dir / "validation_report.json"
    md_path.write_text(render_markdown(report), encoding="utf-8")
    json_path.write_text(
        json.dumps(report.model_dump(), indent=2, default=str),
        encoding="utf-8",
    )
    return md_path, json_path
