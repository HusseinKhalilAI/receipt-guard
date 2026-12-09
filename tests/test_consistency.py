from datetime import date, datetime, time
from decimal import Decimal
from types import SimpleNamespace

from engine.consistency_check import (
    match_datetime,
    match_receipt_number,
    match_total,
    match_vat,
    run_consistency_checks,
)
from engine.extractor import VAT, ReceiptField


def make_rksv_record(
    amount_normal="0",
    amount_reduced_1="0",
    amount_reduced_2="0",
    amount_zero="0",
    amount_special="0",
    issued_at=datetime(2026, 10, 20, 14, 33, 40),
    receipt_number="115",
):
    return SimpleNamespace(
        amount_normal=Decimal(amount_normal),
        amount_reduced_1=Decimal(amount_reduced_1),
        amount_reduced_2=Decimal(amount_reduced_2),
        amount_zero=Decimal(amount_zero),
        amount_special=Decimal(amount_special),
        issued_at=issued_at,
        receipt_number=receipt_number,
    )


def test_total_matches_sum_of_rksv_amounts():
    receipt_field = ReceiptField(total=Decimal("15.49"))
    rksv_record = make_rksv_record(amount_normal="10.00", amount_reduced_1="5.49")
    assert match_total(receipt_field, rksv_record).status == "match"


def test_total_mismatch_when_printed_total_differs():
    receipt_field = ReceiptField(total=Decimal("99.99"))
    rksv_record = make_rksv_record(amount_normal="89.99")
    assert match_total(receipt_field, rksv_record).status == "mismatch"


def test_total_cannot_verify_without_ocr_total():
    rksv_record = make_rksv_record(amount_normal="89.99")
    assert match_total(ReceiptField(), rksv_record).status == "cannot_verify"


def test_vat_matches_regardless_of_rksv_slot():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("4.9"), gross=Decimal("3.20"))])
    rksv_record = make_rksv_record(amount_zero="3.20")
    assert match_vat(receipt_field, rksv_record).status == "match"


def test_vat_matches_in_any_order():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("10"), gross=Decimal("5.49")), VAT(rate=Decimal("20"), gross=Decimal("10.00"))])
    rksv_record = make_rksv_record(amount_normal="10.00", amount_reduced_1="5.49")
    assert match_vat(receipt_field, rksv_record).status == "match"


def test_vat_mismatch_when_printed_amount_not_in_rksv():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("20"), gross=Decimal("8.20"))])
    rksv_record = make_rksv_record(amount_normal="3.20")
    assert match_vat(receipt_field, rksv_record).status == "mismatch"


def test_vat_mismatch_when_printed_amount_appears_more_often():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("20"), gross=Decimal("4.60")), VAT(rate=Decimal("10"), gross=Decimal("4.60"))])
    rksv_record = make_rksv_record(amount_normal="4.60")
    assert match_vat(receipt_field, rksv_record).status == "mismatch"


def test_vat_cannot_verify_when_ocr_missed_a_rate():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("20"), gross=Decimal("10.00"))])
    rksv_record = make_rksv_record(amount_normal="10.00", amount_reduced_1="5.49")
    assert match_vat(receipt_field, rksv_record).status == "cannot_verify"


def test_vat_cannot_verify_without_ocr_gross():
    receipt_field = ReceiptField(vat=[VAT(rate=Decimal("20"))])
    rksv_record = make_rksv_record(amount_normal="10.00")
    assert match_vat(receipt_field, rksv_record).status == "cannot_verify"


def test_datetime_matches_within_margin():
    receipt_field = ReceiptField(register_date=date(2026, 10, 20), register_time=time(14, 33))
    assert match_datetime(receipt_field, make_rksv_record()).status == "match"


def test_datetime_mismatch_outside_margin():
    receipt_field = ReceiptField(register_date=date(2026, 10, 20), register_time=time(14, 40))
    assert match_datetime(receipt_field, make_rksv_record()).status == "mismatch"


def test_datetime_date_only_matches_same_day():
    receipt_field = ReceiptField(register_date=date(2026, 10, 20))
    assert match_datetime(receipt_field, make_rksv_record()).status == "match"


def test_datetime_date_only_mismatch_other_day():
    receipt_field = ReceiptField(register_date=date(2026, 10, 21))
    assert match_datetime(receipt_field, make_rksv_record()).status == "mismatch"


def test_datetime_cannot_verify_without_date():
    receipt_field = ReceiptField(register_time=time(14, 33))
    assert match_datetime(receipt_field, make_rksv_record()).status == "cannot_verify"


def test_receipt_number_matches_in_meta_line():
    lines = ["DEICHMANN", "Datum:30.10.2026 Zeit:17:12:36 Bon:  115"]
    labels = ["MERCHANT", "META"]
    result = match_receipt_number(lines, labels, make_rksv_record(receipt_number="115"))
    assert result.status == "match"
    assert result.ocr_value == lines[1]


def test_receipt_number_no_match_inside_longer_number():
    lines = ["Bon: 11532"]
    labels = ["META"]
    assert match_receipt_number(lines, labels, make_rksv_record(receipt_number="115")).status == "cannot_verify"


def test_receipt_number_ignores_non_meta_lines():
    lines = ["Artikel 115 2,49"]
    labels = ["ITEM"]
    assert match_receipt_number(lines, labels, make_rksv_record(receipt_number="115")).status == "cannot_verify"


def test_receipt_number_with_special_characters():
    lines = ["Beleg-Nr. 486/008/00002"]
    labels = ["META"]
    assert match_receipt_number(lines, labels, make_rksv_record(receipt_number="486/008/00002")).status == "match"


def test_receipt_number_cannot_verify_when_empty():
    lines = ["Bon: 115"]
    labels = ["META"]
    assert match_receipt_number(lines, labels, make_rksv_record(receipt_number="")).status == "cannot_verify"


def test_run_checks_without_rksv_returns_all_cannot_verify():
    rksv_result = SimpleNamespace(status="not_available", record=None)
    results = run_consistency_checks([], [], ReceiptField(), rksv_result)
    assert [result.match_name for result in results] == ["total", "vat", "datetime", "receipt_number"]
    assert all(result.status == "cannot_verify" for result in results)


def test_run_checks_with_rksv_runs_all_four():
    receipt_field = ReceiptField(total=Decimal("89.99"), register_date=date(2026, 10, 20), register_time=time(14, 33))
    rksv_result = SimpleNamespace(status="valid", record=make_rksv_record(amount_normal="89.99"))
    results = run_consistency_checks(["Bon: 115"], ["META"], receipt_field, rksv_result)
    assert [result.match_name for result in results] == ["total", "vat", "datetime", "receipt_number"]
    assert results[0].status == "match"
    assert results[3].status == "match"