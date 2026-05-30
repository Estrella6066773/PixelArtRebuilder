from __future__ import annotations

import struct
import zlib
from pathlib import Path

from PIL import Image

from pixel_art_rebuilder.interfaces.types import RGB

ASE_PALETTE_SIZE = 256


def _pack_string(text: str) -> bytes:
    encoded = text.encode("utf-8")
    return struct.pack("<H", len(encoded)) + encoded


def _make_chunk(chunk_type: int, data: bytes) -> bytes:
    size = len(data) + 6
    return struct.pack("<IH", size, chunk_type) + data


def _pad_palette(palette: list[RGB]) -> list[RGB]:
    if len(palette) > ASE_PALETTE_SIZE:
        raise ValueError(f"色卡不能超过 {ASE_PALETTE_SIZE} 色")
    padded = list(palette)
    while len(padded) < ASE_PALETTE_SIZE:
        padded.append(RGB(0, 0, 0))
    return padded


class AsepriteWriter:
    """将索引色 PIL 图像写出为单帧 .aseprite 文件。"""

    def export(
        self,
        image: Image.Image,
        palette: list[RGB],
        path: Path,
        *,
        name: str = "restored",
    ) -> None:
        if image.mode != "P":
            raise ValueError("导出图像必须是索引色模式 (mode='P')")
        if not palette:
            raise ValueError("色卡不能为空")

        width, height = image.size
        indices = list(image.get_flattened_data())
        full_palette = _pad_palette(palette)

        header = self._build_header(width, height)
        frame = self._build_frame(
            width=width,
            height=height,
            layer_name=name,
            palette=full_palette,
            indices=indices,
        )
        body = frame
        file_size = len(header) + len(body)
        header = struct.pack("<I", file_size) + header[4:]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(header + body)

    def _build_header(self, width: int, height: int) -> bytes:
        buf = bytearray(128)
        struct.pack_into("<I", buf, 0, 0)
        struct.pack_into("<H", buf, 4, 0xA5E0)
        struct.pack_into("<H", buf, 6, 1)
        struct.pack_into("<H", buf, 8, width)
        struct.pack_into("<H", buf, 10, height)
        struct.pack_into("<H", buf, 12, 8)
        struct.pack_into("<I", buf, 14, 1)
        struct.pack_into("<H", buf, 18, 100)
        buf[20:28] = b"\x00" * 8
        buf[28] = 255
        struct.pack_into("<H", buf, 32, 0)
        buf[34] = 1
        buf[35] = 1
        return bytes(buf)

    def _build_frame(
        self,
        *,
        width: int,
        height: int,
        layer_name: str,
        palette: list[RGB],
        indices: list[int],
    ) -> bytes:
        chunks: list[bytes] = []
        chunks.append(self._palette_chunk_new(palette))
        chunks.append(self._palette_chunk_old(palette))
        chunks.append(self._layer_chunk(layer_name))
        chunks.append(self._cel_chunk(width, height, indices))

        chunks_data = b"".join(chunks)
        frame_header = bytearray(16)
        frame_size = 16 + len(chunks_data)
        struct.pack_into("<I", frame_header, 0, frame_size)
        struct.pack_into("<H", frame_header, 4, 0xF1FA)
        struct.pack_into("<H", frame_header, 6, 0xFFFF)
        struct.pack_into("<H", frame_header, 8, 100)
        struct.pack_into("<I", frame_header, 12, len(chunks))
        return bytes(frame_header) + chunks_data

    def _palette_chunk_new(self, palette: list[RGB]) -> bytes:
        n = len(palette)
        data = bytearray()
        data += struct.pack("<III", n, 0, n - 1)
        data += b"\x00" * 8
        for color in palette:
            data += struct.pack("<HBBBB", 0, color.r, color.g, color.b, 255)
        return _make_chunk(0x2019, bytes(data))

    def _palette_chunk_old(self, palette: list[RGB]) -> bytes:
        data = bytearray()
        data += struct.pack("<H", 1)
        data += struct.pack("<BB", 0, 0)
        for color in palette:
            data += struct.pack("<BBB", color.r, color.g, color.b)
        return _make_chunk(0x0004, bytes(data))

    def _layer_chunk(self, name: str) -> bytes:
        data = bytearray()
        data += struct.pack("<HHHHHHB", 3, 0, 0, 0, 0, 0, 255)
        data += b"\x00" * 3
        data += _pack_string(name)
        return _make_chunk(0x2004, bytes(data))

    def _cel_chunk(self, width: int, height: int, indices: list[int]) -> bytes:
        raw = bytes(indices)
        compressed = zlib.compress(raw)
        cel = bytearray()
        cel += struct.pack("<HhhBHh", 0, 0, 0, 255, 2, 0)
        cel += b"\x00" * 5
        cel += struct.pack("<HH", width, height)
        cel += compressed
        return _make_chunk(0x2005, bytes(cel))
