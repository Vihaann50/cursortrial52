from __future__ import annotations

import re
from pathlib import Path

import yaml

from startup_validator.models import KnowledgeChunk


def load_manifest(kb_root: Path) -> dict:
    manifest_path = kb_root / "manifest.yaml"
    if not manifest_path.exists():
        return {"tags": {}, "defaults": {}}
    with manifest_path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _split_paragraphs(text: str, max_chars: int = 1200) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    buf: list[str] = []
    size = 0
    for p in paragraphs:
        if size + len(p) > max_chars and buf:
            chunks.append("\n\n".join(buf))
            buf, size = [], 0
        buf.append(p)
        size += len(p)
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def load_knowledge_base(kb_root: Path) -> list[KnowledgeChunk]:
    """Load markdown/text files from knowledge/ tree into tagged chunks."""
    kb_root = kb_root.resolve()
    if not kb_root.is_dir():
        raise FileNotFoundError(f"Knowledge base not found: {kb_root}")

    manifest = load_manifest(kb_root)
    tag_overrides: dict[str, list[str]] = manifest.get("files", {}) or {}

    chunks: list[KnowledgeChunk] = []
    patterns = ("*.md", "*.txt", "*.markdown")

    for pattern in patterns:
        for path in sorted(kb_root.rglob(pattern)):
            if path.name == "manifest.yaml" or path.name.upper() == "README.md":
                continue
            rel = path.relative_to(kb_root).as_posix()
            text = path.read_text(encoding="utf-8").strip()
            if not text:
                continue

            tags = list(tag_overrides.get(rel, []))
            if not tags:
                parts = path.relative_to(kb_root).parts
                tags = [parts[0]] if len(parts) > 1 else ["general"]
                if len(parts) > 2:
                    tags.append(parts[1].replace(".md", "").replace(".txt", ""))

            for i, piece in enumerate(_split_paragraphs(text)):
                chunks.append(
                    KnowledgeChunk(
                        source=f"{rel}#chunk{i}",
                        tags=[t.lower() for t in tags],
                        text=piece,
                    )
                )
    return chunks


def retrieve_for_agent(
    chunks: list[KnowledgeChunk],
    tags: list[str],
    *,
    top_k: int = 6,
    idea: str = "",
) -> list[KnowledgeChunk]:
    """Tag overlap + light keyword scoring (no embeddings required)."""
    if not chunks:
        return []

    tag_set = {t.lower() for t in tags}
    idea_tokens = {
        w.lower()
        for w in re.findall(r"[a-zA-Z]{4,}", idea)
        if w.lower() not in _STOPWORDS
    }

    scored: list[tuple[float, KnowledgeChunk]] = []
    for ch in chunks:
        ch_tags = set(ch.tags)
        tag_score = len(tag_set & ch_tags) * 3.0
        if tag_set & ch_tags:
            tag_score += 1.0
        text_tokens = {w.lower() for w in re.findall(r"[a-zA-Z]{4,}", ch.text)}
        overlap = len(idea_tokens & text_tokens)
        score = tag_score + overlap * 0.5
        if score > 0:
            scored.append((score, ch))

    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored:
        return chunks[:top_k]

    return [c for _, c in scored[:top_k]]


_STOPWORDS = frozenset(
    {
        "that",
        "this",
        "with",
        "from",
        "have",
        "will",
        "your",
        "they",
        "their",
        "about",
        "would",
        "could",
        "should",
        "startup",
        "company",
        "product",
        "market",
        "users",
        "customers",
    }
)
