from __future__ import annotations

from pathlib import Path

import yaml

from startup_validator.kb import retrieve_for_agent
from startup_validator.llm import LLMClient, LLMError, parse_agent_review
from startup_validator.models import AgentConfig, AgentReview, KnowledgeChunk

AGENT_SYSTEM = """You are one specialist on a startup validation panel.
Your job is to stress-test a startup idea using ONLY the provided knowledge excerpts
plus general reasoning. Cite excerpt sources when you apply a framework or criterion.

Return JSON with this exact shape:
{
  "verdict": "strong|promising|mixed|weak|pass",
  "score": 0-100,
  "summary": "2-4 sentences",
  "strengths": ["..."],
  "concerns": ["..."],
  "key_questions": ["questions founders must answer"],
  "evidence_gaps": ["what data is missing"],
  "citations_used": ["source ids from excerpts"]
}

Scoring guide:
- 80+: strong (would advocate)
- 65-79: promising (worth pursuing with clear risks)
- 45-64: mixed (major unknowns)
- 25-44: weak (serious flaws)
- below 25 or fatal flaw: pass (do not pursue as stated)
"""


def load_agent_configs(config_path: Path | None = None) -> list[AgentConfig]:
    if config_path is None:
        config_path = Path(__file__).resolve().parents[2] / "config" / "agents.yaml"
    with config_path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return [AgentConfig.model_validate(a) for a in data.get("agents", [])]


def _format_excerpts(chunks: list[KnowledgeChunk]) -> str:
    if not chunks:
        return "(No knowledge base excerpts matched this lens. Apply your lens using general best practices.)"
    parts = []
    for ch in chunks:
        parts.append(f"--- [{ch.source}] tags={','.join(ch.tags)}\n{ch.text}")
    return "\n\n".join(parts)


def build_agent_prompt(
    agent: AgentConfig,
    idea: str,
    context: str | None,
    chunks: list[KnowledgeChunk],
) -> str:
    ctx_block = f"\nAdditional context from founder:\n{context}\n" if context else ""
    return f"""Lens: {agent.name}
Perspective focus:
{agent.focus.strip()}

Startup idea:
{idea}
{ctx_block}
Knowledge excerpts for this lens:
{_format_excerpts(chunks)}

Evaluate the idea from your lens. Be direct and specific. Attack weak assumptions.
"""


def run_agent_review(
    agent: AgentConfig,
    idea: str,
    all_chunks: list[KnowledgeChunk],
    *,
    context: str | None = None,
    llm: LLMClient | None = None,
) -> AgentReview:
    llm = llm or LLMClient()
    relevant = retrieve_for_agent(all_chunks, agent.knowledge_tags, idea=idea)
    user_prompt = build_agent_prompt(agent, idea, context, relevant)
    data = llm.complete_json(AGENT_SYSTEM, user_prompt)
    review = parse_agent_review(data, agent.id, agent.name)
    review.citations_used = review.citations_used or [c.source for c in relevant[:3]]
    return review


def run_agent_review_mock(
    agent: AgentConfig,
    idea: str,
    *,
    context: str | None = None,
) -> AgentReview:
    """Deterministic offline review for tests and --dry-run."""
    from startup_validator.models import Verdict

    base = 55 + (len(idea) % 15)
    if "ai" in idea.lower():
        base -= 5
    verdict = Verdict.MIXED if base < 65 else Verdict.PROMISING
    return AgentReview(
        agent_id=agent.id,
        agent_name=agent.name,
        verdict=verdict,
        score=base,
        summary=f"[dry-run] {agent.name} evaluated the idea with placeholder logic.",
        strengths=["Clear problem statement assumed", "Founder context provided" if context else "Idea is articulable"],
        concerns=["Replace --dry-run with a real LLM call for production validation"],
        key_questions=["Who is the paying customer?", "What is the 10x wedge?"],
        evidence_gaps=["Customer interviews", "Pricing tests"],
        citations_used=[],
    )


def run_agent_safe(
    agent: AgentConfig,
    idea: str,
    all_chunks: list[KnowledgeChunk],
    *,
    context: str | None = None,
    llm: LLMClient | None = None,
    dry_run: bool = False,
) -> AgentReview:
    if dry_run:
        return run_agent_review_mock(agent, idea, context=context)
    try:
        return run_agent_review(agent, idea, all_chunks, context=context, llm=llm)
    except LLMError as e:
        from startup_validator.models import Verdict

        return AgentReview(
            agent_id=agent.id,
            agent_name=agent.name,
            verdict=Verdict.MIXED,
            score=0,
            summary=f"Agent failed: {e}",
            concerns=[str(e)],
            key_questions=["Retry with valid API keys"],
        )
