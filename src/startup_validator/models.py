from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Verdict(str, Enum):
    STRONG = "strong"
    PROMISING = "promising"
    MIXED = "mixed"
    WEAK = "weak"
    PASS = "pass"


class KnowledgeChunk(BaseModel):
    source: str
    tags: list[str] = Field(default_factory=list)
    text: str


class AgentConfig(BaseModel):
    id: str
    name: str
    knowledge_tags: list[str] = Field(default_factory=list)
    weight: float = 1.0
    focus: str = ""


class AgentReview(BaseModel):
    agent_id: str
    agent_name: str
    verdict: Verdict
    score: int = Field(ge=0, le=100, description="0-100 conviction score")
    summary: str
    strengths: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    key_questions: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    citations_used: list[str] = Field(default_factory=list)
    raw: dict[str, Any] | None = None


class ValidationReport(BaseModel):
    idea: str
    context: str | None = None
    overall_verdict: Verdict
    overall_score: int
    executive_summary: str
    unanimous_strengths: list[str] = Field(default_factory=list)
    critical_risks: list[str] = Field(default_factory=list)
    experiments: list[str] = Field(default_factory=list)
    agent_reviews: list[AgentReview] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
