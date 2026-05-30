from __future__ import annotations

from PIL import Image

from pixel_art_rebuilder.modules.export.png_writer import PngWriter


def test_png_writer_exports_rgb(tmp_path):
    img = Image.new("RGB", (3, 2), (255, 0, 0))
    path = tmp_path / "out.png"
    PngWriter().export(img, path)
    loaded = Image.open(path)
    assert loaded.size == (3, 2)
    assert loaded.mode == "RGB"


def test_png_writer_converts_indexed(tmp_path):
    img = Image.new("P", (2, 1))
    img.putpalette([0, 0, 0, 255, 255, 255] + [0] * 762)
    img.putdata([1, 0])

    path = tmp_path / "indexed.png"
    PngWriter().export(img, path)
    loaded = Image.open(path)
    assert loaded.mode == "RGB"
    assert loaded.size == (2, 1)
