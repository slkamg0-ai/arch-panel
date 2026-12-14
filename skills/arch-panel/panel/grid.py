"""영역 하나 안에 그림 여러 장을 빈 공간이 가장 적게 남도록 배치한다.

사진 앨범처럼 순서를 지킨 채 그림을 몇 줄로 나누고, 한 줄 안의 그림은 높이(세로줄이면 폭)를
맞춰 줄을 꽉 채운다. 가로줄·세로줄 방식의 모든 나눔을 해 보고 그림 면적이 가장 큰 것을 고른다.
"""

from __future__ import annotations

from itertools import combinations

from panel.layout_tree import Rect

MAX_EXACT = 12  # 이보다 많으면 나눔 후보를 줄 수 기준으로만 만든다


def _partitions(n: int) -> list[list[int]]:
    """n장을 순서대로 나누는 방법들(각 줄의 장수 목록)."""
    if n <= MAX_EXACT:
        result = []
        for k in range(n):
            for cuts in combinations(range(1, n), k):
                edges = [0, *cuts, n]
                result = [*result, [b - a for a, b in zip(edges, edges[1:])]]
        return result
    return [[n // k + (1 if i < n % k else 0) for i in range(k)] for k in range(1, n + 1)]


def _rows(aspects: list[float], box: Rect, sizes: list[int], gap: float, cap: float) -> list[Rect]:
    """가로줄 방식: 줄마다 높이를 맞춰 폭을 꽉 채운다."""
    groups, i = [], 0
    for s in sizes:
        groups, i = [*groups, aspects[i:i + s]], i + s
    natural = [(box.w - gap * (len(g) - 1)) / sum(g) for g in groups]
    fixed = cap * len(groups) + gap * (len(groups) - 1)
    if box.h - fixed <= 0 or min(natural) <= 0:
        return []
    scale = min(1.0, (box.h - fixed) / sum(natural))
    used_h = sum(natural) * scale + fixed
    y = box.y + (box.h - used_h) / 2
    result: list[Rect] = []
    for g, h0 in zip(groups, natural):
        h = h0 * scale
        row_w = sum(a * h for a in g) + gap * (len(g) - 1)
        x = box.x + (box.w - row_w) / 2
        for a in g:
            result, x = [*result, Rect(x, y, a * h, h)], x + a * h + gap
        y += h + cap + gap
    return result


def _transpose(r: Rect) -> Rect:
    return Rect(r.y, r.x, r.h, r.w)


def _cols(aspects: list[float], box: Rect, sizes: list[int], gap: float, cap: float) -> list[Rect]:
    """세로줄 방식: 가로줄 방식을 90도 돌려서 계산한다(캡션은 각 그림 아래에 둠)."""
    inv = [1 / a for a in aspects]
    # 그림 사이 간격에 캡션 높이를 더하고, 마지막 캡션 자리만큼 상자 높이를 줄인다
    tbox = _transpose(Rect(box.x, box.y, box.w, box.h - cap))
    placed = _rows(inv, tbox, sizes, gap + cap, 0.0)
    return [_transpose(r) for r in placed]


def best_grid(aspects: list[float], box: Rect, gap: float, caption_h: float) -> list[Rect]:
    """각 그림의 사각형(비율 = aspects[i]). 빈 공간이 가장 적은 배치를 고른다."""
    if not aspects:
        return []
    best: list[Rect] = []
    best_area = -1.0
    for sizes in _partitions(len(aspects)):
        for maker in (_rows, _cols):
            rects = maker(aspects, box, sizes, gap, caption_h)
            area = sum(r.w * r.h for r in rects)
            if rects and area > best_area:
                best, best_area = rects, area
    return best
