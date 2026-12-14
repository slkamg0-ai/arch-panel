from pathlib import Path

import pytest
from PIL import Image

from panel.content import NoImagesError, read_project
from panel.layout_tree import load_layout

ROOT = Path(__file__).resolve().parents[1] / "skills" / "arch-panel"


@pytest.fixture
def layout():
    return load_layout(ROOT / "layout.json")


def make_img(path: Path, size=(40, 20)) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", size, "white").save(path)


def test_reads_images_sorted_case_insensitive(tmp_path, layout):
    make_img(tmp_path / "08_floorplans" / "b_평면 2F.JPG")
    make_img(tmp_path / "08_floorplans" / "a_평면 1F.jpeg", (30, 60))
    project = read_project(tmp_path, layout)
    images = project.zones["08"].images
    assert [i.path.name for i in images] == ["a_평면 1F.jpeg", "b_평면 2F.JPG"]
    assert (images[0].px_w, images[0].px_h) == (30, 60)


def test_cp949_text(tmp_path, layout):
    make_img(tmp_path / "01_title" / "main.png")
    (tmp_path / "01_title" / "info.txt").write_bytes("제목=볕이 드는 오후,\n이름: 홍길동\n".encode("cp949"))
    project = read_project(tmp_path, layout)
    assert project.info["제목"] == "볕이 드는 오후,"
    assert project.info["이름"] == "홍길동"


def test_captions_vs_body(tmp_path, layout):
    make_img(tmp_path / "05_siteplan" / "site.png")
    (tmp_path / "05_siteplan" / "text.txt").write_text(
        "site.png: 배치도 1/800\n대지는 남향 경사지예요.\n", encoding="utf-8"
    )
    zone = read_project(tmp_path, layout).zones["05"]
    assert zone.images[0].caption == "배치도 1/800"
    assert zone.text == "대지는 남향 경사지예요."


def test_unsupported_files_skipped(tmp_path, layout):
    make_img(tmp_path / "07_views" / "view.png")
    (tmp_path / "07_views" / "plan.pdf").write_bytes(b"%PDF")
    (tmp_path / "07_views" / "Thumbs.db").write_bytes(b"x")
    project = read_project(tmp_path, layout)
    assert "07_views/plan.pdf" in project.skipped
    assert all("Thumbs.db" not in s for s in project.skipped)
    assert len(project.zones["07"].images) == 1


def test_theme_defaults_and_override(tmp_path, layout):
    make_img(tmp_path / "05_siteplan" / "s.png")
    assert read_project(tmp_path, layout).theme["주조색"] == "#7a3b34"
    (tmp_path / "theme.txt").write_text("주조색=#204060\n", encoding="utf-8")
    theme = read_project(tmp_path, layout).theme
    assert theme["주조색"] == "#204060" and theme["바탕색"] == "#ece6df"


def test_bad_color_falls_back(tmp_path, layout):
    make_img(tmp_path / "05_siteplan" / "s.png")
    (tmp_path / "theme.txt").write_text("주조색=빨강\n", encoding="utf-8")
    project = read_project(tmp_path, layout)
    assert project.theme["주조색"] == "#7a3b34"
    assert any("주조색" in w for w in project.warnings)


def test_no_images_raises(tmp_path, layout):
    (tmp_path / "01_title").mkdir()
    with pytest.raises(NoImagesError):
        read_project(tmp_path, layout)
