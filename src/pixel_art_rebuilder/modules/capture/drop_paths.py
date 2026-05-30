from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff"}


def is_image_path(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_SUFFIXES and path.is_file()


def parse_uri_list(text: str) -> list[Path]:
    """解析 text/uri-list（VS Code、浏览器等常用格式）。"""
    paths: list[Path] = []
    for line in text.replace("\r\n", "\n").split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        path = uri_to_local_path(line)
        if path is not None:
            paths.append(path)
    return paths


def uri_to_local_path(uri: str) -> Path | None:
    uri = uri.strip()
    if not uri:
        return None

    if uri.startswith("file:"):
        parsed = urlparse(uri)
        if parsed.netloc and parsed.netloc not in ("localhost", "."):
            # file://host/share/path（UNC）
            raw = f"//{parsed.netloc}{unquote(parsed.path)}"
        else:
            raw = unquote(parsed.path)
            if sys.platform == "win32" and raw.startswith("/") and len(raw) > 2 and raw[2] == ":":
                raw = raw[1:]
        return Path(raw)

    if _looks_like_path(uri):
        return Path(uri)
    return None


def parse_plain_path(text: str) -> Path | None:
    """解析 text/plain 中的单一路径（VS Code 也会写入无 file:// 前缀的路径）。"""
    for line in text.replace("\r\n", "\n").split("\n"):
        line = line.strip().strip('"')
        if not line or line.startswith("#"):
            continue
        if _looks_like_path(line):
            return Path(line)
    return None


def first_image_path(candidates: list[Path]) -> Path | None:
    for path in candidates:
        if is_image_path(path):
            return path
    return None


def _looks_like_path(text: str) -> bool:
    if not text or "://" in text:
        return False
    if sys.platform == "win32":
        if len(text) >= 2 and text[1] == ":" and text[0].isalpha():
            return True
        if text.startswith("\\\\"):
            return True
    return text.startswith(("/", "./", "../", "~"))
