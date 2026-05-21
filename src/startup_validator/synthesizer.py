from __future__ import annotations

import json

from startup_validator.llm import LLMClient, LLMError, _normalize_verdict
from startup_validator.models import AgentReview, ValidationReport, Verdict

SYNTH_SYSTEM = """You are the lead partner synthesizing a multi-agent startup validation panel.
Combine the agent reviews into one coherent report. Be decisive but fair.

Return JSON:
{
  "overall_verdict": "strong|promising|mixed|weak|pass",
  "overall_score": 0-100,
  "executive_summary": "3-6 sentences",
  "unanimous_strengths": ["..."],
  "critical_risks": ["..."],
  "experiments": ["cheap tests to run in the next 2-4 weeks"]
}
"""


def _weighted_score(reviews: list[AgentReview], weights: dict[str, float]) -> int:
    if not reviews:
        return 0
    total_w = 0.0
    total = 0.0
    for r in reviews:
        w = weights.get(r.agent_id, 1.0)
        total += r.score * w
        total_w += w
    return int(round(total / total_w)) if total_w else 0


def _verdict_from_score(score: int) -> Verdict:
    if score >= 80:
        return Verdict.STRONG
    if score >= 65:
        return Verdict.PROMISING
    if score >= 45:
        return Verdict.MIXED
    if score >= 25:
        return Verdict.WEAK
    return Verdict.PASS


def synthesize_offline(
    idea: str,
    reviews: list[AgentReview],
    *,
    context: str | None = None,
    weights: dict[str, float] | None = None,
) -> ValidationReport:
    weights = weights or {}
    score = _weighted_score(reviews, weights)
    verdict = _verdict_from_score(score)

    strengths: list[str] = []
    risks: list[str] = []
    for r in reviews:
        strengths.extend(r.strengths[:2])
        risks.extend(r.concerns[:2])

    seen: set[str] = set()
    uniq_strengths, uniq_risks = [], []
    for s in strengths:
        if s not in seen:
            seen.add(s)
            uniq_strengths.append(s)
    seen.clear()
    for s in risks:
        if s not in seen:
            seen.add(s)
            uniq_risks.append(s)

    summaries = [r.summary for r in reviews if r.summary]
    exec_summary = (
        f"Panel weighted score: {score}/100 ({verdict.value}). "
        + " ".join(summaries[:2])
    )

    experiments = []
    for r in reviews:
        experiments.extend(r.key_questions[:1])
    experiments = list(dict.fromkeys(experiments))[:6]

    return ValidationReport(
        idea=idea,
        context=context,
        overall_verdict=verdict,
        overall_score=score,
        executive_summary=exec_summary,
        unanimous_strengths=uniq_strengths[:5],
        critical_risks=uniq_risks[:6],
        experiments=experiments,
        agent_reviews=reviews,
        metadata={"synthesis": "offline"},
    )


def synthesize_with_llm(
    idea: str,
    reviews: list[AgentReview],
    *,
    context: str | None = None,
    weights: dict[str, float] | None = None,
    llm: LLMClient | None = None,
) -> ValidationReport:
    llm = llm or LLMClient()
    payload = {
        "idea": idea,
        "context": context,
        "reviews": [r.model_dump(exclude={"raw"}) for r in reviews],
    }
    user = (
        "Synthesize these panel reviews:\n"
        + json.dumps(payload, indent=2)
        + "\n\nWeight agent scores mentally; YC and skeptical lenses should matter for go/no-go."
    )
    try:
        data = llm.complete_json(SYNTH_SYSTEM, user)
    except LLMError:
        report = synthesize_offline(idea, reviews, context=context, weights=weights)
        report.metadata["synthesis_fallback"] = True
        return report

    weights = weights or {}
    fallback_score = _weighted_score(reviews, weights)
    score = int(data.get("overall_score", fallback_score))
    return ValidationReport(
        idea=idea,
        context=context,
        overall_verdict=_normalize_verdict(str(data.get("overall_verdict", ""))),
        overall_score=score,
        executive_summary=str(data.get("executive_summary", "")),
        unanimous_strengths=list(data.get("unanimous_strengths") or []),
        critical_risks=list(data.get("critical_risks") or []),
        experiments=list(data.get("experiments") or []),
        agent_reviews=reviews,
        metadata={"synthesis": "llm"},
    )
