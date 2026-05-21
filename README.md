# Startup Idea Validator

Multi-agent panel that stress-tests a startup idea through **YC**, **a16z**, skeptical VC, customer/PM, competitive strategy, and operator/GTM lenses — grounded in **your** knowledge base.

## How it works

```mermaid
flowchart LR
  Idea[Founder idea + context] --> Orch[Orchestrator]
  KB[(Knowledge base)] --> Orch
  Orch --> A1[YC Partner]
  Orch --> A2[a16z Market]
  Orch --> A3[Skeptical VC]
  Orch --> A4[Customer PM]
  Orch --> A5[Competitive Strategy]
  Orch --> A6[Operator GTM]
  A1 --> Synth[Synthesizer]
  A2 --> Synth
  A3 --> Synth
  A4 --> Synth
  A5 --> Synth
  A6 --> Synth
  Synth --> Report[JSON + Markdown report]
```

1. You add markdown/text under `knowledge/` (YC essays, a16z memos, your playbooks).
2. Each agent pulls tagged excerpts + scores the idea (0–100) with verdict, strengths, concerns, and questions.
3. A synthesizer merges panel output into an executive summary, risks, and 2–4 week experiments.

Agents run **in parallel** by default (thread pool). Configure lenses in `config/agents.yaml`.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# Offline smoke test (no API keys)
startup-validator --dry-run "Marketplace for climate credits aimed at SMB manufacturers"

# With your knowledge base
startup-validator --kb ./knowledge "$(cat examples/sample_idea.txt)" --context "Pre-seed, two founders"

# Write artifacts
startup-validator --kb ./knowledge --idea-file examples/sample_idea.txt --out ./reports
```

## LLM setup

Set one provider:

```bash
export OPENAI_API_KEY=sk-...
export VALIDATOR_LLM_PROVIDER=openai   # default
export VALIDATOR_LLM_MODEL=gpt-4o-mini # optional

# or
export ANTHROPIC_API_KEY=sk-ant-...
export VALIDATOR_LLM_PROVIDER=anthropic
export VALIDATOR_LLM_MODEL=claude-3-5-sonnet-20241022
```

Optional: `VALIDATOR_MAX_WORKERS=6`

## Your knowledge base

See [knowledge/README.md](knowledge/README.md). Replace sample paraphrases with your licensed notes, transcripts, and frameworks. Tag files in `knowledge/manifest.yaml` so each agent lens retrieves the right material.

## Customize the panel

Edit `config/agents.yaml` to add/remove lenses, weights, `knowledge_tags`, and focus prompts.

```bash
startup-validator --list-agents
```

## Output

- Terminal: Rich summary + per-agent table
- `--out dir/`: `validation_report.md` and `validation_report.json`

Exit code `1` when overall score &lt; 45 (useful for CI gates).

## Project layout

| Path | Purpose |
|------|---------|
| `src/startup_validator/` | Core package |
| `config/agents.yaml` | Agent pool definitions |
| `knowledge/` | Your KB (sample stubs included) |
| `examples/` | Sample ideas |

## License

MIT — you are responsible for content you add to `knowledge/`.
