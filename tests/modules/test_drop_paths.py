from __future__ import annotations

from pathlib import Path

import pytest

from pixel_art_rebuilder.modules.capture.drop_paths import (
    first_image_path,
    is_image_path,
    parse_plain_path,
    parse_uri_list,
    uri_to_local_path,
)


def test_uri_to_local_path_windows_drive():
    path = uri_to_local_path("file:///D:/Images/test.png")
    assert path == Path("D:/Images/test.png")


def test_parse_uri_list_skips_comments():
    text = "# comment\r\nfile:///C:/a.png\r\n\r\nfile:///C:/b.jpg"
    paths = parse_uri_list(text)
    assert paths == [Path("C:/a.png"), Path("C:/b.jpg")]


def test_parse_plain_path_windows():
    assert parse_plain_path("D:\\foo\\bar.png") == Path("D:\\foo\\bar.png")


def test_first_image_path(tmp_path):
    png = tmp_path / "a.png"
    png.write_bytes(b"\x89PNG\r\n")
    txt = tmp_path / "b.txt"
    txt.write_text("x")
    assert first_image_path([txt, png]) == png
    assert is_image_path(png)
