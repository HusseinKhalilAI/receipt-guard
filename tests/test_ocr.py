from engine.ocr import OCR, group_into_rows
import pytest
from engine.ocr import OCR, choose_better_reading, mean_confidence

def make_segment(text, left, top, width=100, height=40):
    return OCR(
        text=text,
        confidence=1.0,
        box=[(left, top), (left + width, top), (left + width, top + height), (left, top + height)],
    )


def test_group_same_row():
    total = make_segment("Total", left=10, top=480)
    amount = make_segment("8,24", left=300, top=485)
    rows = group_into_rows([total, amount])
    assert len(rows) == 1


def test_group_different_rows_top_to_bottom():
    lower = make_segment("Danke", left=10, top=480)
    upper = make_segment("Bäckerei", left=10, top=80)
    rows = group_into_rows([lower, upper])
    assert [[seg.text for seg in row] for row in rows] == [["Bäckerei"], ["Danke"]]


def test_group_sorts_row_left_to_right():
    amount = make_segment("8,24", left=300, top=480)
    total = make_segment("Total", left=10, top=482)
    rows = group_into_rows([amount, total])
    assert [seg.text for seg in rows[0]] == ["Total", "8,24"]


def test_group_empty_input():
    assert group_into_rows([]) == []



def make_tilted_segment(text, left, top, slope, width=100, height=40):
    top_left_y = top + round(left * slope)
    top_right_y = top + round((left + width) * slope)
    return OCR(
        text=text,
        confidence=1.0,
        box=[
            (left, top_left_y),
            (left + width, top_right_y),
            (left + width, top_right_y + height),
            (left, top_left_y + height),
        ],
    )

def test_group_tilted_receipt_keeps_lines_together():
    total = make_tilted_segment("Total", left=10, top=480, slope=0.05)
    amount = make_tilted_segment("8,24", left=500, top=480, slope=0.05)
    thanks = make_tilted_segment("Danke", left=10, top=560, slope=0.05)
    rows = group_into_rows([amount, thanks, total])
    assert [[seg.text for seg in row] for row in rows] == [["Total", "8,24"], ["Danke"]]



dummy_box = [(0, 0), (1, 0), (1, 1), (0, 1)]


def make_reading(confidences: list[float]) -> list[OCR]:
    return [OCR(text="line", confidence=confidence, box=dummy_box) for confidence in confidences]


def test_mean_confidence_of_empty_reading_is_zero():
    assert mean_confidence([]) == 0.0


def test_mean_confidence_averages_segments():
    assert mean_confidence(make_reading([0.8, 1.0])) == pytest.approx(0.9)


def test_choose_better_reading_prefers_higher_confidence():
    weak_reading = make_reading([0.7, 0.8])
    strong_reading = make_reading([0.95, 0.99])

    assert choose_better_reading(weak_reading, strong_reading) is strong_reading
    assert choose_better_reading(strong_reading, weak_reading) is strong_reading


def test_choose_better_reading_keeps_first_on_tie():
    first_reading = make_reading([0.9])
    second_reading = make_reading([0.9])

    assert choose_better_reading(first_reading, second_reading) is first_reading