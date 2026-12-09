import pandas as pd
from data_preperation import clean_sheet, split_group_leaveoneout, receipt_guard_folder
from train_ml_parser import build_training_table
from evaluate_ml_parser import build_ml_parser
from engine.ml_parser import compute_line_features, feature_columns, label_receipt_lines_ml
from engine.extractor import receipt_fields_extractor
from decimal import Decimal

compared_fields = ("merchant", "total", "subtotal", "register_date", "register_time", "payment_method", "vat_id")


def predict_labels_out_of_fold(sorted_sheet: pd.DataFrame, synthetic_table: pd.DataFrame) -> dict[str, list[str]]:
    out_of_fold_labels = {}
    for held_out_shop, train_positions, test_positions in split_group_leaveoneout(sorted_sheet):
        training_table = pd.concat([build_training_table(sorted_sheet.iloc[train_positions]), synthetic_table], ignore_index=True)
        line_parser = build_ml_parser("zones")
        line_parser.fit(training_table[feature_columns], training_table["label"])
        for receipt_id, receipt_rows in sorted_sheet.iloc[test_positions].groupby("receipt_id"):
            receipt_features = compute_line_features(list(receipt_rows["text"]))
            out_of_fold_labels[receipt_id] = list(line_parser.predict(receipt_features[feature_columns]))
    return out_of_fold_labels


def predict_labels_production(sorted_sheet: pd.DataFrame) -> dict[str, list[str]]:
    return {
        receipt_id: label_receipt_lines_ml(list(receipt_rows["text"]))
        for receipt_id, receipt_rows in sorted_sheet.groupby("receipt_id")
    }


money_fields = ("total", "subtotal", "items", "discounts", "deposits")


def parse_sheet_amount(amount_cell) -> Decimal | None:
    if pd.isna(amount_cell) or str(amount_cell).strip() == "":
        return None
    return Decimal(str(amount_cell).strip().replace(",", "."))


def build_sheet_reference(receipt_rows: pd.DataFrame) -> dict:
    def amounts_for(label: str) -> list[Decimal | None]:
        return [parse_sheet_amount(amount_cell) for amount_cell in receipt_rows.loc[receipt_rows["label"] == label, "amount"]]

    total_amounts = [amount for amount in amounts_for("TOTAL") if amount is not None]
    subtotal_amounts = [amount for amount in amounts_for("SUBTOTAL") if amount is not None]
    return {
        "total": total_amounts[0] if total_amounts else None,
        "subtotal": subtotal_amounts[0] if subtotal_amounts else None,
        "items": amounts_for("ITEM"),
        "discounts": [amount for amount in amounts_for("DISCOUNT") if amount is not None],
        "deposits": [amount for amount in amounts_for("DEPOSIT") if amount is not None],
    }


def extracted_money_values(fields) -> dict:
    return {
        "total": fields.total,
        "subtotal": fields.subtotal,
        "items": [item.amount for item in fields.items],
        "discounts": list(fields.discounts),
        "deposits": list(fields.deposits),
    }


def score_money_fields(extractor_results: pd.DataFrame, run_name: str):
    money_scores = {}
    for field_name in money_fields:
        sheet_values = [reference[field_name] for reference in extractor_results["sheet_reference"]]
        true_values = [extracted_money_values(fields)[field_name] for fields in extractor_results["fields_true"]]
        predicted_values = [extracted_money_values(fields)[field_name] for fields in extractor_results["fields_predicted"]]
        money_scores[field_name] = {
            "true_labels": sum(true_value == sheet_value for true_value, sheet_value in zip(true_values, sheet_values)) / len(sheet_values),
            "predicted_labels": sum(predicted_value == sheet_value for predicted_value, sheet_value in zip(predicted_values, sheet_values)) / len(sheet_values),
        }
    print(f"\n===== {run_name}: money fields vs sheet (share of receipts exactly right) =====")
    print(pd.DataFrame(money_scores).T.round(3).to_string())


def evaluate_extractor(sorted_sheet: pd.DataFrame, predicted_labels_by_receipt: dict[str, list[str]]) -> pd.DataFrame:
    results = {
        "receipt_id": [],
        "shop": [],
        "fields_true": [],
        "fields_predicted": [],
        "sheet_reference": [],
    }

    for receipt_id, receipt_rows in sorted_sheet.groupby("receipt_id"):
        lines = list(receipt_rows["text"])
        results["receipt_id"].append(receipt_id)
        results["shop"].append(receipt_rows["shop"].iloc[0])
        results["fields_true"].append(receipt_fields_extractor(lines, list(receipt_rows["label"])))
        results["fields_predicted"].append(receipt_fields_extractor(lines, predicted_labels_by_receipt[receipt_id]))
        results["sheet_reference"].append(build_sheet_reference(receipt_rows))

    extractor_results = pd.DataFrame.from_dict(results)
    for field_name in compared_fields:
        extractor_results[f"{field_name}_true"] = [getattr(fields, field_name) for fields in extractor_results["fields_true"]]
        extractor_results[f"{field_name}_predicted"] = [getattr(fields, field_name) for fields in extractor_results["fields_predicted"]]
    return extractor_results


def report_extractor_results(extractor_results: pd.DataFrame, run_name: str):
    flat_columns = [column for column in extractor_results.columns if column not in ("fields_true", "fields_predicted")]
    print(f"\n===== {run_name}: per receipt =====")
    print(extractor_results[flat_columns].to_string())

    field_summary = pd.DataFrame({
        field_name: {
            "coverage_true": extractor_results[f"{field_name}_true"].notna().sum(),
            "coverage_predicted": extractor_results[f"{field_name}_predicted"].notna().sum(),
            "agreement": (extractor_results[f"{field_name}_true"] == extractor_results[f"{field_name}_predicted"]).sum(),
        }
        for field_name in compared_fields
    }).T
    print(f"\n===== {run_name}: summary =====")
    print(field_summary.to_string())



if __name__ == "__main__":
    pd.set_option("display.width", 250)
    pd.set_option("display.max_colwidth", 30)

    sorted_dev_sheet = clean_sheet.sort_values(["receipt_id", "row_index"])
    synthetic_table = build_training_table(pd.read_csv(receipt_guard_folder / "ReceiptsData" / "synthetic_receipts.csv", sep=";"))
    dev_results = evaluate_extractor(sorted_dev_sheet, predict_labels_out_of_fold(sorted_dev_sheet, synthetic_table))
    report_extractor_results(dev_results, "dev (out-of-fold labels)")
    score_money_fields(dev_results, "dev (out-of-fold labels)")
    test_sheet = pd.read_csv(receipt_guard_folder / "ReceiptsData" / "test_labeling_sheet_labeled.csv", sep=";")
    sorted_test_sheet = test_sheet.sort_values(["receipt_id", "row_index"])
    test_results = evaluate_extractor(sorted_test_sheet, predict_labels_production(sorted_test_sheet))
    report_extractor_results(test_results, "test (production model)")
    score_money_fields(test_results, "test (production model)")





