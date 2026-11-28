from engine.rule_parser import label_receipt_lines,valid_labels


def test_labels_length_match_lines():
    ocr_lines = ["lidl gmbh","milch 9.00","bar 10.00","vielen Dank"]
    assert len(label_receipt_lines(ocr_lines)) == len(ocr_lines)

def test_labels_validity():
    ocr_lines = ["lidl gmbh","milch 9.00","bar 10.00","vielen Dank"]
    labels = label_receipt_lines(ocr_lines)
    for lbl in labels:
        assert lbl in valid_labels