"""Android aapt/aapt2-compatible compiled 9-patch (.9.png) npTc encoder & verifier.

Huawei EMUI 12 requires all .9.png assets inside .hwt archives to be binary-compiled
with an embedded 'npTc' (Res_png_9patch) PNG chunk and NO 1px black guide border.
We also optionally emit uncompiled 1px-bordered source files for Huawei Theme Studio.
"""

from __future__ import annotations

import io
import os
import struct
import zlib
from typing import Iterable, Tuple

import numpy as np
from PIL import Image

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
NO_COLOR = 0x00000001
TRANSPARENT_COLOR = 0x00000000


def _segment_bounds(divs: list[int], total: int) -> list[int]:
    bounds: list[int] = []
    if not divs or divs[0] > 0:
        bounds.append(0)
    bounds.extend(divs)
    if not divs or divs[-1] < total:
        bounds.append(total)
    return bounds


def _compute_region_colors(
    arr: np.ndarray, x_divs: list[int], y_divs: list[int]
) -> list[int]:
    h, w, _ = arr.shape
    xb = _segment_bounds(x_divs, w)
    yb = _segment_bounds(y_divs, h)
    colors: list[int] = []
    for yi in range(len(yb) - 1):
        y0, y1 = yb[yi], yb[yi + 1]
        for xi in range(len(xb) - 1):
            x0, x1 = xb[xi], xb[xi + 1]
            region = arr[y0:y1, x0:x1]
            if region.size == 0:
                colors.append(TRANSPARENT_COLOR)
                continue
            alpha = region[:, :, 3]
            if np.all(alpha == 0):
                colors.append(TRANSPARENT_COLOR)
                continue
            first = region[0, 0]
            if np.all(region == first):
                r, g, b, a = (int(first[0]), int(first[1]), int(first[2]), int(first[3]))
                argb = ((a & 0xFF) << 24) | ((r & 0xFF) << 16) | ((g & 0xFF) << 8) | (b & 0xFF)
                colors.append(NO_COLOR if argb == NO_COLOR else argb)
            else:
                colors.append(NO_COLOR)
    return colors


def build_nptc_payload(
    image: Image.Image,
    x_divs: Iterable[int],
    y_divs: Iterable[int],
    padding: Tuple[int, int, int, int],
) -> bytes:
    """Build big-endian Android Res_png_9patch binary payload for the 'npTc' chunk.

    padding: (left, right, top, bottom) in pixels.
    """
    rgba = image.convert("RGBA")
    w, h = rgba.size
    xd = [int(v) for v in x_divs]
    yd = [int(v) for v in y_divs]
    if len(xd) < 2 or len(xd) % 2 != 0:
        raise ValueError(f"x_divs must have an even count >= 2, got {xd}")
    if len(yd) < 2 or len(yd) % 2 != 0:
        raise ValueError(f"y_divs must have an even count >= 2, got {yd}")
    if any(v < 0 or v > w for v in xd) or xd != sorted(xd) or len(set(xd)) != len(xd):
        raise ValueError(f"Invalid x_divs {xd} for width {w}")
    if any(v < 0 or v > h for v in yd) or yd != sorted(yd) or len(set(yd)) != len(yd):
        raise ValueError(f"Invalid y_divs {yd} for height {h}")

    pad_l, pad_r, pad_t, pad_b = (int(p) for p in padding)
    arr = np.asarray(rgba, dtype=np.uint8)
    colors = _compute_region_colors(arr, xd, yd)

    # 32-byte Res_png_9patch header matching AOSP ResourceTypes.h / deviceToFile()
    header = struct.pack(
        ">BBBBIIiiiiI",
        0,              # wasDeserialized = false
        len(xd),        # numXDivs
        len(yd),        # numYDivs
        len(colors),    # numColors
        0,              # xDivsOffset (0 in serialized file form)
        0,              # yDivsOffset
        pad_l,
        pad_r,
        pad_t,
        pad_b,
        0,              # colorsOffset
    )
    body = (
        struct.pack(f">{len(xd)}i", *xd)
        + struct.pack(f">{len(yd)}i", *yd)
        + struct.pack(f">{len(colors)}I", *colors)
    )
    return header + body


def _make_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def save_compiled_ninepatch(
    image: Image.Image,
    out_path: str,
    x_divs: Iterable[int],
    y_divs: Iterable[int],
    padding: Tuple[int, int, int, int] | None = None,
    source_out_path: str | None = None,
) -> None:
    """Save an Android binary-compiled .9.png containing a valid 'npTc' chunk.

    Optionally also write an uncompiled 1px guide-bordered .9.png for Huawei Theme Studio.
    """
    rgba = image.convert("RGBA")
    w, h = rgba.size
    xd = [int(v) for v in x_divs]
    yd = [int(v) for v in y_divs]
    if padding is None:
        padding = (xd[0], w - xd[-1], yd[0], h - yd[-1])

    nptc_payload = build_nptc_payload(rgba, xd, yd, padding)
    nptc_chunk = _make_png_chunk(b"npTc", nptc_payload)

    buf = io.BytesIO()
    rgba.save(buf, format="PNG", optimize=True)
    raw = buf.getvalue()
    if not raw.startswith(PNG_SIGNATURE):
        raise RuntimeError("Pillow did not produce a valid PNG signature")

    # Parse PNG chunks and insert npTc immediately before the first IDAT chunk
    out = bytearray(PNG_SIGNATURE)
    pos = len(PNG_SIGNATURE)
    inserted = False
    while pos < len(raw):
        length = struct.unpack(">I", raw[pos : pos + 4])[0]
        ctype = raw[pos + 4 : pos + 8]
        chunk_end = pos + 12 + length
        if ctype == b"IDAT" and not inserted:
            out.extend(nptc_chunk)
            inserted = True
        if ctype != b"npTc":
            out.extend(raw[pos:chunk_end])
        pos = chunk_end

    if not inserted:
        raise RuntimeError("PNG had no IDAT chunk")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(out)

    if source_out_path:
        save_uncompiled_ninepatch(rgba, source_out_path, xd, yd, padding)


def save_uncompiled_ninepatch(
    image: Image.Image,
    out_path: str,
    x_divs: list[int],
    y_divs: list[int],
    padding: Tuple[int, int, int, int],
) -> None:
    """Save a standard draw9patch / Huawei Theme Studio source .9.png with 1px black guides."""
    rgba = image.convert("RGBA")
    w, h = rgba.size
    canvas = Image.new("RGBA", (w + 2, h + 2), (0, 0, 0, 0))
    canvas.paste(rgba, (1, 1))
    px = canvas.load()
    black = (0, 0, 0, 255)

    for i in range(0, len(x_divs), 2):
        for x in range(x_divs[i], x_divs[i + 1]):
            px[x + 1, 0] = black
    for i in range(0, len(y_divs), 2):
        for y in range(y_divs[i], y_divs[i + 1]):
            px[0, y + 1] = black

    pad_l, pad_r, pad_t, pad_b = padding
    for x in range(max(0, pad_l), min(w, w - pad_r)):
        px[x + 1, h + 1] = black
    for y in range(max(0, pad_t), min(h, h - pad_b)):
        px[w + 1, y + 1] = black

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.save(out_path, format="PNG", optimize=True)


def verify_compiled_ninepatch(data: bytes) -> dict:
    """Validate PNG chunk CRCs and parse the binary Android 'npTc' chunk."""
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("Invalid PNG signature")
    pos = len(PNG_SIGNATURE)
    width = height = 0
    nptc: bytes | None = None
    chunk_count = 0

    while pos < len(data):
        if pos + 12 > len(data):
            raise ValueError("Truncated PNG chunk header")
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        cdata = data[pos + 8 : pos + 8 + length]
        crc_file = struct.unpack(">I", data[pos + 8 + length : pos + 12 + length])[0]
        crc_calc = zlib.crc32(ctype + cdata) & 0xFFFFFFFF
        if crc_file != crc_calc:
            raise ValueError(f"CRC mismatch in chunk {ctype!r}")
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", cdata[:8])
        elif ctype == b"npTc":
            nptc = cdata
        chunk_count += 1
        pos += 12 + length

    if nptc is None:
        raise ValueError("Missing compiled 'npTc' chunk")
    if len(nptc) < 32:
        raise ValueError(f"npTc chunk too short: {len(nptc)} bytes")

    was_deser, nx_d, ny_d, n_col, _xo, _yo, pl, pr, pt, pb, _co = struct.unpack(
        ">BBBBIIiiiiI", nptc[:32]
    )
    expected_len = 32 + 4 * (nx_d + ny_d + n_col)
    if len(nptc) != expected_len:
        raise ValueError(f"npTc length mismatch: got {len(nptc)}, expected {expected_len}")

    offset = 32
    x_divs = list(struct.unpack(f">{nx_d}i", nptc[offset : offset + 4 * nx_d]))
    offset += 4 * nx_d
    y_divs = list(struct.unpack(f">{ny_d}i", nptc[offset : offset + 4 * ny_d]))
    offset += 4 * ny_d
    colors = list(struct.unpack(f">{n_col}I", nptc[offset : offset + 4 * n_col]))

    xb = _segment_bounds(x_divs, width)
    yb = _segment_bounds(y_divs, height)
    if (len(xb) - 1) * (len(yb) - 1) != n_col:
        raise ValueError("npTc color region count does not match x/y divisions")
    if any(v < 0 or v > width for v in x_divs) or any(v < 0 or v > height for v in y_divs):
        raise ValueError("npTc stretch division out of image bounds")

    return {
        "width": width,
        "height": height,
        "wasDeserialized": was_deser,
        "xDivs": x_divs,
        "yDivs": y_divs,
        "padding": [pl, pr, pt, pb],
        "numColors": n_col,
        "chunks": chunk_count,
    }
