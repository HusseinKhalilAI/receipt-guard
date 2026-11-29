from engine.ocr import read_receipt_lines_checked, group_into_rows
from PIL import Image
import pathlib
import pandas as pd 

receipts_data_folder = pathlib.Path(__file__).resolve().parents[2] / "ReceiptsData"


def create_labling_sheet(data_path,name):
    sheet_rows = []
    for image_path in sorted(pathlib.Path(data_path).rglob("*.HEIC")):
        img = Image.open(image_path)
        segments = read_receipt_lines_checked(img)
        rows = group_into_rows(segments)
        for idx,row in enumerate(rows):
            sheet_rows.append({
                "receipt_id": image_path.stem,
                "shop": image_path.parent.name,
                "row_index": idx,
                "n_rows": len(rows),
                "text": " ".join(seg.text for seg in row),
                "min_confidence": min([r.confidence for r in row]),
                "label":"",
                "amount":"",
                "vat_letter":"",
                "flag":"",
            })
    labeling_sheet = pd.DataFrame(sheet_rows)
    labeling_sheet.to_csv(
        receipts_data_folder / f"{name}.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig",
    )
    return labeling_sheet
            
if __name__ == "__main__":
    test_sheet = create_labling_sheet(receipts_data_folder / "test_sealed", "test_labeling_sheet")