from engine.ocr import read_receipt_lines
from pathlib import Path
import pandas as pd  
from engine.rule_parser import valid_labels
from evaluate_parser import evaluate_parser, add_predicted_labels,save_scores
from sklearn.metrics import accuracy_score
from data_preperation import clean_sheet
from evaluate_ml_parser import (
    add_relative_position,
    add_rule_features,
    add_zone_features,
    build_ml_parser,
    feature_columns,
    show_confusion_matrix,
)


receipt_guard_folder = Path(__file__).resolve().parents[2]
test_sheet_labeled_path = receipt_guard_folder / "ReceiptsData" / "test_labeling_sheet_labeled.csv"
test_labeled = pd.read_csv(test_sheet_labeled_path,sep=";")




def evaluate_rules_on_test(test_sheet: pd.DataFrame) -> pd.DataFrame:
    sheet_with_predictions = add_predicted_labels(test_sheet)
    labels_in_test = [label for label in valid_labels if label in set(test_sheet["label"])]

    scores = pd.DataFrame(evaluate_parser(sheet_with_predictions, labels_in_test)).T
    scores.loc["accuracy"] = accuracy_score(sheet_with_predictions["label"], sheet_with_predictions["predicted_label"])

    return scores


test_labeled_path = Path(__file__).resolve().parents[2] / "ReceiptsData" / "test_labeling_sheet_labeled.csv"


def build_model_sheet(sheet: pd.DataFrame) -> pd.DataFrame:
    rule_feature_sheet = add_rule_features(sheet)
    zone_feature_sheet = add_zone_features(rule_feature_sheet)
    return add_relative_position(zone_feature_sheet)


def train_and_predict(train_sheet: pd.DataFrame, test_sheet: pd.DataFrame, feature_set: str) -> pd.DataFrame:
    train_model_sheet = build_model_sheet(train_sheet)
    test_model_sheet = build_model_sheet(test_sheet)

    pipeline = build_ml_parser(feature_set)
    pipeline.fit(train_model_sheet[feature_columns], train_model_sheet["label"])

    sheet_with_predictions = test_model_sheet.copy()
    sheet_with_predictions["predicted_label"] = pipeline.predict(test_model_sheet[feature_columns])
    return sheet_with_predictions


def evaluate_ml_on_test(test_sheet: pd.DataFrame, feature_set: str) -> pd.DataFrame:
    sheet_with_predictions = train_and_predict(clean_sheet, test_sheet, feature_set)
    labels_in_test = [label for label in valid_labels if label in set(test_sheet["label"])]

    scores = pd.DataFrame(evaluate_parser(sheet_with_predictions, labels_in_test)).T
    scores.loc["accuracy"] = accuracy_score(sheet_with_predictions["label"], sheet_with_predictions["predicted_label"])

    show_confusion_matrix(sheet_with_predictions)
    return scores

if __name__ == "__main__":
    pass
    # test_labeled = pd.read_csv(test_labeled_path, sep=";", encoding="utf-8-sig")
    # scores = evaluate_ml_on_test(test_labeled, "zones")
    # print(scores.to_string())
    # save_scores(scores, "test_ml03", "test_history.csv")