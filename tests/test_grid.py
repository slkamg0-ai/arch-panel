import pytest

from panel.grid import best_grid
from panel.layout_tree import Rect

BOX = Rect(0, 0, 100, 100)


def inside(r: Rect, box: Rect) -> bool:
    eps = 1e-6
    return (
        r.x >= box.x - eps
        and r.y >= box.y - eps
        and r.x + r.w <= box.x + box.w + eps
        and r.y + r.h <= box.y + box.h + eps
    )


def test_single_image_contain():
    (r,) = best_grid([2.0], BOX, gap=2, caption_h=0)
    assert (r.w, r.h) == pytest.approx((100, 50))
    assert r.y == pytest.approx(25)


def test_aspect_preserved():
    aspects = [1.5, 0.5, 3.0, 1.0, 0.8]
    for a, r in zip(aspects, best_grid(aspects, BOX, gap=2, caption_h=5)):
        assert r.w / r.h == pytest.approx(a, abs=1e-6)


def test_wide_images_stack():
    rects = best_grid([10.0, 10.0, 10.0], BOX, gap=2, caption_h=0)
    xs = {round(r.x, 3) for r in rects}
    assert len(xs) == 1  # 한 열로 쌓임
    assert rects[0].w == pytest.approx(100)


def test_tall_images_side_by_side():
    rects = best_grid([0.2, 0.2, 0.2], BOX, gap=2, caption_h=0)
    ys = {round(r.y, 3) for r in rects}
    assert len(ys) == 1  # 한 줄로 나란히


def test_inside_box_with_captions():
    box = Rect(10, 20, 300, 120)
    rects = best_grid([1.2, 0.7, 2.5, 1.0], box, gap=3, caption_h=6)
    assert all(inside(r, box) for r in rects)


def test_mixed_aspects_fill_well():
    # 07번 영역처럼 가로·세로 그림이 섞여도 70% 이상 채운다
    box = Rect(0, 0, 600, 300)
    aspects = [1.9, 1.8, 2.25, 0.66, 0.41]
    rects = best_grid(aspects, box, gap=3, caption_h=0)
    covered = sum(r.w * r.h for r in rects)
    assert covered / (box.w * box.h) > 0.70
    assert all(inside(r, box) for r in rects)


def test_no_overlap():
    rects = best_grid([1.9, 1.8, 2.25, 0.66, 0.41], Rect(0, 0, 600, 300), gap=3, caption_h=5)
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            overlap_w = min(a.x + a.w, b.x + b.w) - max(a.x, b.x)
            overlap_h = min(a.y + a.h, b.y + b.h) - max(a.y, b.y)
            assert overlap_w <= 1e-6 or overlap_h <= 1e-6


def test_empty():
    assert best_grid([], BOX, gap=2, caption_h=0) == []
