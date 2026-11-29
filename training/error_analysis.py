import pandas as pd
from sklearn.metrics import accuracy_score, f1_score
from engine.rule_parser import label_receipt_lines, valid_labels


def score_per_shop(sheet_with_predictions: pd.DataFrame) -> pd.DataFrame:
    shop_rows = []

    for shop_name, shop_sheet in sheet_with_predictions.groupby("shop"):
        true_labels = shop_sheet["label"]
        predicted_labels = shop_sheet["predicted_label"]
        labels_in_shop = [label for label in valid_labels if label in set(true_labels)]

        shop_rows.append({
            "shop": shop_name,
            "receipts": shop_sheet["receipt_id"].nunique(),
            "lines": len(shop_sheet),
            "accuracy": accuracy_score(true_labels, predicted_labels),
            "macro_f1": f1_score(true_labels, predicted_labels, labels=labels_in_shop, average="macro", zero_division=0),
        })

    return pd.DataFrame(shop_rows).sort_values("macro_f1")


detail_columns = ["receipt_id", "row_index", "text", "label", "predicted_label"]


def show_false_predictions(sheet_with_predictions: pd.DataFrame, label: str):
    is_false_prediction = (sheet_with_predictions["predicted_label"] == label) & (sheet_with_predictions["label"] != label)
    false_rows = sheet_with_predictions.loc[is_false_prediction, detail_columns]

    print(f"\n== predicted {label}, truly something else: {len(false_rows)} lines ==")
    print(false_rows["label"].value_counts().to_string())
    print(false_rows.to_string(index=False))


def show_missed_lines(sheet_with_predictions: pd.DataFrame, label: str):
    is_missed = (sheet_with_predictions["predicted_label"] != label) & (sheet_with_predictions["label"] == label)
    missed_rows = sheet_with_predictions.loc[is_missed, detail_columns]

    print(f"\n== truly {label}, predicted something else: {len(missed_rows)} lines ==")
    print(missed_rows["predicted_label"].value_counts().to_string())
    print(missed_rows.to_string(index=False))


def show_label_errors(sheet_with_predictions: pd.DataFrame, label: str):
    show_false_predictions(sheet_with_predictions, label)
    show_missed_lines(sheet_with_predictions, label)


def show_receipts(sheet_with_predictions: pd.DataFrame, receipt_ids: list[str]):
    for receipt_id in receipt_ids:
        receipt_rows = sheet_with_predictions.loc[
            sheet_with_predictions["receipt_id"] == receipt_id,
            ["row_index", "text", "label", "predicted_label"],
        ].sort_values("row_index")
        print(f"\n===== {receipt_id} =====")
        print(receipt_rows.to_string(index=False))