from part_c.services.phone_utils import normalize_phone


def test_normalize_variants():
    assert normalize_phone("9876500011").normalized == "9876500011"
    assert normalize_phone("+91 98765 00011").normalized == "9876500011"
    assert normalize_phone("91-98765-00011").normalized == "9876500011"
    assert normalize_phone("09876500011").normalized == "9876500011"


def test_invalid_phone():
    assert normalize_phone("").ok is False
    assert normalize_phone("12345").ok is False
    assert normalize_phone("5876500011").ok is False
