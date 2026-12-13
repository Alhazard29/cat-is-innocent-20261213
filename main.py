#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

Validates the bundled illustration against the competition gates
(JPEG, at most 1024x1024, at most 1 MiB) and copies it byte for
byte to the output directory as entry.png.
"""

import hashlib
import os
import struct
import sys

MAX_DIMENSION = 1024
MAX_BYTES = 1024 * 1024
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "cat-innocent.jpg")


def jpeg_dimensions(data):
    """Return (width, height) from the first SOF segment, or None."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        return None
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            return None
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker == 0xDA:  # start of scan: no SOF found
            return None
        pos += 2 + length
    return None


def main():
    with open(SOURCE, "rb") as fh:
        data = fh.read()
    if not data.endswith(b"\xff\xd9"):
        sys.exit("source is not a complete JPEG (no EOI marker)")
    if len(data) > MAX_BYTES:
        sys.exit("source exceeds the 1 MiB gate")
    dims = jpeg_dimensions(data)
    if dims is None:
        sys.exit("could not read JPEG dimensions")
    width, height = dims
    if width == 0 or height == 0:
        sys.exit("source reports a zero dimension")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        sys.exit("source exceeds the 1024x1024 gate")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")
    with open(out_path, "wb") as fh:
        fh.write(data)
    os.chmod(out_path, 0o644)

    with open(out_path, "rb") as fh:
        written = fh.read()
    if hashlib.sha256(written).digest() != hashlib.sha256(data).digest():
        sys.exit("written output does not match the source image")
    print(f"entry.png written: {width}x{height}, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
