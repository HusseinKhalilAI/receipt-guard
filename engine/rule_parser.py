import re 
from decimal import Decimal

valid_labels = (
    "MERCHANT",
    "HEADER",
    "META",
    "ITEM",
    "ITEM_INFO",
    "DISCOUNT",
    "DEPOSIT",
    "SUBTOTAL",
    "TOTAL",
    "TAX",
    "PAYMENT",
    "CHANGE",
    "OTHER",
)




def extract_amount(line: str) -> Decimal | None:

    amount_pattern = r"(-?)(?<![\d.,])(\d+[.,]\d{2})(-?)(?![.,]?\d)"
    amount_matches = re.findall(amount_pattern, line)
    if not amount_matches:
        return None
    
    leading_minus, number_text, trailing_minus = amount_matches[-1]
    amount = Decimal(number_text.replace(",", "."))
    if leading_minus or trailing_minus:
        return -amount
    return amount




def label_receipt_lines(ocr_lines: list[str]) -> list[str]:

    labels = []

    for line in ocr_lines:
        labels.append("OTHER")


    return labels


