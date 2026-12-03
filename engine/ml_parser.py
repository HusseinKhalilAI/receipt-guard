import functools
from pathlib import Path

import joblib
import pandas as pd

from engine.rule_parser import (
    card_slip_end_keywords,
    card_slip_start_keywords,
    extract_amount,
    find_num_amounts,
    keywords_for_subtotal,
    keywords_for_tax,
    keywords_for_total,
)

line_parser_model_path = Path(__file__).resolve().parents[1] / "models" / "line_parser_synthetic.joblib"

zone_feature_columns = [
    "amount_seen_before",
    "total_seen_before",
    "in_card_slip",
    "is_first_line",
    "previous_has_amount",
    "next_has_amount",
]

feature_columns = ["text", "relative_position", "has_amount", "amount_count", "is_negative"] + zone_feature_columns


def compute_line_features(ocr_lines: list[str]) -> pd.DataFrame:
    amounts = [extract_amount(line) for line in ocr_lines]
    has_amounts = [int(amount is not None) for amount in amounts]

    feature_rows = []
    amount_seen = False
    total_seen = False
    in_slip = False

    for line_position, line in enumerate(ocr_lines):
        lowered_line = line.lower()

        if in_slip and any(tax_keyword in lowered_line for tax_keyword in keywords_for_tax):
            in_slip = False

        feature_rows.append({
            "text": line,
            "relative_position": line_position / len(ocr_lines),
            "has_amount": has_amounts[line_position],
            "amount_count": find_num_amounts(lowered_line),
            "is_negative": int(amounts[line_position] is not None and amounts[line_position] < 0),
            "amount_seen_before": int(amount_seen),
            "total_seen_before": int(total_seen),
            "in_card_slip": int(in_slip),
            "is_first_line": int(line_position == 0),
            "previous_has_amount": has_amounts[line_position - 1] if line_position > 0 else 0,
            "next_has_amount": has_amounts[line_position + 1] if line_position + 1 < len(ocr_lines) else 0,
        })

        is_total_line = (
            any(total_keyword in lowered_line for total_keyword in keywords_for_total)
            and not any(subtotal_keyword in lowered_line for subtotal_keyword in keywords_for_subtotal)
        )
        if has_amounts[line_position]:
            amount_seen = True
        if has_amounts[line_position] and is_total_line:
            total_seen = True
        if total_seen and any(start_keyword in lowered_line for start_keyword in card_slip_start_keywords):
            in_slip = True
        elif in_slip and any(end_keyword in lowered_line for end_keyword in card_slip_end_keywords):
            in_slip = False

    return pd.DataFrame(feature_rows, columns=feature_columns)


@functools.lru_cache
def load_line_parser():
    return joblib.load(line_parser_model_path)


def label_receipt_lines_ml(ocr_lines: list[str]) -> list[str]:
    if not ocr_lines:
        return []
    line_features = compute_line_features(ocr_lines)
    return list(load_line_parser().predict(line_features))