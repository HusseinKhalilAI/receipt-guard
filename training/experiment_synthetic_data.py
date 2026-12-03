import pandas as pd 
from train_ml_parser import build_training_table
from data_preperation import split_group_leaveoneout, clean_sheet
from engine.ml_parser import feature_columns
from evaluate_ml_parser import build_ml_parser
from evaluate_parser import evaluate_parser,save_scores
from evaluate_on_test import test_labeled, train_and_predict
from sklearn.metrics import accuracy_score
from engine.rule_parser import valid_labels

real_data = clean_sheet
syn_data = pd.read_csv(r"ReceiptsData\synthetic_receipts.csv",sep=";")

def evaluate_synthetic_injection(use_synthetic:bool):

    syn_training_tabel = build_training_table(syn_data)
    real_data_split = split_group_leaveoneout(real_data)
    true = []
    predicted = []

    for shop,train_positions,test_positions in real_data_split:

        train_split = real_data.iloc[train_positions]
        test_split = real_data.iloc[test_positions]
        if use_synthetic:
            full_training_set = pd.concat([build_training_table(train_split),syn_training_tabel])
        else: 
            full_training_set = build_training_table(train_split)
            
        parser = build_ml_parser("zones")
        parser.fit(full_training_set[feature_columns], full_training_set["label"])

        test_set = build_training_table(test_split)
        true.extend(test_set["label"])

        predicted.extend(parser.predict(test_set[feature_columns]))

    evaluation_sheet = pd.DataFrame.from_dict({"label":true,"predicted_label":predicted})
    scores = evaluate_parser(evaluation_sheet)

    return scores 





def evaluate_synthetic_injection_on_test(use_synthetic:bool):
    
    if use_synthetic:
        train_sheet = pd.concat([real_data,syn_data],ignore_index=True)
    else:
        train_sheet = real_data

    test_sheet = test_labeled  

    predictions = train_and_predict(train_sheet,test_sheet,feature_set="zones")

    labels_in_test = [label for label in valid_labels if label in set(test_sheet["label"])]
    
    scores = pd.DataFrame(evaluate_parser(predictions, labels_in_test)).T
    scores.loc["accuracy"] = accuracy_score(predictions["label"], predictions["predicted_label"])
    

    return scores 


def observe(train:bool):

    if train:

        print("===== Original Data ====\n")
        scores_org = evaluate_synthetic_injection(use_synthetic=False)
        print(scores_org["macro avg"]["f1-score"], scores_org["accuracy"])
        print("\n===== Sythentic Data added ====")
        scores_injected = evaluate_synthetic_injection(use_synthetic=True)
        print(scores_injected["macro avg"]["f1-score"], scores_injected["accuracy"])
        label_names = [label for label in scores_org if label not in ("accuracy", "macro avg", "weighted avg")]
        label_comparison = pd.DataFrame({
            "support": [scores_org[label]["support"] for label in label_names],
            "f1_original": [scores_org[label]["f1-score"] for label in label_names],
            "f1_synthetic": [scores_injected[label]["f1-score"] for label in label_names],
        }, index=label_names)
        label_comparison["f1_change"] = label_comparison["f1_synthetic"] - label_comparison["f1_original"]
        print("\n===== F1 per label =====")
        print(label_comparison.sort_values("f1_change").round(3).to_string())
        save_scores(pd.DataFrame(scores_org).transpose(), "ml06_synthetic_off")
        save_scores(pd.DataFrame(scores_injected).transpose(), "ml06_synthetic_on")

    else: 

        print("===== Original Data (test) ====\n")
        test_scores_org = evaluate_synthetic_injection_on_test(use_synthetic=False)
        print(test_scores_org.loc["macro avg", "f1-score"], test_scores_org.loc["accuracy", "f1-score"])
        print("\n===== Sythentic Data added (test) ====")
        test_scores_injected = evaluate_synthetic_injection_on_test(use_synthetic=True)
        print(test_scores_injected.loc["macro avg", "f1-score"], test_scores_injected.loc["accuracy", "f1-score"])
        test_label_names = [label for label in test_scores_org.index if label not in ("accuracy", "macro avg", "weighted avg", "micro avg")]
        test_label_comparison = pd.DataFrame({
            "support": test_scores_org.loc[test_label_names, "support"],
            "f1_original": test_scores_org.loc[test_label_names, "f1-score"],
            "f1_synthetic": test_scores_injected.loc[test_label_names, "f1-score"],
        })
        test_label_comparison["f1_change"] = test_label_comparison["f1_synthetic"] - test_label_comparison["f1_original"]
        print("\n===== F1 per label (test) =====")
        print(test_label_comparison.sort_values("f1_change").round(3).to_string())
        save_scores(test_scores_injected, "test_ml03_syn_posthoc", "test_history.csv")

        

observe(train=False)