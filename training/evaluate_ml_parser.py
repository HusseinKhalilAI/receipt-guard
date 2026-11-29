from data_preperation import split_group_leaveoneout, clean_sheet
import pandas as pd 
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import confusion_matrix
from sklearn.preprocessing import OneHotEncoder
from engine.rule_parser import (
    extract_amount,
    find_num_amounts,
    valid_labels,
    keywords_for_total,
    keywords_for_subtotal,
    keywords_for_tax,
    card_slip_start_keywords,
    card_slip_end_keywords,
)
from evaluate_parser import add_predicted_labels, evaluate_parser, save_scores
import numpy as np
from sentence_transformers import SentenceTransformer

embedding_model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
embedding_columns = [f"embedding_{embedding_index}" for embedding_index in range(384)]


def add_text_embeddings(sheet: pd.DataFrame) -> pd.DataFrame:
    encoder = SentenceTransformer(embedding_model_name)
    vectors = encoder.encode(sheet["text"].astype(str).tolist(), batch_size=64, show_progress_bar=True)
    embedding_table = pd.DataFrame(vectors, columns=embedding_columns, index=sheet.index)
    return pd.concat([sheet, embedding_table], axis=1)

def add_relative_position(sheet: pd.DataFrame) -> pd.DataFrame:  #add relative position col to the sheet for the model to learn from 

    sheet_copy = sheet.copy()

    relative_positions = sheet_copy["row_index"] / sheet_copy["n_rows"]

    sheet_copy["relative_position"] = relative_positions

    return sheet_copy


def add_rule_features(sheet: pd.DataFrame) -> pd.DataFrame:
    feature_sheet = add_predicted_labels(sheet, "rule_label")

    amounts = feature_sheet["text"].map(extract_amount)
    feature_sheet["has_amount"] = amounts.notna().astype(int)
    feature_sheet["amount_count"] = feature_sheet["text"].str.lower().map(find_num_amounts)
    feature_sheet["is_negative"] = amounts.map(lambda amount: amount is not None and amount < 0).astype(int)

    return feature_sheet


zone_feature_columns = [
    "amount_seen_before",
    "total_seen_before",
    "in_card_slip",
    "is_first_line",
    "previous_has_amount",
    "next_has_amount",
]


def add_zone_features(sheet: pd.DataFrame) -> pd.DataFrame:
    zone_sheet = sheet.sort_values(["receipt_id", "row_index"]).copy()
    zone_values = {zone_column: [] for zone_column in zone_feature_columns}

    for receipt_id, receipt_rows in zone_sheet.groupby("receipt_id"):
        lowered_lines = receipt_rows["text"].str.lower().tolist()
        has_amounts = receipt_rows["has_amount"].tolist()
        amount_seen = False
        total_seen = False
        in_slip = False

        for line_position, (lowered_line, has_amount) in enumerate(zip(lowered_lines, has_amounts)):
            if in_slip and any(tax_keyword in lowered_line for tax_keyword in keywords_for_tax):
                in_slip = False

            zone_values["amount_seen_before"].append(int(amount_seen))
            zone_values["total_seen_before"].append(int(total_seen))
            zone_values["in_card_slip"].append(int(in_slip))
            zone_values["is_first_line"].append(int(line_position == 0))
            zone_values["previous_has_amount"].append(has_amounts[line_position - 1] if line_position > 0 else 0)
            zone_values["next_has_amount"].append(has_amounts[line_position + 1] if line_position + 1 < len(has_amounts) else 0)

            is_total_line = (
                any(total_keyword in lowered_line for total_keyword in keywords_for_total)
                and not any(subtotal_keyword in lowered_line for subtotal_keyword in keywords_for_subtotal)
            )
            if has_amount:
                amount_seen = True
            if has_amount and is_total_line:
                total_seen = True
            if total_seen and any(start_keyword in lowered_line for start_keyword in card_slip_start_keywords):
                in_slip = True
            elif in_slip and any(end_keyword in lowered_line for end_keyword in card_slip_end_keywords):
                in_slip = False

    for zone_column in zone_feature_columns:
        zone_sheet[zone_column] = zone_values[zone_column]

    return zone_sheet


def build_ml_parser(feature_set: str = "text"):

    if feature_set.startswith("embeddings"):
        transformers = [
            ("embedding_feature", "passthrough", embedding_columns),
            ("position_feature", "passthrough", ["relative_position"]),
        ]
    else:
        transformers = [
            ("text_feature", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4)), "text"),
            ("position_feature", "passthrough", ["relative_position"]),
        ]

    if feature_set == "hybrid":
        transformers.append(("rule_feature", OneHotEncoder(handle_unknown="ignore"), ["rule_label"]))
        transformers.append(("amount_features", "passthrough", ["has_amount", "amount_count", "is_negative"]))

    if feature_set in ("zones", "embeddings_zones"):
        transformers.append(("amount_features", "passthrough", ["has_amount", "amount_count", "is_negative"]))
        transformers.append(("zone_features", "passthrough", zone_feature_columns))

    col_transformer = ColumnTransformer(transformers)
    model = LogisticRegression(class_weight="balanced", max_iter=2000)
    pipeline = Pipeline([("feacture", col_transformer), ("classifier", model)])

    return pipeline


feature_columns = ["text", "relative_position", "rule_label", "has_amount", "amount_count", "is_negative"] + zone_feature_columns

def predict_leave_one_shop_out(sheet: pd.DataFrame, feature_set: str = "text") -> pd.DataFrame:
    rule_feature_sheet = add_rule_features(sheet)
    zone_feature_sheet = add_zone_features(rule_feature_sheet)
    model_sheet = add_relative_position(zone_feature_sheet)

    run_feature_columns = feature_columns
    if feature_set.startswith("embeddings"):
        model_sheet = add_text_embeddings(model_sheet)
        run_feature_columns = feature_columns + embedding_columns
    
    folds = split_group_leaveoneout(model_sheet)
    predicted_labels = np.empty(len(model_sheet), dtype=object)

    for shop_name, train_positions, test_positions in folds:
        train_rows = model_sheet.iloc[train_positions]
        test_rows = model_sheet.iloc[test_positions]

        pipeline = build_ml_parser(feature_set)
        pipeline.fit(train_rows[run_feature_columns], train_rows["label"])
        predicted_labels[test_positions] = pipeline.predict(test_rows[run_feature_columns])

        print(f"fold done: {shop_name} ({len(test_positions)} lines)")

    sheet_with_predictions = model_sheet.copy()
    sheet_with_predictions["predicted_label"] = predicted_labels
    return sheet_with_predictions


def show_confusion_matrix(sheet_with_predictions: pd.DataFrame):
    matrix = confusion_matrix(
        sheet_with_predictions["label"],
        sheet_with_predictions["predicted_label"],
        labels=list(valid_labels),
    )
    matrix_table = pd.DataFrame(matrix, index=valid_labels, columns=valid_labels)
    print("\n== confusion matrix (rows = true, columns = predicted) ==")
    print(matrix_table.to_string())



if __name__ == "__main__":
    for feature_set, step_name in [("embeddings", "ml04_embeddings"), ("embeddings_zones", "ml05_embeddings_zones")]:
        ml_sheet = predict_leave_one_shop_out(clean_sheet, feature_set=feature_set)
        print(f"\n##### {step_name} — rows without prediction: {ml_sheet['predicted_label'].isna().sum()}")

        scores = pd.DataFrame(evaluate_parser(ml_sheet)).T
        print(scores.to_string())
        save_scores(scores, step_name)

        show_confusion_matrix(ml_sheet)