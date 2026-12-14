import re
from pathlib import Path

import pytest
from PIL import Image

from panel.content import read_project
from panel.layout_tree import load_layout
from panel.render import build_panel, render_pdf

ROOT = Path(__file__).resolve().parents[1] / "skills" / "arch-panel"


@pytest.fixture
def sample(tmp_path):
    def img(rel, size=(400, 200)):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size, "gray").save(p)

    img("01_title/main.jpg", (1600, 800))
    img("05_siteplan/site.png")
    img("08_floorplans/1F.png", (300, 400))
    img("08_floorplans/2F.png", (300, 400))
    (tmp_path / "01_title" / "info.txt").write_text("제목=볕이 드는 오후,\n부제=SUN-FADING\n이름=홍길동\n", encoding="utf-8")
    (tmp_path / "05_siteplan" / "text.txt").write_text("site.png: 배치도 <1/800>\n남향 대지예요.\n", encoding="utf-8")
    return tmp_path


def test_html_has_all_images_and_escapes(sample):
    layout = load_layout(ROOT / "layout.json")
    panel = build_panel(read_project(sample, layout), layout, ROOT / "fonts")
    for name in ("main.jpg", "site.png", "1F.png", "2F.png"):
        assert name in panel.html
    assert "배치도 &lt;1/800&gt;" in panel.html
    assert "볕이 드는 오후," in panel.html
    assert len(panel.placements) == 4


def test_page_size_with_bleed(sample):
    layout = load_layout(ROOT / "layout.json")
    panel = build_panel(read_project(sample, layout), layout, ROOT / "fonts")
    assert "size: 1006mm 2006mm" in panel.html
    assert (panel.page_w_mm, panel.page_h_mm) == (1006, 2006)


def test_title_only_info_keeps_title_zone(tmp_path):
    layout = load_layout(ROOT / "layout.json")
    (tmp_path / "01_title").mkdir()
    (tmp_path / "01_title" / "info.txt").write_text("제목=테스트\n", encoding="utf-8")
    p = tmp_path / "05_siteplan" / "s.png"
    p.parent.mkdir()
    Image.new("RGB", (10, 10)).save(p)
    panel = build_panel(read_project(tmp_path, layout), layout, ROOT / "fonts")
    assert "테스트" in panel.html


def test_long_text_shrinks_then_warns(sample):
    layout = load_layout(ROOT / "layout.json")
    (sample / "05_siteplan" / "text.txt").write_text("가" * 20000, encoding="utf-8")
    panel = build_panel(read_project(sample, layout), layout, ROOT / "fonts")
    assert any("05_siteplan" in w for w in panel.warnings)


@pytest.mark.integration
def test_render_pdf_size(sample, tmp_path):
    layout = load_layout(ROOT / "layout.json")
    panel = build_panel(read_project(sample, layout), layout, ROOT / "fonts")
    out = tmp_path / "out.pdf"
    render_pdf(panel, out)
    data = out.read_bytes()
    assert data.startswith(b"%PDF")
    m = re.search(rb"/MediaBox\s*\[\s*0\s+0\s+([\d.]+)\s+([\d.]+)", data)
    w_pt, h_pt = float(m.group(1)), float(m.group(2))
    assert w_pt == pytest.approx(1006 / 25.4 * 72, abs=2)
    assert h_pt == pytest.approx(2006 / 25.4 * 72, abs=2)


def test_fonts_fall_back_to_system_and_web(sample, tmp_path):
    layout = load_layout(ROOT / "layout.json")
    panel = build_panel(read_project(sample, layout), layout, tmp_path / "no-fonts")
    assert "Nanum Brush Script" in panel.html
    assert "fonts.googleapis.com" in panel.html


class _FakeChromium:
    def __init__(self, ok_channels):
        self.ok = ok_channels
        self.tried = []

    def launch(self, channel=None):
        from playwright.sync_api import Error

        self.tried.append(channel)
        if channel not in self.ok:
            raise Error(f"no {channel}")
        return f"browser:{channel}"


class _FakePw:
    def __init__(self, ok_channels):
        self.chromium = _FakeChromium(ok_channels)


def test_browser_fallback_order():
    from panel.render import launch_browser

    pw = _FakePw({None})
    assert launch_browser(pw) == "browser:None"
    assert pw.chromium.tried == ["msedge", "chrome", None]
    assert launch_browser(_FakePw({"chrome", None})) == "browser:chrome"


def test_browser_none_found_message():
    from panel.render import launch_browser

    with pytest.raises(RuntimeError, match="playwright install chromium"):
        launch_browser(_FakePw(set()))
