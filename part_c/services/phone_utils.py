"""Indian phone number normalization and validation."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PhoneResult:
    ok: bool
    normalized: str | None
    error: str | None = None


def normalize_phone(raw: str | None) -> PhoneResult:
    """Normalize to a 10-digit Indian mobile number.

    Accepts spaces, dashes, +91, 91 prefix, or a single leading 0.
    """
    if raw is None:
        return PhoneResult(False, None, "Phone number is empty.")
    text = str(raw).strip()
    if not text:
        return PhoneResult(False, None, "Phone number is empty.")

    digits = re.sub(r"\D", "", text)
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    elif digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]

    if len(digits) != 10:
        return PhoneResult(
            False,
            None,
            "Phone must normalize to a 10-digit Indian mobile number.",
        )
    if digits[0] not in "6789":
        return PhoneResult(
            False,
            None,
            "Phone must start with 6, 7, 8, or 9 after normalization.",
        )
    return PhoneResult(True, digits, None)
