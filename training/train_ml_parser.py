import joblib
import pandas as pd
from engine.ml_parser import compute_line_features, feature_columns, line_parser_model_path
from evaluate_ml_parser import build_ml_parser
from data_preperation import clean_sheet, receipt_guard_folder



def build_training_table(sheet: pd.DataFrame) -> pd.DataFrame:
    receipt_tables = []
    for receipt_id, receipt_rows in sheet.sort_values(["receipt_id", "row_index"]).groupby("receipt_id"):
        receipt_features = compute_line_features(list(receipt_rows["text"]))
        receipt_features["label"] = list(receipt_rows["label"])
        receipt_tables.append(receipt_features)
    return pd.concat(receipt_tables, ignore_index=True)


if __name__ == "__main__":
    syn_data = pd.read_csv(receipt_guard_folder / "ReceiptsData" / "synthetic_receipts.csv", sep=";")
    training_table = pd.concat([build_training_table(clean_sheet),build_training_table(syn_data)],ignore_index=True)
    line_parser = build_ml_parser("zones")
    line_parser.fit(training_table[feature_columns], training_table["label"])

    line_parser_model_path.parent.mkdir(exist_ok=True)
    joblib.dump(line_parser, line_parser_model_path)
    print(f"trained on {len(training_table)} lines, saved to {line_parser_model_path}")
