from engine.ocr import read_receipt_lines, group_into_rows, OCR

from PIL import Image, ImageDraw,ImageOps
from pillow_heif import register_heif_opener
import zxingcpp
import pathlib
import cv2
import numpy as np
from dataclasses import dataclass
from datetime import datetime,timedelta
from decimal import Decimal
import pandas as pd
from datetime import datetime
import re

from paddleocr import PaddleOCR
import base64
import time
import functools



def create_labling_sheet(data_path):
    sheet_rows = []
    for image_path in sorted(pathlib.Path(data_path).rglob("*.HEIC")):
        img = Image.open(image_path)
        segments = read_receipt_lines(img)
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
        r"C:\Users\hussa\Desktop\_\WORKSHOP\ReceiptGuard\ReceiptsData\labeling_sheet.csv",
        index=False,
        sep=";",
        encoding="utf-8-sig",
    )
    return labeling_sheet
            




path = r"C:\Users\hussa\Desktop\_\WORKSHOP\ReceiptGuard\ReceiptsData"

create_labling_sheet(path)