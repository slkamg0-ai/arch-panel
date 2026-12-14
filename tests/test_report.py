from datetime import date
from pathlib import Path

from panel.layout_tree import Rect
from panel.render import Placement
from panel.report import low_dpi, next_output_path


def test_low_dpi_flags():
    places = [
        Placement(Path("a/low.png"), Rect(0, 0, 400, 200), 1000, 500),   # 63dpi
        Placement(Path("a/ok.png"), Rect(0, 0, 100, 50), 1000, 500),     # 254dpi
    ]
    result = low_dpi(places, threshold=150)
    assert result == [("a/low.png", 63)]


def test_next_version(tmp_path):
    assert next_output_path(tmp_path, date(2026, 12, 14)).name == "패널_v1_2026-12-14.pdf"
    (tmp_path / "패널_v1_2026-12-10.pdf").write_bytes(b"x")
    (tmp_path / "패널_v2_2026-12-12.pdf").write_bytes(b"x")
    assert next_output_path(tmp_path, date(2026, 12, 14)).name == "패널_v3_2026-12-14.pdf"
