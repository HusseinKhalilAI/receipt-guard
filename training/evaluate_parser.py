from data_preperation import load_labeled_sheet,labeled_sheet
from engine.rule_parser import label_receipt_lines, valid_labels
import pandas as pd 
from sklearn.metrics import classification_report
from datetime import date
from pathlib import Path


final_sheet = load_labeled_sheet(labeled_sheet)


def add_predicted_labels(sheet: pd.DataFrame):

    sorted_sheet = sheet.sort_values(["receipt_id","row_index"])
    grouped_sheet = sorted_sheet.groupby("receipt_id")

    final_predicted_labels = []

    for receipt_id,receipt_row in grouped_sheet:
        texts = list(receipt_row["text"])
        per_receipt_labels = label_receipt_lines(texts)
        final_predicted_labels.extend(per_receipt_labels)

    sorted_sheet["predicted_label"] = final_predicted_labels

    return sorted_sheet

    

def evaluate_parser(parser_labeled_sheet: pd.DataFrame):

    true_labels = parser_labeled_sheet["label"]
    predicted_labels = parser_labeled_sheet["predicted_label"]

    scores = classification_report(true_labels,predicted_labels,labels=valid_labels,zero_division=0,output_dict=True)

    return scores




results_folder = Path(__file__).resolve().parents[1] / "results"


def save_scores(scores: pd.DataFrame, step_name: str):
    results_folder.mkdir(exist_ok=True)

    scores.to_csv(results_folder / f"{step_name}.csv")

    history_row = {
        "date": date.today().isoformat(),
        "step": step_name,
        "accuracy": scores.loc["accuracy", "f1-score"],
        "macro_f1": scores.loc["macro avg", "f1-score"],
    }
    history_row.update({f"f1_{label}": scores.loc[label, "f1-score"] for label in valid_labels})

    history_path = results_folder / "history.csv"
    pd.DataFrame([history_row]).to_csv(history_path, mode="a", header=not history_path.exists(), index=False)






sheet_with_predictions = add_predicted_labels(final_sheet)
scores = pd.DataFrame(evaluate_parser(sheet_with_predictions)).T
print(scores)
save_scores(scores, "step13_cleanup_payment_meta_thanks")















############################################## praser_errors_lookup  ###############################################################################################


# print(sheet_with_predictions.loc[(sheet_with_predictions["predicted_label"] == "HEADER")&(sheet_with_predictions["label"] != "HEADER"),
#                                 ["receipt_id", "row_index", "text","label"]].value_counts()
#     )



# print(sheet_with_predictions.loc[(sheet_with_predictions["predicted_label"] != "HEADER")&(sheet_with_predictions["label"] == "HEADER"),
#                                 ["text","label","predicted_label"]]
#     )



# slip_receipt_ids = ["IMG_5260", "IMG_5329"]

# for slip_receipt_id in slip_receipt_ids:
#     receipt_rows = sheet_with_predictions.loc[
#         sheet_with_predictions["receipt_id"] == slip_receipt_id,
#         ["row_index", "text", "label", "predicted_label"],
#     ].sort_values("row_index")
#     print(f"\n===== {slip_receipt_id} =====")
#     print(receipt_rows.to_string(index=False))




# false_other = (sheet_with_predictions["predicted_label"] == "OTHER") & (sheet_with_predictions["label"] != "OTHER")
# missed_other = (sheet_with_predictions["predicted_label"] != "OTHER") & (sheet_with_predictions["label"] == "OTHER")

# print("\n== predicted OTHER, truly something else ==")
# print(sheet_with_predictions.loc[false_other, "label"].value_counts().to_string())
# print(sheet_with_predictions.loc[false_other, ["receipt_id", "row_index", "text", "label"]].to_string(index=False))

# print("\n== truly OTHER, predicted something else ==")
# print(sheet_with_predictions.loc[missed_other, "predicted_label"].value_counts().to_string())
# print(sheet_with_predictions.loc[missed_other, ["receipt_id", "row_index", "text", "predicted_label"]].to_string(index=False))




















# from decimal import Decimal

# from engine.rule_parser import extract_amount


# def check_amount_extraction(sheet: pd.DataFrame) -> pd.DataFrame:
#     checked_sheet = sheet.copy()
#     checked_sheet["extracted_amount"] = checked_sheet["text"].astype(str).map(extract_amount)

#     has_labeled_amount = checked_sheet["amount"].notna()
#     checked_sheet["labeled_amount"] = None
#     checked_sheet.loc[has_labeled_amount, "labeled_amount"] = (
#         checked_sheet.loc[has_labeled_amount, "amount"].astype(str).str.replace(",", ".").map(Decimal)
#     )

#     is_correct = has_labeled_amount & (checked_sheet["extracted_amount"] == checked_sheet["labeled_amount"])
#     is_miss = has_labeled_amount & ~is_correct
#     is_extra = ~has_labeled_amount & checked_sheet["extracted_amount"].notna()

#     print(f"labeled amounts: {has_labeled_amount.sum()}")
#     print(f"correct: {is_correct.sum()}")
#     print(f"misses: {is_miss.sum()}")
#     print(f"extra (no labeled amount, extractor found one): {is_extra.sum()}")

#     print("\n== extras by label ==")
#     print(checked_sheet.loc[is_extra, "label"].value_counts().to_string())

#     print("\n== misses ==")
#     miss_columns = ["receipt_id", "row_index", "label", "text", "amount", "extracted_amount"]
#     print(checked_sheet.loc[is_miss, miss_columns].to_string(index=False))

#     return checked_sheet



# checked_sheet = check_amount_extraction(final_sheet)
# is_meta_extra = (
#     (checked_sheet["label"] == "META")
#     & checked_sheet["amount"].isna()
#     & checked_sheet["extracted_amount"].notna()
# )
# print(checked_sheet.loc[is_meta_extra, ["receipt_id", "row_index", "text", "extracted_amount"]].to_string(index=False)


# import re

# old_amount_pattern = r"(-?)(\d+[.,]\d{2})(-?)(?![.,]?\d)"

# is_item_info = checked_sheet["label"] == "ITEM_INFO"
# found_by_old_pattern = checked_sheet["text"].astype(str).map(lambda line: bool(re.findall(old_amount_pattern, line)))
# lost_by_lookbehind = is_item_info & found_by_old_pattern & checked_sheet["extracted_amount"].isna()

# print(checked_sheet.loc[lost_by_lookbehind, ["receipt_id", "row_index", "text"]].to_string(index=False))