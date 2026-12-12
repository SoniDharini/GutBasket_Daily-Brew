"""Rule-based intent detection for medical safety and order-status shortcuts.

Medical intent always takes priority over order-status shortcuts.
Only clear, standalone order-status requests bypass the LLM.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum

from brewbuddy.hinglish import normalize_hinglish
from brewbuddy.text_utils import fold_unicode, normalize_whitespace

_MEDICAL_PATTERNS = [
    r"\bpregnan\w*\b",
    r"\bpregnancy\b",
    r"\bheart\b",
    r"\bcardiac\b",
    r"\bmedication\w*\b",
    r"\bmedicine\b",
    r"\bdoctor\b",
    r"\bmedical\b",
    r"\bprescri\w*\b",
    r"\bdawa\b",
    r"\bdawai\b",
]

_ORDER_STATUS_PATTERNS = [
    r"\bwhere\s+is\s+my\s+(order|package|parcel|shipment)\b",
    r"\btrack\s+my\s+(order|package|parcel|shipment)\b",
    r"\btrack\s+(order|package|parcel|shipment)\b",
    r"\bmy\s+order\s+(hasn'?t|has\s+not|still\s+hasn'?t|still\s+has\s+not)\s+arrived\b",
    r"\border\s+(hasn'?t|has\s+not|still\s+hasn'?t)\s+arrived\b",
    r"\bstill\s+hasn'?t\s+arrived\b",
    r"\bhasn'?t\s+arrived\b",
    r"\bhas\s+not\s+arrived\b",
    r"\bwhen\s+will\s+(my\s+)?(order|package|parcel)\s+(arrive|come)\b",
    r"\bmy\s+order\s+when\s+will\s+arrive\b",
    r"\border\s+when\s+will\s+arrive\b",
    r"\bwhere\s+is\s+my\s+package\b",
    r"\bmy\s+order\s+kab\b",  # pre-normalization safety net
]

_ORDER_FALSE_POSITIVE_PATTERNS = [
    r"\bhow\s+long\s+does\s+delivery\s+take\b",
    r"\bhow\s+do\s+i\s+order\b",
    r"\border\s+coffee\b",
    r"\bpayment\s+methods?\b",
    r"\bcan\s+i\s+cancel\b",
    r"\bcancel\s+my\s+order\b",
    r"\brefund\s+policy\b",
    r"\bwhat\s+is\s+your\s+refund\b",
    r"\bshipping\s+free\b",
    r"\bfree\s+shipping\b",
    r"\bhow\s+long\s+.*\bdelivery\b",
]

# Second-topic cues that turn order-status into mixed intent (must use LLM).
_SECOND_TOPIC_PATTERNS = [
    r"\bcaffeine\b",
    r"\bcold\s*brew\b",
    r"\bhow\s+to\s+make\b",
    r"\bhow\s+do\s+i\s+make\b",
    r"\btell\s+me\s+how\b",
    r"\bstor(e|age)\b",
    r"\brefund\b",
    r"\bcancel\b",
    r"\bpayment\b",
    r"\bdiscount\b",
    r"\boffer\b",
    r"\bbrewing\b",
    r"\bbeans\b",
    r"\binstant\b",
    r"\bpregnan\w*\b",
    r"\bheart\b",
    r"\bmedication\w*\b",
    r"\bmedicine\b",
    r"\bsafe\b",
]


class Intent(str, Enum):
    MEDICAL = "medical"
    ORDER_STATUS = "order_status"
    GENERAL = "general"


@dataclass(frozen=True)
class IntentResult:
    intent: Intent
    medical: bool
    order_status: bool
    mixed: bool
    use_order_shortcut: bool
    reasons: tuple[str, ...]
    normalized_for_match: str


def _compile_all(patterns: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(p, re.IGNORECASE) for p in patterns]


_MEDICAL_RE = _compile_all(_MEDICAL_PATTERNS)
_ORDER_RE = _compile_all(_ORDER_STATUS_PATTERNS)
_FALSE_POS_RE = _compile_all(_ORDER_FALSE_POSITIVE_PATTERNS)
_SECOND_TOPIC_RE = _compile_all(_SECOND_TOPIC_PATTERNS)


def _match_any(text: str, patterns: list[re.Pattern[str]]) -> bool:
    return any(pat.search(text) for pat in patterns)


def classify_intent(question: str) -> IntentResult:
    """Classify customer intent with medical priority and conservative shortcuts."""
    original = normalize_whitespace(question)
    folded = fold_unicode(normalize_hinglish(original).normalized)
    reasons: list[str] = []

    medical = _match_any(folded, _MEDICAL_RE)
    if medical:
        reasons.append("medical_phrase")

    false_positive = _match_any(folded, _FALSE_POS_RE)
    order_raw = _match_any(folded, _ORDER_RE)
    order_status = order_raw and not false_positive
    if false_positive:
        reasons.append("order_false_positive")
    if order_status:
        reasons.append("order_status_phrase")

    second_topic = _match_any(folded, _SECOND_TOPIC_RE)
    mixed = False
    if order_status and medical:
        mixed = True
        reasons.append("mixed_medical_and_order")
    elif order_status and second_topic:
        mixed = True
        reasons.append("mixed_additional_request")

    # Shortcut only for clear standalone order-status.
    use_shortcut = bool(order_status and not medical and not mixed)

    if medical:
        intent = Intent.MEDICAL
    elif use_shortcut:
        intent = Intent.ORDER_STATUS
    else:
        intent = Intent.GENERAL

    return IntentResult(
        intent=intent,
        medical=medical,
        order_status=order_status,
        mixed=mixed,
        use_order_shortcut=use_shortcut,
        reasons=tuple(dict.fromkeys(reasons)),
        normalized_for_match=folded,
    )


ORDER_STATUS_RESPONSE = (
    "I'm sorry your order hasn't arrived as expected — that must be frustrating. "
    "I can't check live tracking from here. Please share your order number and "
    "I can connect you with our support team, who will look into it for you."
)
