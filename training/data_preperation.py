import pandas as pd

from pathlib import Path

receipt_guard_folder = Path(__file__).resolve().parents[2]
labeled_sheet_path = receipt_guard_folder / "ReceiptsData" / "labeling_sheet_labeled.csv"
labeled_sheet = pd.read_csv(labeled_sheet_path,sep=";")

#remove_flipped_receipts
def load_labeled_sheet(sheet:pd.DataFrame):
    flipped_receipt_ids = ['IMG_5313', 'IMG_5333']
    is_flipped_receipt = labeled_sheet["receipt_id"].isin(flipped_receipt_ids)
    final_sheet = labeled_sheet[~is_flipped_receipt].copy()
    return final_sheet

def explore_sheet(sheet: pd.DataFrame):

    print("**************  inspect Receipt line count distribution. *************** ")
    groupby_shop = sheet.groupby("shop")["receipt_id"]
    print(groupby_shop.ngroups)
    print(groupby_shop.nunique())

    print("**************  inspect labels distribution. *************** ")
    groupby_label = sheet.groupby("label")
    print(groupby_label.size())

    print("**************  inspect missing Totals. *************** ")
    receipt_ids_with_total = sheet.loc[sheet["label"] == "TOTAL", "receipt_id"].unique()
    all_receipt_ids = sheet["receipt_id"].unique()
    receipt_ids_without_total = set(all_receipt_ids) - set(receipt_ids_with_total)
    print(sorted(receipt_ids_without_total))
    print(sheet.loc[sheet["receipt_id"] == "IMG_5294"] )

    print("**************  inspect rare labels per shop. *************** ")
    label_counts_per_shop = pd.crosstab(index=sheet["shop"],columns=sheet["label"])
    print(label_counts_per_shop)

    print("**************  special observation check(META in Backer). *************** ")
    print(sheet.loc[(sheet["shop"] == "backer") & (sheet["label"]=="META"),"text"].value_counts())

    


