import re
from decimal import Decimal

import pytest

from engine.rule_parser import (
    extract_amount,
    label_receipt_lines,
    valid_labels,
    whole_word_payment_pattern,
)


def test_labels_length_match_lines():
    ocr_lines = ["lidl gmbh", "milch 9.00", "bar 10.00", "vielen Dank"]
    assert len(label_receipt_lines(ocr_lines)) == len(ocr_lines)


def test_labels_validity():
    ocr_lines = ["lidl gmbh", "milch 9.00", "bar 10.00", "vielen Dank"]
    labels = label_receipt_lines(ocr_lines)
    for label in labels:
        assert label in valid_labels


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


@pytest.mark.parametrize(
    "line, expected_label",
    [
        ("SUMME EUR 12,03", "TOTAL"),
        ("Gesamt EUR: 0,80", "TOTAL"),
        ("zu zahlen 7,50", "TOTAL"),
        ("Zwischensumme EUR 31.74", "SUBTOTAL"),
        ("Vollmilch 1L   1,49 A", "ITEM"),
        ("Pfand Einweg   0,25", "DEPOSIT"),
        ("EINL. LEERG. 20% -3,28 B", "DEPOSIT"),
        ("Preiskorrektur 30% -2,22", "DISCOUNT"),
        ("Storno Milch -1,49", "DISCOUNT"),
        ("Aktionsersparnis 0,26", "ITEM_INFO"),
        ("20.10.2026 14:33", "META"),
        ("Die 20-10-2026 13:27:57", "META"),
        ("Datum 21.10.26", "META"),
        ("Rechnung Nr. 11372", "META"),
        ("1. Kopie", "META"),
        ("Bedienung keine Angabe", "META"),
        ("Bon 4711", "META"),
        ("Re-Nr.: 466514", "META"),
    ],
)
def test_label_receipt_lines_labels_single_line(line, expected_label):
    assert label_receipt_lines([line]) == [expected_label]


@pytest.mark.parametrize(
    "ocr_lines, expected_labels",
    [
        (["Vollmilch 1,49 A", "Summe 12,03", "Total-EFT EUR: 12,03"], ["ITEM", "TOTAL", "PAYMENT"]),
        (["Summe 12,03", "Bar 20,00", "Rückgeld 7,97"], ["TOTAL", "PAYMENT", "CHANGE"]),
        (["Summe 12,03", "Restgeld EUR 0,26"], ["TOTAL", "CHANGE"]),
        (["Summe 12,03", "MwSt Netto Brutto", "A 10% 0,18 1,81 1,99"], ["TOTAL", "TAX", "TAX"]),
        (["Summe 12,03", "D: nicht steuerbar 0,25"], ["TOTAL", "TAX"]),
        (["Summe 12,03", "Ihre Ersparnis: 1,93 EUR"], ["TOTAL", "OTHER"]),
        (["SPAR Markt", "Steuernummer 12345", "Summe 12,03"], ["MERCHANT", "HEADER", "TOTAL"]),
        (["Bäckerei Winkler GmbH", "Lindengasse 16", "4040 Linz", "Tel.: 0732/662739", "Cappuccino 4,30"],
         ["MERCHANT", "HEADER", "HEADER", "HEADER", "ITEM"]),
        (["Lindengasse 16", "SPAR Markt", "20.10.2026 14:33", "Cappuccino 4,30", "Danke"],
         ["HEADER", "MERCHANT", "META", "ITEM", "OTHER"]),
        (["Cappuccino 4,30", "Danke für Ihren Einkauf"], ["ITEM", "OTHER"]),
        (["Cappuccino 4,30", "Tel.: 0732/662739"], ["ITEM", "HEADER"]),
        (["Cappuccino 4,30", "Summe 4,30", "Registrierkassensicherheitsverordnung"], ["ITEM", "TOTAL", "OTHER"]),
        (["Cappuccino 4,30", "Summe 4,30", "gegen Vorlage des Kassenbons"], ["ITEM", "TOTAL", "OTHER"]),
        (["Cappuccino 4,30", "Summe 4,30", "www.lidl.at/Service"], ["ITEM", "TOTAL", "OTHER"]),
        (["Cappuccino 4,30", "Summe 4,30", "https://rksv.spar.at/kKR1ZL9eqkU"], ["ITEM", "TOTAL", "OTHER"]),
        (["Summe 6,46", "Karte 6,46", "*** Kundenbeleg ***", "Debit Mastercard", "20.10.2026 11:59:03",
          "Betrag EUR: 6,46", "Verarbeitung OK", "MWST% MWST Netto Brutto"],
         ["TOTAL", "PAYMENT", "PAYMENT", "PAYMENT", "PAYMENT", "PAYMENT", "PAYMENT", "TAX"]),
        (["Summe 6,46", "*** Kundenbeleg ***", "Debit Mastercard", "MWST% MWST Netto Brutto"],
         ["TOTAL", "PAYMENT", "PAYMENT", "TAX"]),
        (["Cappuccino 4,30", "0.067 kg × 15.90 EUR/kg", "Wurst 1,07", "2× 3.69", "Semmel 7,38",
          "KRUSTENBROT SCHOPFBR", "2 X 2,39 4,78 A", "Summe 12,03"],
         ["ITEM", "ITEM_INFO", "ITEM", "ITEM_INFO", "ITEM", "ITEM_INFO", "ITEM", "TOTAL"]),
        (["Cappuccino 4,30", "Summe 4,30", "Zahlweg: BAR", "Kassen-ID: TT-0-1"],
         ["ITEM", "TOTAL", "PAYMENT", "META"]),
        (["Cappuccino 4,30", "Vielen Dank für Ihren Einkauf!"], ["ITEM", "OTHER"]),
        (["Cappuccino 4,30", "Summe 4,30", "Belegdatum entspricht Lieferdatum"], ["ITEM", "TOTAL", "OTHER"]),
    ],
)
def test_label_receipt_lines_uses_total_zone(ocr_lines, expected_labels):
    assert label_receipt_lines(ocr_lines) == expected_labels


def test_whole_word_bar_matches_only_standalone_word():
    assert re.search(whole_word_payment_pattern, "bar 20,00")
    assert not re.search(whole_word_payment_pattern, "d: nicht steuerbar 0,25")