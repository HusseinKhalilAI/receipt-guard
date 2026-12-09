from engine.rksv import RksvRecord, RksvLayerResult
from engine.extractor import ReceiptField
from datetime import datetime, timedelta,date
from decimal import Decimal
from dataclasses import dataclass
from collections import Counter
import re
from engine.extractor import extract_payment_method
from engine.rule_parser import extract_amount


@dataclass
class CheckResult:
    match_name: str
    status: str
    ocr_value: Decimal | date | datetime | str | list[Decimal] | None
    rksv_value: Decimal | date | datetime | str | list[Decimal] | None
    


def match_total(receipt_field:ReceiptField, rksv_record:RksvRecord) -> CheckResult:
    
    ocr_total = receipt_field.total
    rksv_total = sum([rksv_record.amount_normal,rksv_record.amount_reduced_1,
                      rksv_record.amount_reduced_2,rksv_record.amount_special,rksv_record.amount_zero])

    if ocr_total is not None:

        if ocr_total == rksv_total:
            return CheckResult(match_name="total", status="match", ocr_value=ocr_total, rksv_value=rksv_total)
        else:
            return CheckResult(match_name="total", status="mismatch", ocr_value=ocr_total, rksv_value=rksv_total)
        
    else: 
        return CheckResult(match_name="total", status="cannot_verify", ocr_value=ocr_total, rksv_value=rksv_total)

    

def match_vat(receipt_field: ReceiptField, rksv_record: RksvRecord) -> CheckResult:
    ocr_gross_amounts = sorted(vat_row.gross for vat_row in receipt_field.vat if vat_row.gross is not None and vat_row.gross != 0)
    rksv_amounts = sorted(
        amount
        for amount in (
            rksv_record.amount_normal,
            rksv_record.amount_reduced_1,
            rksv_record.amount_reduced_2,
            rksv_record.amount_zero,
            rksv_record.amount_special,
        )
        if amount != 0
    )

    if not ocr_gross_amounts:
        return CheckResult(match_name="vat", status="cannot_verify", ocr_value=ocr_gross_amounts, rksv_value=rksv_amounts)

    ocr_counts = Counter(ocr_gross_amounts)
    rksv_counts = Counter(rksv_amounts)

    if ocr_counts == rksv_counts:
        return CheckResult(match_name="vat", status="match", ocr_value=ocr_gross_amounts, rksv_value=rksv_amounts)
    if any(ocr_counts[amount] > rksv_counts[amount] for amount in ocr_counts):
        return CheckResult(match_name="vat", status="mismatch", ocr_value=ocr_gross_amounts, rksv_value=rksv_amounts)
    return CheckResult(match_name="vat", status="cannot_verify", ocr_value=ocr_gross_amounts, rksv_value=rksv_amounts)


allowed_time_margin = timedelta(minutes=2)


def match_datetime(receipt_field: ReceiptField, rksv_record: RksvRecord) -> CheckResult:
    rksv_datetime = rksv_record.issued_at
    ocr_date = receipt_field.register_date
    ocr_time = receipt_field.register_time

    if ocr_date is None:
        return CheckResult(match_name="datetime", status="cannot_verify", ocr_value=None, rksv_value=rksv_datetime)

    if ocr_time is None:
        if ocr_date == rksv_datetime.date():
            return CheckResult(match_name="datetime", status="match", ocr_value=ocr_date, rksv_value=rksv_datetime.date())
        return CheckResult(match_name="datetime", status="mismatch", ocr_value=ocr_date, rksv_value=rksv_datetime.date())

    ocr_datetime = datetime.combine(ocr_date, ocr_time)
    if abs(ocr_datetime - rksv_datetime) <= allowed_time_margin:
        return CheckResult(match_name="datetime", status="match", ocr_value=ocr_datetime, rksv_value=rksv_datetime)
    return CheckResult(match_name="datetime", status="mismatch", ocr_value=ocr_datetime, rksv_value=rksv_datetime)


def match_receipt_number(lines: list[str], labels: list[str], rksv_record: RksvRecord) -> CheckResult:
    receipt_number = rksv_record.receipt_number.strip()
    if not receipt_number:
        return CheckResult(match_name="receipt_number", status="cannot_verify", ocr_value=None, rksv_value=receipt_number)

    receipt_number_pattern = rf"(?<!\d){re.escape(receipt_number)}(?!\d)"
    for line, label in zip(lines, labels):
        if label == "META" and re.search(receipt_number_pattern, line):
            return CheckResult(match_name="receipt_number", status="match", ocr_value=line, rksv_value=receipt_number)

    return CheckResult(match_name="receipt_number", status="cannot_verify", ocr_value=None, rksv_value=receipt_number)
            

check_names = ("total", "vat", "datetime", "receipt_number")


def run_consistency_checks(lines: list[str], labels: list[str], receipt_field: ReceiptField, rksv_result: RksvLayerResult) -> list[CheckResult]:
    if rksv_result.status != "valid":
        return [
            CheckResult(match_name=check_name, status="cannot_verify", ocr_value=None, rksv_value=None)
            for check_name in check_names
        ]

    rksv_record = rksv_result.record
    return [
        match_total(receipt_field, rksv_record),
        match_vat(receipt_field, rksv_record),
        match_datetime(receipt_field, rksv_record),
        match_receipt_number(lines, labels, rksv_record),
    ]


def find_first_amount(lines: list[str], labels: list[str], wanted_label: str, line_condition) -> Decimal | None:
    for line, label in zip(lines, labels):
        if label == wanted_label and line_condition(line):
            line_amount = extract_amount(line)
            if line_amount is not None:
                return line_amount
    return None


def match_vat_sum(receipt_field: ReceiptField) -> CheckResult:
    vat_gross_amounts = [vat_row.gross for vat_row in receipt_field.vat]
    if receipt_field.total is None or not vat_gross_amounts or None in vat_gross_amounts:
        return CheckResult(match_name="vat_sum", status="cannot_verify", ocr_value=None, rksv_value=receipt_field.total)
    vat_gross_sum = sum(vat_gross_amounts)
    if vat_gross_sum == receipt_field.total:
        return CheckResult(match_name="vat_sum", status="match", ocr_value=vat_gross_sum, rksv_value=receipt_field.total)
    return CheckResult(match_name="vat_sum", status="mismatch", ocr_value=vat_gross_sum, rksv_value=receipt_field.total)


def match_slip_total(lines: list[str], labels: list[str], receipt_field: ReceiptField) -> CheckResult:
    slip_amount_keywords = ("betrag", "total-eft")
    slip_amount = find_first_amount(lines, labels, "PAYMENT", lambda line: any(slip_keyword in line.lower() for slip_keyword in slip_amount_keywords))
    if receipt_field.total is None or slip_amount is None:
        return CheckResult(match_name="slip_total", status="cannot_verify", ocr_value=slip_amount, rksv_value=receipt_field.total)
    if slip_amount == receipt_field.total:
        return CheckResult(match_name="slip_total", status="match", ocr_value=slip_amount, rksv_value=receipt_field.total)
    return CheckResult(match_name="slip_total", status="mismatch", ocr_value=slip_amount, rksv_value=receipt_field.total)


def match_cash_change(lines: list[str], labels: list[str], receipt_field: ReceiptField) -> CheckResult:
    cash_given = find_first_amount(lines, labels, "PAYMENT", lambda line: extract_payment_method(line) == "Cash")
    change_amount = find_first_amount(lines, labels, "CHANGE", lambda line: True)
    if receipt_field.total is None or cash_given is None or change_amount is None:
        return CheckResult(match_name="cash_change", status="cannot_verify", ocr_value=None, rksv_value=receipt_field.total)
    paid_amount = cash_given - abs(change_amount)
    if paid_amount == receipt_field.total:
        return CheckResult(match_name="cash_change", status="match", ocr_value=paid_amount, rksv_value=receipt_field.total)
    return CheckResult(match_name="cash_change", status="mismatch", ocr_value=paid_amount, rksv_value=receipt_field.total)


@dataclass
class ConsistencyResult:
    status: str
    source: str
    checks: list[CheckResult]
    rksv_flags: list[str]


def decide_from_checks(check_results: list[CheckResult]) -> str:
    check_statuses = {check_result.status for check_result in check_results}
    if "mismatch" in check_statuses:
        return "flagged"
    if "match" in check_statuses:
        return "consistent"
    return "cannot_verify"


def evaluate_consistency(lines: list[str], labels: list[str], receipt_field: ReceiptField, rksv_result: RksvLayerResult) -> ConsistencyResult:
    rksv_checks = run_consistency_checks(lines, labels, receipt_field, rksv_result)
    rksv_decision = decide_from_checks(rksv_checks)
    if rksv_decision != "cannot_verify":
        return ConsistencyResult(status=rksv_decision, source="rksv", checks=rksv_checks, rksv_flags=rksv_result.flags)

    internal_checks = [
        match_vat_sum(receipt_field),
        match_slip_total(lines, labels, receipt_field),
        match_cash_change(lines, labels, receipt_field),
    ]
    internal_decision = decide_from_checks(internal_checks)
    decision_source = "internal" if internal_decision != "cannot_verify" else "none"
    return ConsistencyResult(status=internal_decision, source=decision_source, checks=rksv_checks + internal_checks, rksv_flags=rksv_result.flags)