from engine.rksv import rksv_validating_layer
import pathlib
from PIL import Image
from engine.ocr import read_receipt_lines_checked,group_into_rows,OCR
from engine.extractor import receipt_fields_extractor
from engine.ml_parser import label_receipt_lines_ml
from engine.consistency_check import evaluate_consistency
from collections import Counter

def rows_to_lines_and_labels(ocr_rows:list[list[OCR]]) -> tuple[list[str], list[str]]:
    lines = []
    for row in ocr_rows:
        lines.append(" ".join(segment.text for segment in row))
    labels = label_receipt_lines_ml(lines)
    return (lines,labels)
    
def evaluate_matches():
    receipts_test_data_folder = pathlib.Path(__file__).resolve().parents[2] / "ReceiptsData" / "test_sealed"
    rksv_status_counts = Counter()
    consistency_counts = Counter()

    for image_path in sorted(receipts_test_data_folder.rglob("*.HEIC")):
        img = Image.open(image_path)
        rksv_result = rksv_validating_layer(img)
        rksv_status_counts[rksv_result.status] += 1

        rows = group_into_rows(read_receipt_lines_checked(img))
        lines, labels = rows_to_lines_and_labels(rows)
        receipt_field = receipt_fields_extractor(lines, labels)
        consistency_result = evaluate_consistency(lines, labels, receipt_field, rksv_result)
        consistency_counts[(consistency_result.status, consistency_result.source)] += 1

        print(f"\n===== {image_path.stem} ({image_path.parent.name}): {consistency_result.status} via {consistency_result.source} =====")
        if consistency_result.rksv_flags:
            print(f"flags: {consistency_result.rksv_flags}")
        for check_result in consistency_result.checks:
            if check_result.status != "cannot_verify" or consistency_result.source != "internal":
                print(f"{check_result.match_name:15} {check_result.status:14} ocr={check_result.ocr_value}  rksv={check_result.rksv_value}")
            elif check_result.match_name in ("vat_sum", "slip_total", "cash_change"):
                print(f"{check_result.match_name:15} {check_result.status:14} ocr={check_result.ocr_value}  rksv={check_result.rksv_value}")

    print(f"\nRKSV status counts: {dict(rksv_status_counts)}")
    print(f"consistency (status, source): {dict(consistency_counts)}")


if __name__ == "__main__":
    evaluate_matches()

    

    



    
