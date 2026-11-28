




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

def label_receipt_lines(ocr_lines: list[str]) -> list[str]:

    labels = []

    for line in ocr_lines:
        labels.append("OTHER")


    return labels