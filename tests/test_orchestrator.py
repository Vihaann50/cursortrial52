from pathlib import Path

from startup_validator.orchestrator import ValidationOrchestrator


def test_dry_run_panel():
    kb = Path(__file__).resolve().parents[1] / "knowledge"
    orch = ValidationOrchestrator(kb_path=kb, dry_run=True, max_workers=2)
    report = orch.validate(
        "AI copilot for compliance teams at mid-market banks",
        context="Two technical founders, 5 design partner calls",
    )
    assert report.overall_score >= 0
    assert len(report.agent_reviews) == 6
    assert report.executive_summary
