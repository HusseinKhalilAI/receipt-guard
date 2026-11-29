from data_preperation import load_labeled_sheet,labeled_sheet
from engine.rule_parser import label_receipt_lines, valid_labels
import pandas as pd 
from sklearn.metrics import classification_report,accuracy_score, f1_score
from datetime import date
from pathlib import Path


final_sheet = load_labeled_sheet(labeled_sheet)


def add_predicted_labels(sheet: pd.DataFrame,label_column_name:str = "predicted_label"):

    sorted_sheet = sheet.sort_values(["receipt_id","row_index"])
    grouped_sheet = sorted_sheet.groupby("receipt_id")

    final_predicted_labels = []

    for receipt_id,receipt_row in grouped_sheet:
        texts = list(receipt_row["text"])
        per_receipt_labels = label_receipt_lines(texts)
        final_predicted_labels.extend(per_receipt_labels)

    sorted_sheet[label_column_name] = final_predicted_labels

    return sorted_sheet

    

def evaluate_parser(parser_labeled_sheet: pd.DataFrame, labels: list[str] | None = None):

    true_labels = parser_labeled_sheet["label"]
    predicted_labels = parser_labeled_sheet["predicted_label"]

    scores = classification_report(true_labels, predicted_labels, labels=labels or list(valid_labels), zero_division=0, output_dict=True)

    return scores




results_folder = Path(__file__).resolve().parents[1] / "results"


def save_scores(scores: pd.DataFrame, step_name: str, history_file_name: str = "history.csv"):
    results_folder.mkdir(exist_ok=True)

    scores.to_csv(results_folder / f"{step_name}.csv")

    history_row = {
        "date": date.today().isoformat(),
        "step": step_name,
        "accuracy": scores.loc["accuracy", "f1-score"],
        "macro_f1": scores.loc["macro avg", "f1-score"],
    }
    history_row.update({f"f1_{label}": scores.loc[label, "f1-score"] for label in valid_labels if label in scores.index})

    history_path = results_folder / history_file_name
    pd.DataFrame([history_row]).to_csv(history_path, mode="a", header=not history_path.exists(), index=False)