"""Tests for knowledge-base loading, validation, and shared formatting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from brewbuddy.config import KB_PATH, ROOT_DIR
from brewbuddy.kb_loader import (
    EXPECTED_ENTRY_COUNT,
    KBEntry,
    KBValidationError,
    format_entries,
    format_entry,
    load_kb,
    load_kb_context,
    validate_entries,
)

# Original five PDF entries — must remain verbatim.
PDF_ENTRIES = {
    "kb-001": {
        "topic": "storage",
        "text": (
            "Keep Daily Brew cold brew refrigerated at 2–6°C. Once opened, finish "
            "within 7 days. Store coffee beans in an airtight container away from "
            "sunlight; use within 4 weeks of opening."
        ),
    },
    "kb-002": {
        "topic": "brewing",
        "text": (
            "For cold brew at home, mix 1 part coarse-ground coffee with 8 parts cold "
            "water, steep in the fridge for 12–16 hours, then strain."
        ),
    },
    "kb-003": {
        "topic": "health-safety",
        "text": (
            "Daily Brew products are food, not medicine. For pregnancy, heart "
            "conditions, or medication questions, advise the customer to consult "
            "their doctor. Never give medical advice."
        ),
    },
    "kb-004": {
        "topic": "orders",
        "text": (
            "Orders ship in 1–2 business days. Delivery takes 3–7 business days "
            "depending on pin code. For order status, ask for the order number and "
            "hand over to the support team."
        ),
    },
    "kb-005": {
        "topic": "caffeine",
        "text": (
            "One 200 ml bottle of Daily Brew cold brew has about 150 mg caffeine. "
            "One cup of our instant coffee has about 60 mg."
        ),
    },
}


def test_kb_path_points_to_single_json_file() -> None:
    assert KB_PATH.name == "knowledge_base.json"
    assert KB_PATH.parent.name == "kb"
    assert KB_PATH.is_file()
    # Guard against accidental glob("kb/*") design: only this JSON is the KB source.
    assert (ROOT_DIR / "kb" / "knowledge_base.json").resolve() == KB_PATH.resolve()


def test_load_kb_returns_exactly_twenty_entries() -> None:
    entries = load_kb()
    assert len(entries) == EXPECTED_ENTRY_COUNT == 20
    assert all(isinstance(e, KBEntry) for e in entries)


def test_load_kb_preserves_deterministic_order() -> None:
    first = [e.id for e in load_kb()]
    second = [e.id for e in load_kb()]
    assert first == second
    assert first == [f"kb-{i:03d}" for i in range(1, 21)]


def test_pdf_entries_preserved_verbatim() -> None:
    by_id = {e.id: e for e in load_kb()}
    for entry_id, expected in PDF_ENTRIES.items():
        assert entry_id in by_id
        assert by_id[entry_id].topic == expected["topic"]
        assert by_id[entry_id].text == expected["text"]


def test_unique_ids_and_required_fields() -> None:
    entries = load_kb()
    ids = [e.id for e in entries]
    assert len(ids) == len(set(ids))
    for entry in entries:
        assert entry.id.strip()
        assert entry.topic.strip()
        assert entry.text.strip()


def test_format_entry_uses_id_topic_text() -> None:
    entry = KBEntry(id="kb-001", topic="storage", text="Sample text.")
    formatted = format_entry(entry)
    assert formatted == "[kb-001] topic: storage\nSample text."


def test_format_entries_identical_for_shared_use() -> None:
    entries = load_kb()
    a = format_entries(entries)
    b = format_entries(list(entries))
    assert a == b
    assert a.startswith("[kb-001] topic: storage\n")
    assert "[kb-020]" in a
    # Must be formatted text, not raw JSON objects.
    assert '"topic"' not in a
    assert '"text"' not in a
    parsed_as_json = False
    try:
        json.loads(a)
        parsed_as_json = True
    except json.JSONDecodeError:
        parsed_as_json = False
    assert parsed_as_json is False


def test_baseline_and_optimized_must_share_formatter() -> None:
    """Regression guard: same helper produces one canonical context string."""
    entries, context = load_kb_context()
    assert format_entries(entries) == context
    # Full-KB context used by baseline must match formatting all entries.
    assert context == format_entries(load_kb())


def test_validate_entries_rejects_duplicate_ids() -> None:
    raw = [
        {"id": "kb-001", "topic": "a", "text": "one"},
        {"id": "kb-001", "topic": "b", "text": "two"},
    ]
    with pytest.raises(KBValidationError, match="Duplicate"):
        validate_entries(raw)


def test_validate_entries_rejects_missing_fields() -> None:
    with pytest.raises(KBValidationError, match="missing required"):
        validate_entries([{"id": "kb-001", "topic": "storage"}])


def test_validate_entries_rejects_empty_content() -> None:
    with pytest.raises(KBValidationError, match="non-empty"):
        validate_entries([{"id": "kb-001", "topic": "storage", "text": "  "}])


def test_validate_entries_rejects_non_array() -> None:
    with pytest.raises(KBValidationError, match="JSON array"):
        validate_entries({"id": "kb-001"})


def test_load_kb_rejects_invalid_json(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(KBValidationError, match="Invalid JSON"):
        load_kb(bad)


def test_load_kb_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        load_kb(missing)


def test_load_kb_does_not_read_sibling_files(tmp_path: Path) -> None:
    """Only the explicit JSON path is loaded — sibling docs must be ignored."""
    kb_dir = tmp_path / "kb"
    kb_dir.mkdir()
    target = kb_dir / "knowledge_base.json"
    sibling = kb_dir / "README.md"
    sibling.write_text("# should never be loaded", encoding="utf-8")
    target.write_text(
        json.dumps(
            [{"id": "kb-001", "topic": "storage", "text": "Keep refrigerated."}]
        ),
        encoding="utf-8",
    )
    entries = load_kb(target)
    assert len(entries) == 1
    assert "should never be loaded" not in format_entries(entries)
