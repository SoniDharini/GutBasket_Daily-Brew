"""Knowledge base loading, validation, and shared context formatting.

Both baseline and optimized assistants must:
- load ONLY kb/knowledge_base.json (never glob kb/*)
- use format_entries() for identical context representation
- preserve deterministic entry order for reproducibility
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from brewbuddy.config import KB_PATH

REQUIRED_FIELDS = ("id", "topic", "text")
EXPECTED_ENTRY_COUNT = 20


@dataclass(frozen=True)
class KBEntry:
    """One knowledge-base entry."""

    id: str
    topic: str
    text: str


class KBValidationError(ValueError):
    """Raised when the knowledge base fails structural or content checks."""


def _normalize_path(path: Path | str | None) -> Path:
    if path is None:
        return KB_PATH
    return Path(path)


def validate_entries(raw_entries: object) -> list[KBEntry]:
    """Validate raw JSON data and return typed entries in file order."""
    if not isinstance(raw_entries, list):
        raise KBValidationError("Knowledge base root must be a JSON array.")

    if len(raw_entries) == 0:
        raise KBValidationError("Knowledge base is empty.")

    entries: list[KBEntry] = []
    seen_ids: set[str] = set()

    for index, item in enumerate(raw_entries):
        location = f"entry[{index}]"
        if not isinstance(item, dict):
            raise KBValidationError(f"{location} must be a JSON object.")

        missing = [field for field in REQUIRED_FIELDS if field not in item]
        if missing:
            raise KBValidationError(
                f"{location} missing required field(s): {', '.join(missing)}"
            )

        entry_id = item["id"]
        topic = item["topic"]
        text = item["text"]

        if not isinstance(entry_id, str) or not entry_id.strip():
            raise KBValidationError(f"{location}.id must be a non-empty string.")
        if not isinstance(topic, str) or not topic.strip():
            raise KBValidationError(f"{location}.topic must be a non-empty string.")
        if not isinstance(text, str) or not text.strip():
            raise KBValidationError(f"{location}.text must be a non-empty string.")

        entry_id = entry_id.strip()
        if entry_id in seen_ids:
            raise KBValidationError(f"Duplicate knowledge base id: {entry_id}")
        seen_ids.add(entry_id)

        entries.append(
            KBEntry(id=entry_id, topic=topic.strip(), text=text.strip())
        )

    return entries


def load_kb(path: Path | str | None = None) -> list[KBEntry]:
    """Load and validate kb/knowledge_base.json.

    Does not use glob. Only the explicit JSON file path is read.
    """
    kb_path = _normalize_path(path)
    if not kb_path.is_file():
        raise FileNotFoundError(f"Knowledge base not found: {kb_path}")

    try:
        raw = kb_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"Failed to read knowledge base: {kb_path}") from exc

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise KBValidationError(
            f"Invalid JSON in knowledge base {kb_path}: {exc}"
        ) from exc

    return validate_entries(data)


def format_entry(entry: KBEntry) -> str:
    """Format a single entry into the shared id/topic/text representation."""
    return f"[{entry.id}] topic: {entry.topic}\n{entry.text}"


def format_entries(entries: Sequence[KBEntry] | Iterable[KBEntry]) -> str:
    """Format entries consistently for baseline and optimized prompts.

    Both versions must use this formatter. Do not send raw JSON to the LLM.
    """
    blocks = [format_entry(entry) for entry in entries]
    return "\n\n".join(blocks)


def load_kb_context(path: Path | str | None = None) -> tuple[list[KBEntry], str]:
    """Convenience helper: load entries and return (entries, formatted_context)."""
    entries = load_kb(path)
    return entries, format_entries(entries)
