from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from startup_validator.agents import load_agent_configs, run_agent_safe
from startup_validator.kb import load_knowledge_base
from startup_validator.llm import LLMClient
from startup_validator.models import ValidationReport
from startup_validator.synthesizer import synthesize_offline, synthesize_with_llm


class ValidationOrchestrator:
    def __init__(
        self,
        *,
        kb_path: Path,
        agents_config: Path | None = None,
        llm: LLMClient | None = None,
        dry_run: bool = False,
        max_workers: int | None = None,
    ):
        self.kb_path = kb_path
        self.agents = load_agent_configs(agents_config)
        self.llm = llm
        self.dry_run = dry_run
        self.max_workers = max_workers or int(os.getenv("VALIDATOR_MAX_WORKERS", "6"))

    def validate(self, idea: str, *, context: str | None = None) -> ValidationReport:
        chunks = load_knowledge_base(self.kb_path)
        weights = {a.id: a.weight for a in self.agents}

        reviews = self._run_panel(idea, chunks, context=context)
        if self.dry_run:
            return synthesize_offline(idea, reviews, context=context, weights=weights)

        return synthesize_with_llm(
            idea,
            reviews,
            context=context,
            weights=weights,
            llm=self.llm,
        )

    def _run_panel(self, idea: str, chunks, *, context: str | None):
        if len(self.agents) <= 1 or self.max_workers == 1:
            return [
                run_agent_safe(
                    a,
                    idea,
                    chunks,
                    context=context,
                    llm=self.llm,
                    dry_run=self.dry_run,
                )
                for a in self.agents
            ]

        results = []
        with ThreadPoolExecutor(max_workers=min(self.max_workers, len(self.agents))) as pool:
            futures = {
                pool.submit(
                    run_agent_safe,
                    agent,
                    idea,
                    chunks,
                    context=context,
                    llm=self.llm,
                    dry_run=self.dry_run,
                ): agent
                for agent in self.agents
            }
            for fut in as_completed(futures):
                results.append(fut.result())

        order = {a.id: i for i, a in enumerate(self.agents)}
        results.sort(key=lambda r: order.get(r.agent_id, 999))
        return results
