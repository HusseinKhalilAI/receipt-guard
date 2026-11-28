from engine.rule_parser import label_receipt_lines,valid_labels
from decimal import Decimal
import pytest
from engine.rule_parser import extract_amount

def test_labels_length_match_lines():
    ocr_lines = ["lidl gmbh","milch 9.00","bar 10.00","vielen Dank"]
    assert len(label_receipt_lines(ocr_lines)) == len(ocr_lines)


def test_labels_validity():
    ocr_lines = ["lidl gmbh","milch 9.00","bar 10.00","vielen Dank"]
    labels = label_receipt_lines(ocr_lines)
    for lbl in labels:
        assert lbl in valid_labels

@pytest.mark.parametrize(
    "line, expected_amount",
    [
        ("Summe EUR 12,03", Decimal("12.03")),
        ("Bar 29.50", Decimal("29.50")),
        ("Vollmilch 1L   1,49 A", Decimal("1.49")),
        ("Cappuccino 4,30€", Decimal("4.30")),
        ("*1,49", Decimal("1.49")),
        ("jö Rabatt -25%   -0,37", Decimal("-0.37")),
        ("Leergut Rückgabe   0,25-", Decimal("-0.25")),
        ("2 x 1,29   2,58", Decimal("2.58")),
        ("0,512 kg x 2,99 €/kg", Decimal("2.99")),
        ("1 Ausz. Lotto 6-45 -45,20-45,20 0", Decimal("-45.20")),
    ],
)
def test_extract_amount_finds_rightmost_amount_with_sign(line, expected_amount):
    assert extract_amount(line) == expected_amount


@pytest.mark.parametrize(
    "line",
    [
        "",
        "Danke für Ihren Einkauf",
        "20.10.2026 14:33",
        "Die 20-10-2026 13:27:57",
        "Tel.: 0732/662739",
        "ATU25209002",
        "Bon 4711",
        "12,345",
        "0622 075270/01 20.10.26 13:54",
        "20.10.26",      
    ],
)
def test_extract_amount_returns_none_without_amount(line):
    assert extract_amount(line) is None