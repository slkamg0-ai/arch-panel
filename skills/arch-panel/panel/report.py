"""해상도 경고와 출력 파일 이름(버전·날짜)."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from panel.render import Placement

VERSION_RE = re.compile(r"^패널_v(\d+)_")


def low_dpi(placements: tuple[Placement, ...] | list[Placement], threshold: int = 150) -> list[tuple[str, int]]:
    """실제 출력 크기 기준 dpi가 threshold 미만인 그림 목록."""
    result: list[tuple[str, int]] = []
    for p in placements:
        if p.rect.w <= 0:
            continue
        dpi = int(p.px_w / (p.rect.w / 25.4))  # 내림: 경고는 보수적으로
        if dpi < threshold:
            result = [*result, (p.path.as_posix(), dpi)]
    return result


def next_output_path(out_dir: Path, today: date) -> Path:
    """기존 파일을 덮어쓰지 않도록 가장 큰 버전 + 1."""
    out_dir = Path(out_dir)
    found = [int(m.group(1)) for f in out_dir.glob("패널_v*.pdf") if (m := VERSION_RE.match(f.name))]
    version = max(found, default=0) + 1
    return out_dir / f"패널_v{version}_{today.isoformat()}.pdf"
