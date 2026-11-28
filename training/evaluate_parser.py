from data_preperation import load_labeled_sheet,labeled_sheet
from engine.rule_parser import label_receipt_lines, valid_labels
import pandas as pd 
from sklearn.metrics import classification_report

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


    

scores = pd.DataFrame(evaluate_parser(add_predicted_labels(final_sheet))).T

print(scores)