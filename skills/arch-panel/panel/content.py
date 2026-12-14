"""과제 폴더를 읽어 영역별 이미지·캡션·글, 인적사항, 색 테마를 모은다."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, UnidentifiedImageError

IMAGE_EXTS = {".jpg", ".jpeg", ".png"}
SILENT_FILES = {"thumbs.db", "desktop.ini", ".ds_store", "info.txt", "text.txt"}
DEFAULT_THEME = {"주조색": "#7a3b34", "바탕색": "#ece6df"}
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
KEY_VALUE = re.compile(r"^\s*([^=:]+?)\s*[=:]\s*(.*?)\s*$")

Image.MAX_IMAGE_PIXELS = None  # 대형 투시도도 열 수 있게


class NoImagesError(RuntimeError):
    """과제 폴더에 쓸 수 있는 그림이 하나도 없을 때."""


@dataclass(frozen=True)
class ImageItem:
    path: Path
    px_w: int
    px_h: int
    caption: str = ""


@dataclass(frozen=True)
class ZoneContent:
    images: tuple[ImageItem, ...]
    text: str = ""


@dataclass(frozen=True)
class Project:
    info: dict[str, str]
    theme: dict[str, str]
    zones: dict[str, ZoneContent]
    skipped: tuple[str, ...] = ()
    warnings: tuple[str, ...] = field(default_factory=tuple)


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "cp949"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _key_values(text: str) -> dict[str, str]:
    pairs = (KEY_VALUE.match(line) for line in text.splitlines())
    return {m.group(1): m.group(2) for m in pairs if m}


def _read_theme(project: Path) -> tuple[dict[str, str], list[str]]:
    path = project / "theme.txt"
    given = _key_values(read_text(path)) if path.exists() else {}
    warnings = [
        f"theme.txt의 {k} 값 '{v}'은 색 코드가 아니라서 기본값을 썼어요 (예: #7a3b34)"
        for k, v in given.items()
        if k in DEFAULT_THEME and not HEX_COLOR.match(v)
    ]
    valid = {k: v for k, v in given.items() if k in DEFAULT_THEME and HEX_COLOR.match(v)}
    return {**DEFAULT_THEME, **valid}, warnings


def _split_text(folder: Path, image_names: set[str]) -> tuple[dict[str, str], str]:
    path = folder / "text.txt"
    if not path.exists():
        return {}, ""
    captions: dict[str, str] = {}
    body: list[str] = []
    for line in read_text(path).splitlines():
        m = KEY_VALUE.match(line)
        if m and m.group(1) in image_names:
            captions = {**captions, m.group(1): m.group(2)}
        elif line.strip():
            body = [*body, line.strip()]
    return captions, "\n".join(body)


def _read_zone(folder: Path) -> tuple[ZoneContent, list[str]]:
    files = sorted((p for p in folder.iterdir() if p.is_file()), key=lambda p: p.name.lower())
    skipped: list[str] = []
    found: list[tuple[Path, int, int]] = []
    for p in files:
        if p.name.lower() in SILENT_FILES or p.name.startswith("."):
            continue
        if p.suffix.lower() not in IMAGE_EXTS:
            skipped = [*skipped, f"{folder.name}/{p.name}"]
            continue
        try:
            with Image.open(p) as im:
                found = [*found, (p, im.width, im.height)]
        except (UnidentifiedImageError, OSError):
            skipped = [*skipped, f"{folder.name}/{p.name}"]
    captions, body = _split_text(folder, {p.name for p, _, _ in found})
    images = tuple(ImageItem(p, w, h, captions.get(p.name, "")) for p, w, h in found)
    return ZoneContent(images, body), skipped


def read_project(project: Path, layout: dict) -> Project:
    project = Path(project)
    if not project.is_dir():
        raise NoImagesError(f"과제 폴더를 찾을 수 없어요: {project}")
    zones: dict[str, ZoneContent] = {}
    skipped: list[str] = []
    for zone_id, spec in layout["zones"].items():
        folder = project / spec["folder"]
        if not folder.is_dir():
            continue
        content, skip = _read_zone(folder)
        skipped = [*skipped, *skip]
        if content.images:
            zones = {**zones, zone_id: content}
    if not zones:
        raise NoImagesError(
            "과제 폴더에 넣을 그림(JPG·PNG)이 하나도 없어요. "
            "01_title, 05_siteplan 같은 영역 폴더 안에 그림을 넣어 주세요."
        )
    info_path = project / layout["zones"]["01"]["folder"] / "info.txt"
    info = _key_values(read_text(info_path)) if info_path.exists() else {}
    theme, warnings = _read_theme(project)
    return Project(info, theme, zones, tuple(skipped), tuple(warnings))
