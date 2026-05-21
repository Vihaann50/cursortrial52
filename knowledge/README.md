# Knowledge base

Drop your validation playbooks here as `.md` or `.txt` files. The agent pool retrieves tagged excerpts per lens (YC partner, a16z market, skeptical VC, etc.).

## Layout

```
knowledge/
  manifest.yaml      # optional tag overrides per file
  yc/                # YC essays, batch advice, Startup School notes
  a16z/              # market memos, investment theses
  vc/                # diligence checklists, red flags
  product/           # JTBD, discovery scripts
  strategy/          # moats, competition frameworks
  gtm/               # sales, unit economics, PLG notes
```

## Adding content

1. Create or edit markdown files under the folders above.
2. Register tags in `manifest.yaml` if folder names do not match `config/agents.yaml` tags.
3. Re-run validation — no reindex step required (tag + keyword retrieval).

## Tips

- Prefer **actionable** excerpts (questions, thresholds, examples) over generic inspiration.
- Keep chunks under ~1–2 screens; the loader splits on paragraphs automatically.
- You own licensing for pasted material; sample files are paraphrased public frameworks, not full text.
