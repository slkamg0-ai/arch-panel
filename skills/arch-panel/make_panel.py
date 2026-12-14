"""건축 과제 패널 만들기.

사용법: python make_panel.py <과제폴더> [--layout 다른판형.json]
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from panel.content import NoImagesError, read_project
from panel.layout_tree import LayoutError, load_layout
from panel.render import build_panel, render_pdf
from panel.report import low_dpi, next_output_path

HERE = Path(__file__).resolve().parent


def _short(path: str, base: Path) -> str:
    try:
        return Path(path).relative_to(base).as_posix()
    except ValueError:
        return path


def run(project_dir: Path, layout_path: Path) -> Path:
    layout = load_layout(layout_path)
    project = read_project(project_dir, layout)
    panel = build_panel(project, layout, HERE / "fonts")
    out = next_output_path(project_dir / "output", date.today())
    render_pdf(panel, out)

    lines = [f"완성: {out}"]
    lows = low_dpi(panel.placements)
    if lows:
        lines += ["", "해상도가 낮은 그림 (150dpi 미만, 인쇄하면 흐릴 수 있어요):"]
        lines += [f"  - {_short(p, project_dir)}  ({dpi}dpi)" for p, dpi in lows]
    if project.skipped:
        lines += ["", "쓰지 않은 파일 (JPG·PNG만 넣을 수 있어요):"]
        lines += [f"  - {s}" for s in project.skipped]
    notes = [*project.warnings, *panel.warnings]
    if notes:
        lines += ["", "확인할 것:"] + [f"  - {n}" for n in notes]
    sys.stdout.write("\n".join(lines) + "\n")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="과제 폴더로 건축 패널 PDF 만들기")
    parser.add_argument("project", type=Path, help="과제 폴더")
    parser.add_argument("--layout", type=Path, default=None, help="판형 설정 파일 (기본: 과제 폴더의 layout.json, 없으면 기본 판형)")
    args = parser.parse_args(argv)
    project_dir = args.project.resolve()
    layout_path = args.layout or (project_dir / "layout.json")
    if not layout_path.exists():
        layout_path = HERE / "layout.json"
    try:
        run(project_dir, layout_path)
    except (NoImagesError, LayoutError, RuntimeError) as exc:
        sys.stderr.write(f"실패: {exc}\n")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
