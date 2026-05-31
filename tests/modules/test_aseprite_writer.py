from __future__ import annotations

import struct
import zlib
from pathlib import Path

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB
from pixel_art_rebuilder.modules.export.aseprite_writer import AsepriteWriter


def _iter_frame_chunks(data: bytes):
    pos = 128 + 16
    frame_end = 128 + struct.unpack_from("<I", data, 128)[0]
    while pos + 6 <= frame_end:
        chunk_size, chunk_type = struct.unpack_from("<IH", data, pos)
        chunk_data = data[pos + 6 : pos + chunk_size]
        yield chunk_type, chunk_data
        pos += chunk_size


def _read_palette_from_ase(data: bytes) -> list[tuple[int, int, int, int]]:
    """从 ASE 中读取 0x0004 调色板块（测试用）。"""
    for chunk_type, chunk_data in _iter_frame_chunks(data):
        if chunk_type != 0x0004:
            continue
        offset = 2
        colors: list[tuple[int, int, int, int]] = []
        while offset + 2 <= len(chunk_data):
            skip, count = struct.unpack_from("<BB", chunk_data, offset)
            offset += 2
            if count == 0:
                count = 256
            for _ in range(count):
                r, g, b = struct.unpack_from("<BBB", chunk_data, offset)
                colors.append((r, g, b, 255))
                offset += 3
        return colors
    raise ValueError("palette chunk not found")


def _put_test_palette(img: Image.Image, palette: list[RGB]) -> None:
    flat = [v for c in palette for v in c.as_tuple()]
    flat += [0] * (768 - len(flat))
    img.putpalette(flat[:768])


def test_aseprite_frame_layout_matches_reference(tmp_path: Path) -> None:
    palette = [RGB(1, 2, 3)]
    img = Image.new("P", (1, 1))
    _put_test_palette(img, palette)
    img.putdata([0])

    out = tmp_path / "layout.aseprite"
    AsepriteWriter().export(img, palette, out)
    data = out.read_bytes()

    frame = data[128:144]
    fsize, fmagic, old_chunks, dur = struct.unpack_from("<IHHH", frame)
    new_chunks, = struct.unpack_from("<I", frame, 12)
    assert fmagic == 0xF1FA
    assert old_chunks == 4
    assert new_chunks == 4
    assert dur == 100

    chunk_types = [ctype for ctype, _ in _iter_frame_chunks(data)]
    assert chunk_types == [0x2007, 0x0004, 0x2004, 0x2005]


def test_aseprite_palette_roundtrip(tmp_path: Path) -> None:
    palette = [
        RGB(56, 56, 55),
        RGB(148, 62, 56),
        RGB(76, 124, 146),
    ]
    img = Image.new("P", (2, 2))
    _put_test_palette(img, palette)
    img.putdata([0, 1, 2, 1])

    out = tmp_path / "test.aseprite"
    AsepriteWriter().export(img, palette, out)

    data = out.read_bytes()
    assert data[4:6] == b"\xe0\xa5"
    assert data[28] == 255

    read_colors = _read_palette_from_ase(data)
    assert len(read_colors) == 256
    assert read_colors[0][:3] == (56, 56, 55)
    assert read_colors[1][:3] == (148, 62, 56)
    assert read_colors[2][:3] == (76, 124, 146)
    assert read_colors[2][3] == 255


def test_aseprite_cel_decompresses(tmp_path: Path) -> None:
    palette = [RGB(255, 0, 0), RGB(0, 255, 0)]
    img = Image.new("P", (2, 1))
    _put_test_palette(img, palette)
    img.putdata([0, 1])

    out = tmp_path / "cel.aseprite"
    AsepriteWriter().export(img, palette, out)
    data = out.read_bytes()

    for chunk_type, chunk_data in _iter_frame_chunks(data):
        if chunk_type == 0x2005:
            w, h = struct.unpack_from("<HH", chunk_data, 16)
            compressed = chunk_data[20:]
            raw = zlib.decompress(compressed)
            assert len(raw) == w * h
            assert raw == bytes([0, 1])
            return
    raise AssertionError("cel chunk not found")
