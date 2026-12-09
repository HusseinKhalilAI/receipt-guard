import difflib
import joblib
from PIL import Image
from labeling_sheet import receipts_data_folder
from data_preperation import clean_sheet
from engine.ocr import read_receipt_lines_checked, group_into_rows, group_into_rows_chained

ocr_cache_path = receipts_data_folder / "ocr_segments_dev.joblib"


def load_or_read_segments() -> dict:
    if ocr_cache_path.exists():
        return joblib.load(ocr_cache_path)
    segments_by_receipt = {}
    for receipt_id, shop in clean_sheet[["receipt_id", "shop"]].drop_duplicates().itertuples(index=False):
        image_path = receipts_data_folder / shop / f"{receipt_id}.HEIC"
        segments_by_receipt[receipt_id] = read_receipt_lines_checked(Image.open(image_path))
        print(f"read {receipt_id}")
    joblib.dump(segments_by_receipt, ocr_cache_path)
    return segments_by_receipt


def row_texts(rows) -> list[str]:
    return [" ".join(segment.text for segment in row) for row in rows]


if __name__ == "__main__":
    segments_by_receipt = load_or_read_segments()
    changed_receipts = 0
    for receipt_id, segments in segments_by_receipt.items():
        old_rows = row_texts(group_into_rows(segments))
        new_rows = row_texts(group_into_rows_chained(segments))
        if old_rows != new_rows:
            changed_receipts += 1
            print(f"\n===== {receipt_id}: {len(old_rows)} -> {len(new_rows)} rows =====")
            for diff_line in difflib.unified_diff(old_rows, new_rows, lineterm="", n=0):
                if not diff_line.startswith(("---", "+++", "@@")):
                    print(diff_line)
    print(f"\nchanged receipts: {changed_receipts} of {len(segments_by_receipt)}")