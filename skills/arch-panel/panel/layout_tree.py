"""판형 트리(layout.json)를 mm 단위 사각형으로 바꾼다.

비어 있는 영역은 빠지고, 남은 형제 영역이 size 비율대로 자리를 나눠 갖는다.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float


class LayoutError(ValueError):
    """layout.json 형식이 잘못됐을 때."""


def load_layout(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise LayoutError(f"판형 설정 파일을 읽을 수 없어요: {path} ({exc})") from exc
    for key in ("page_mm", "bleed_mm", "zones", "tree"):
        if key not in data:
            raise LayoutError(f"판형 설정에 '{key}' 항목이 없어요: {path}")
    return data


def _prune(node: dict, present: set[str]) -> dict | None:
    """없는 영역과 빈 묶음을 뺀 새 트리를 돌려준다(원본은 그대로)."""
    if "zone" in node:
        return node if node["zone"] in present else None
    kept = [c for c in (_prune(ch, present) for ch in node.get("children", [])) if c]
    if not kept:
        return None
    return {**node, "children": kept}


def _split(node: dict, area: Rect, gap: float) -> dict[str, Rect]:
    if "zone" in node:
        return {node["zone"]: area}
    children = node["children"]
    horizontal = node.get("dir") == "row"
    total = sum(float(c.get("size", 1)) for c in children)
    span = (area.w if horizontal else area.h) - gap * (len(children) - 1)
    result: dict[str, Rect] = {}
    cursor = area.x if horizontal else area.y
    for child in children:
        length = span * float(child.get("size", 1)) / total
        if horizontal:
            sub = Rect(cursor, area.y, length, area.h)
        else:
            sub = Rect(area.x, cursor, area.w, length)
        result = {**result, **_split(child, sub, gap)}
        cursor += length + gap
    return result


def compute_rects(tree: dict, present: set[str], area: Rect, gap: float) -> dict[str, Rect]:
    pruned = _prune(tree, present)
    if pruned is None:
        return {}
    return _split(pruned, area, gap)
