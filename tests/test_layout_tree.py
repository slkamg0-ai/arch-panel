from pathlib import Path

import pytest

from panel.layout_tree import Rect, compute_rects, load_layout

ROOT = Path(__file__).resolve().parents[1] / "skills" / "arch-panel"
GAP = 6.0
AREA = Rect(0, 0, 1000, 2000)
ALL = {"01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11"}


@pytest.fixture
def layout():
    return load_layout(ROOT / "layout.json")


def test_all_present_proportions(layout):
    rects = compute_rects(layout["tree"], ALL, AREA, GAP)
    assert set(rects) == ALL
    assert rects["01"].w == pytest.approx((1000 - GAP) * 0.70, abs=1)
    assert rects["01"].h == pytest.approx((2000 - 4 * GAP) * 0.17, abs=1)


def test_missing_zone_sibling_fills(layout):
    rects = compute_rects(layout["tree"], ALL - {"02"}, AREA, GAP)
    assert "02" not in rects
    assert rects["01"].w == pytest.approx(1000)


def test_missing_row_redistributes(layout):
    rects = compute_rects(layout["tree"], ALL - {"05", "06"}, AREA, GAP)
    left_col = ["01", "03", "07", "09", "10"]
    total = sum(rects[z].h for z in left_col)
    gaps = 4 * GAP  # 4 rows -> 3 gaps between rows + 1 gap inside 07/09 column
    assert total + gaps == pytest.approx(2000)


def test_missing_09_07_fills_column(layout):
    full = compute_rects(layout["tree"], ALL, AREA, GAP)
    rects = compute_rects(layout["tree"], ALL - {"09"}, AREA, GAP)
    assert rects["07"].h == pytest.approx(full["08"].h)


def test_rects_inside_area(layout):
    for r in compute_rects(layout["tree"], ALL, AREA, GAP).values():
        assert r.x >= 0 and r.y >= 0
        assert r.x + r.w <= 1000 + 1e-6 and r.y + r.h <= 2000 + 1e-6
