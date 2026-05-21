from __future__ import annotations

import argparse
import sys
from pathlib import Path

from rich.console import Console

from startup_validator import __version__
from startup_validator.orchestrator import ValidationOrchestrator
from startup_validator.report import print_report, write_outputs


def _default_kb() -> Path:
    return Path(__file__).resolve().parents[2] / "knowledge"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate a startup idea with a multi-agent panel (YC, a16z, VC, PM, …)",
    )
    parser.add_argument("idea", nargs="?", help="Startup idea (or use --idea-file)")
    parser.add_argument("--idea-file", type=Path, help="Read idea from a text/markdown file")
    parser.add_argument("--context", help="Extra founder context (team, traction, constraints)")
    parser.add_argument("--context-file", type=Path, help="Read context from file")
    parser.add_argument(
        "--kb",
        type=Path,
        default=_default_kb(),
        help="Knowledge base root (default: ./knowledge)",
    )
    parser.add_argument(
        "--agents-config",
        type=Path,
        help="YAML agent definitions (default: config/agents.yaml)",
    )
    parser.add_argument("--dry-run", action="store_true", help="Offline mock panel (no API keys)")
    parser.add_argument("--provider", choices=["openai", "anthropic"], help="LLM provider")
    parser.add_argument("--model", help="Model name override")
    parser.add_argument("--workers", type=int, default=6, help="Parallel agent workers")
    parser.add_argument("--out", type=Path, help="Write JSON + markdown report to directory")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--list-agents",
        action="store_true",
        help="List configured validation lenses and exit",
    )

    args = parser.parse_args(argv)
    console = Console()

    if args.list_agents:
        from startup_validator.agents import load_agent_configs

        for a in load_agent_configs(args.agents_config):
            console.print(f"[bold]{a.name}[/] ({a.id}) — tags: {', '.join(a.knowledge_tags)}")
        return 0

    idea = args.idea
    if args.idea_file:
        idea = args.idea_file.read_text(encoding="utf-8").strip()
    if not idea:
        parser.error("Provide an idea as an argument or via --idea-file")

    context = args.context
    if args.context_file:
        context = args.context_file.read_text(encoding="utf-8").strip()

    from startup_validator.llm import LLMClient

    llm = None
    if not args.dry_run:
        llm = LLMClient(provider=args.provider, model=args.model)

    orch = ValidationOrchestrator(
        kb_path=args.kb,
        agents_config=args.agents_config,
        llm=llm,
        dry_run=args.dry_run,
        max_workers=args.workers,
    )

    console.print("[dim]Running validation panel…[/]")
    report = orch.validate(idea, context=context)
    print_report(report, console)

    if args.out:
        md, js = write_outputs(report, args.out)
        console.print(f"\n[green]Wrote[/] {md} and {js}")

    return 0 if report.overall_score >= 45 else 1


if __name__ == "__main__":
    sys.exit(main())
