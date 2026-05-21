from __future__ import annotations

import json
import os
import re
from typing import Any

from startup_validator.models import AgentReview, Verdict


class LLMError(RuntimeError):
    pass


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise LLMError("Model response did not contain valid JSON")
    return json.loads(match.group())


def _normalize_verdict(value: str) -> Verdict:
    v = (value or "").strip().lower()
    mapping = {
        "strong": Verdict.STRONG,
        "promising": Verdict.PROMISING,
        "mixed": Verdict.MIXED,
        "weak": Verdict.WEAK,
        "pass": Verdict.PASS,
        "reject": Verdict.PASS,
        "no": Verdict.PASS,
    }
    return mapping.get(v, Verdict.MIXED)


class LLMClient:
    def __init__(
        self,
        *,
        provider: str | None = None,
        model: str | None = None,
        temperature: float = 0.4,
    ):
        self.provider = (provider or os.getenv("VALIDATOR_LLM_PROVIDER", "openai")).lower()
        self.model = model or os.getenv(
            "VALIDATOR_LLM_MODEL",
            "gpt-4o-mini" if self.provider == "openai" else "claude-3-5-sonnet-20241022",
        )
        self.temperature = temperature

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        if self.provider == "anthropic":
            return self._anthropic(system, user)
        if self.provider == "openai":
            return self._openai(system, user)
        raise LLMError(f"Unsupported provider: {self.provider}")

    def _openai(self, system: str, user: str) -> dict[str, Any]:
        try:
            from openai import OpenAI
        except ImportError as e:
            raise LLMError("openai package not installed") from e

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise LLMError("OPENAI_API_KEY is not set")

        client = OpenAI(api_key=api_key)
        resp = client.chat.completions.create(
            model=self.model,
            temperature=self.temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        content = resp.choices[0].message.content or ""
        return _extract_json(content)

    def _anthropic(self, system: str, user: str) -> dict[str, Any]:
        try:
            import anthropic
        except ImportError as e:
            raise LLMError("anthropic package not installed") from e

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY is not set")

        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=self.model,
            max_tokens=4096,
            temperature=self.temperature,
            system=system + "\n\nRespond with a single JSON object only.",
            messages=[{"role": "user", "content": user}],
        )
        text = "".join(getattr(b, "text", "") for b in resp.content)
        return _extract_json(text)


def parse_agent_review(data: dict[str, Any], agent_id: str, agent_name: str) -> AgentReview:
    return AgentReview(
        agent_id=agent_id,
        agent_name=agent_name,
        verdict=_normalize_verdict(str(data.get("verdict", "mixed"))),
        score=int(max(0, min(100, data.get("score", 50)))),
        summary=str(data.get("summary", "")),
        strengths=list(data.get("strengths") or []),
        concerns=list(data.get("concerns") or []),
        key_questions=list(data.get("key_questions") or []),
        evidence_gaps=list(data.get("evidence_gaps") or []),
        citations_used=list(data.get("citations_used") or []),
        raw=data,
    )
