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
import math
from paddleocr import PaddleOCR
import base64
import time
import functools
import statistics

register_heif_opener()


@dataclass
class OCR:
    text: str
    confidence: float
    box: list[tuple[int,int]]

@functools.lru_cache
def create_paddle_reader():

    return  PaddleOCR(
            lang="de",
            use_doc_orientation_classify=True,
            use_doc_unwarping=False,
            use_textline_orientation=False,
            )

    

def read_receipt_lines(img:Image.Image) -> list[OCR]:

    
    reader = create_paddle_reader()

    ocr_lines = []
   
    rec_img = img.copy()
    rec_img.thumbnail((2000, 2000))
    input_receipt = rec_img.convert("RGB")
    results_paddle = reader.predict(np.array(input_receipt))

    for page in results_paddle:
        for text, score, polys in zip(page["rec_texts"], page["rec_scores"],page["rec_polys"]):
            ocr_lines.append(OCR(text = text,confidence = float(score), box = [(int(point[0]), int(point[1])) for point in polys]))
            
    
    return ocr_lines



def get_height(box: list[tuple[int,int]])-> int:
    y_values = [y for x,y in box]
    height = max(y_values) - min(y_values)
    return height

def estimate_tilt(segments: list[OCR]) -> float:
    top_edge_angles = []
    for segment in segments:
        (left_x, left_y), (right_x, right_y) = segment.box[0], segment.box[1]
        top_edge_angles.append(math.atan2(right_y - left_y, right_x - left_x))
    return statistics.median(top_edge_angles)


def get_rotated_center(box: list[tuple[int, int]], tilt: float) -> float:
    rotated_y_values = [-x * math.sin(tilt) + y * math.cos(tilt) for x, y in box]
    return sum(rotated_y_values) / len(rotated_y_values)


def group_into_rows(segments:list[OCR])->list[list[OCR]]:

    if not segments:
        return []

    tilt = estimate_tilt(segments)
    segments_center_sorted = sorted(segments, key=lambda seg: get_rotated_center(seg.box, tilt))

    lines = []
    current_line = []

    for segment in segments_center_sorted:
        if not current_line:
            current_line.append(segment)
            continue
        else:
            current_row_center = sum(get_rotated_center(row_segment.box, tilt) for row_segment in current_line) / len(current_line)
            gap = abs(get_rotated_center(segment.box, tilt) - current_row_center)
            if gap < get_height(segment.box)/2:
                current_line.append(segment)
            else:
                lines.append(current_line)
                current_line = [segment]
    if current_line:
        lines.append(current_line)

    horizontally_sorted = [sorted(row, key=lambda seg: min(x for x, y in seg.box)) for row in lines]

    return horizontally_sorted




    








