"""영역 사각형과 자료로 절대 위치 HTML을 만들고, Edge로 PDF를 인쇄한다."""

from __future__ import annotations

import html
import math
from dataclasses import dataclass
from pathlib import Path

from panel.content import Project, ZoneContent
from panel.grid import best_grid
from panel.layout_tree import Rect, compute_rects

CSS_PATH = Path(__file__).resolve().parents[1] / "template" / "panel.css"
BAND_H = 9.0          # 띠 제목 높이(mm)
BAND_FONT = 5.0
BODY_FONT = 3.6       # 본문 글자 크기(mm)
CAPTION_H = 6.0
CAPTION_FONT = 3.2
INNER_GAP = 3.0
TEXT_MAX_RATIO = 0.35
SHRINK_STEPS = (1.0, 0.85, 0.7)
INFO_KEYS = ("분반", "교수", "학번", "이름")


@dataclass(frozen=True)
class Placement:
    path: Path
    rect: Rect
    px_w: int
    px_h: int


@dataclass(frozen=True)
class Panel:
    html: str
    placements: tuple[Placement, ...]
    warnings: tuple[str, ...]
    page_w_mm: float
    page_h_mm: float


def _box(r: Rect, cls: str, inner: str, style: str = "") -> str:
    return (
        f'<div class="abs {cls}" style="left:{r.x:.2f}mm;top:{r.y:.2f}mm;'
        f'width:{r.w:.2f}mm;height:{r.h:.2f}mm;{style}">{inner}</div>'
    )


def _img(p: Placement) -> str:
    r = p.rect
    return (
        f'<img src="{p.path.resolve().as_uri()}" style="left:{r.x:.2f}mm;top:{r.y:.2f}mm;'
        f'width:{r.w:.2f}mm;height:{r.h:.2f}mm">'
    )


def _text_height(text: str, width: float, font: float) -> float:
    """한글 한 글자 ≈ 글자 크기 0.95배 폭으로 줄 수를 어림한다."""
    per_line = max(1, int(width / (font * 0.95)))
    lines = sum(max(1, math.ceil(len(p) / per_line)) for p in text.split("\n"))
    return lines * font * 1.6


def _fit_text(text: str, width: float, max_h: float) -> tuple[float, float, bool]:
    """(글자 크기, 필요한 높이, 넘침 여부)."""
    for step in SHRINK_STEPS:
        font = BODY_FONT * step
        need = _text_height(text, width, font)
        if need <= max_h:
            return font, need, False
    return BODY_FONT * SHRINK_STEPS[-1], max_h, True


def _images(zone: ZoneContent, box: Rect) -> tuple[list[str], list[Placement]]:
    has_caption = any(i.caption for i in zone.images)
    cap_h = CAPTION_H if has_caption else 0.0
    rects = best_grid([i.px_w / i.px_h for i in zone.images], box, INNER_GAP, cap_h)
    places = [Placement(i.path, r, i.px_w, i.px_h) for i, r in zip(zone.images, rects)]
    parts = [_img(p) for p in places]
    for item, r in zip(zone.images, rects):
        if item.caption:
            cap = Rect(r.x - INNER_GAP, r.y + r.h, r.w + 2 * INNER_GAP, CAPTION_H)
            style = f"font-size:{CAPTION_FONT}mm;line-height:{CAPTION_H}mm"
            parts = [*parts, _box(cap, "caption", html.escape(item.caption), style)]
    return parts, places


def _zone(zid: str, spec: dict, zone: ZoneContent, r: Rect) -> tuple[list[str], list[Placement], list[str]]:
    band = Rect(r.x, r.y, r.w, BAND_H)
    style = f"font-size:{BAND_FONT}mm"
    parts = [_box(band, "band", html.escape(spec["title"]), style)]
    top = r.y + BAND_H + INNER_GAP
    warnings: list[str] = []
    if zone.text:
        avail = (r.y + r.h - top) * (TEXT_MAX_RATIO if zone.images else 1.0)
        font, need, overflow = _fit_text(zone.text, r.w, avail)
        if overflow:
            warnings = [f"{spec['folder']}/text.txt 글이 너무 길어서 일부가 잘렸어요. 글을 줄여 주세요."]
        text_r = Rect(r.x, top, r.w, need)
        parts = [*parts, _box(text_r, "body-text", html.escape(zone.text), f"font-size:{font:.2f}mm")]
        top += need + INNER_GAP
    img_parts, places = _images(zone, Rect(r.x, top, r.w, r.y + r.h - top))
    return [*parts, *img_parts], places, warnings


def _title_zone(info: dict[str, str], zone: ZoneContent | None, r: Rect) -> tuple[list[str], list[Placement]]:
    head_h = r.h * 0.22 if zone else r.h
    title = html.escape(info.get("제목", ""))
    subtitle = html.escape(info.get("부제", ""))
    title_font = min(head_h * 0.55, r.w * 0.6 / max(1, len(info.get("제목", "")) * 0.9))
    parts = [
        _box(Rect(r.x, r.y, r.w * 0.65, head_h * 0.65), "title", title, f"font-size:{title_font:.1f}mm"),
        _box(Rect(r.x, r.y + head_h * 0.68, r.w * 0.65, head_h * 0.3), "subtitle", subtitle,
             f"font-size:{head_h * 0.14:.1f}mm"),
    ]
    lines = "<br>".join(html.escape(info[k]) for k in INFO_KEYS if info.get(k))
    info_r = Rect(r.x + r.w * 0.65, r.y + head_h * 0.45, r.w * 0.35, head_h * 0.55)
    parts = [*parts, _box(info_r, "info", lines, f"font-size:{min(head_h * 0.11, 6):.1f}mm")]
    if not zone:
        return parts, []
    box = Rect(r.x, r.y + head_h + INNER_GAP, r.w, r.h - head_h - INNER_GAP)
    img_parts, places = _images(zone, box)
    return [*parts, *img_parts], places


WEB_FONTS = (
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    'family=Nanum+Brush+Script&family=Nanum+Gothic:wght@400;700&display=block">'
)
BROWSER_CHANNELS = ("msedge", "chrome", None)  # None = Playwright가 받아 둔 크롬


def launch_browser(pw):
    """Edge → Chrome → Playwright 크롬 순서로 열 수 있는 브라우저를 찾는다."""
    from playwright.sync_api import Error as PlaywrightError

    for channel in BROWSER_CHANNELS:
        try:
            return pw.chromium.launch(channel=channel) if channel else pw.chromium.launch()
        except PlaywrightError:
            continue
    raise RuntimeError(
        "PDF를 인쇄할 브라우저를 찾지 못했어요. Microsoft Edge나 Chrome을 설치하거나, "
        "명령창에서 'python -m playwright install chromium'을 한 번 실행해 주세요."
    )


def _font_faces(font_dir: Path) -> str:
    faces = (("PanelBrush", "NanumBrush.ttf", 400), ("PanelSans", "NanumGothic.ttf", 400),
             ("PanelSans", "NanumGothicBold.ttf", 700))
    return "".join(
        f'@font-face{{font-family:"{fam}";src:url("{(font_dir / f).resolve().as_uri()}");font-weight:{w};}}'
        for fam, f, w in faces if (font_dir / f).exists()
    )


def build_panel(project: Project, layout: dict, font_dir: Path) -> Panel:
    page_w, page_h = (float(v) for v in layout["page_mm"])
    bleed = float(layout.get("bleed_mm", 3))
    margin = float(layout.get("margin_mm", 20))
    gap = float(layout.get("gap_mm", 6))
    present = set(project.zones) | ({"01"} if project.info.get("제목") else set())
    area = Rect(bleed + margin, bleed + margin, page_w - 2 * margin, page_h - 2 * margin)
    rects = compute_rects(layout["tree"], present, area, gap)
    parts: list[str] = []
    places: list[Placement] = []
    warnings: list[str] = []
    for zid, r in rects.items():
        zone = project.zones.get(zid)
        if zid == "01":
            p, pl = _title_zone(project.info, zone, r)
            w: list[str] = []
        else:
            p, pl, w = _zone(zid, layout["zones"][zid], zone, r)
        parts, places, warnings = [*parts, *p], [*places, *pl], [*warnings, *w]
    full_w, full_h = page_w + 2 * bleed, page_h + 2 * bleed
    css = CSS_PATH.read_text(encoding="utf-8")
    doc = (
        f"<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'>{WEB_FONTS}<style>"
        f"@page{{size: {full_w:g}mm {full_h:g}mm; margin:0}}{_font_faces(font_dir)}"
        f":root{{--main:{project.theme['주조색']};--bg:{project.theme['바탕색']}}}{css}"
        f"body{{width:{full_w:g}mm;height:{full_h:g}mm;position:relative}}"
        "</style></head><body>" + "".join(parts) + "</body></html>"
    )
    return Panel(doc, tuple(places), tuple(warnings), full_w, full_h)


def render_pdf(panel: Panel, out: Path) -> None:
    from playwright.sync_api import Error as PlaywrightError
    from playwright.sync_api import sync_playwright

    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_html = out.with_name(f".{out.stem}.html")
    tmp_html.write_text(panel.html, encoding="utf-8")
    try:
        with sync_playwright() as pw:
            browser = launch_browser(pw)
            page = browser.new_page()
            page.goto(tmp_html.resolve().as_uri(), wait_until="networkidle", timeout=600_000)
            page.evaluate("document.fonts.ready")
            page.pdf(path=str(out), width=f"{panel.page_w_mm:g}mm", height=f"{panel.page_h_mm:g}mm",
                     print_background=True, prefer_css_page_size=True)
            browser.close()
    except PlaywrightError as exc:
        raise RuntimeError(f"PDF를 만드는 중 문제가 생겼어요. ({exc})") from exc
    finally:
        tmp_html.unlink(missing_ok=True)
