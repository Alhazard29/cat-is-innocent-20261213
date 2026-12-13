#!/usr/bin/env python3
"""Write the entry image to the output directory.

The artwork ships beside this file as cat-innocent.jpg: a bold flat
illustration of an orange tabby sitting primly innocent while a trail
of teal pawprints leads from a tipped paint can straight to its one
teal-dipped front paw. The grader expects the picture at
/output/entry.png (a whole PNG or JPEG, at most 1 MiB and
1024x1024 pixels), so before copying we validate the shipped JPEG
against that gate, and afterwards we verify the written bytes match
the source exactly. Standard library only; deterministic; no
network, randomness, or clock.
"""

import hashlib
import os
import sys

MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024
# JPEG start-of-frame markers that carry dimensions (baseline,
# extended sequential, progressive; excluding DHT/JPG/DAC).
SOF_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
               0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jpeg_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) parsed from a JPEG's SOF segment."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        raise ValueError("not a JPEG (missing SOI marker)")
    if data[-2] != 0xFF or data[-1] != 0xD9:
        raise ValueError("truncated JPEG (missing EOI marker)")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG segment marker")
        marker = data[pos + 1]
        if marker in SOF_MARKERS:
            height = int.from_bytes(data[pos + 5:pos + 7], "big")
            width = int.from_bytes(data[pos + 7:pos + 9], "big")
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found before data
            break
        seg_len = int.from_bytes(data[pos + 2:pos + 4], "big")
        if seg_len < 2:
            raise ValueError("corrupt JPEG segment length")
        pos += 2 + seg_len
    raise ValueError("no JPEG start-of-frame segment found")


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "cat-innocent.jpg")
    with open(source, "rb") as fh:
        data = fh.read()

    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the 1 MiB gate")
    width, height = jpeg_dimensions(data)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(
            f"image is {width}x{height}, over the 1024x1024 gate")

    expected = hashlib.sha256(data).digest()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    with open(dest, "wb") as fh:
        fh.write(data)
    os.chmod(dest, 0o644)

    with open(dest, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != expected:
        raise ValueError("written entry.png does not match the source image")
    return 0


if __name__ == "__main__":
    sys.exit(main())
