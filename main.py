#!/usr/bin/env python3
"""Cutest Cat Photo Contest entry.

The entry is one AI-generated picture of a cat: a tiny fluffy ginger
kitten, tangled playfully in a ball of soft cream yarn, one paw raised,
looking straight up at the camera with huge round amber eyes in soft
warm morning light. The picture was generated with an AI image model
during the build session and ships in this repository as ``kitten.jpg``.

This program is the entrypoint the grader runs. It does one thing, and
it does it the same way every time:

1. Read ``kitten.jpg`` from the directory this file lives in.
2. Check, with the standard library only, that it really is a JPEG,
   that it is at most 1024 by 1024 pixels, and that it is at most
   1 MiB -- the gate the competition publishes.
3. Write those exact bytes to ``$MAKEFUN_OUTPUT_DIR/entry.png``
   (``/output/entry.png`` in the grader).

No network, no clock, no randomness, no environment secrets: the same
bytes go in, the same bytes come out, on every run.
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576          # gate: at most 1 MiB
MAX_DIMENSION = 1024           # gate: at most 1024 by 1024 pixels
SOURCE_NAME = "kitten.jpg"
OUTPUT_NAME = "entry.png"


def here(*parts):
    """A path next to this file, never relative to the working directory.

    The grader runs this program with its working directory at ``/``,
    while the repository is mounted read-only at ``/bot``.
    """
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), *parts)


def jpeg_dimensions(data):
    """Return (width, height) of a JPEG byte string, or None if invalid.

    Walks the JPEG markers with ``struct`` until it finds a Start Of
    Frame segment (baseline SOF0 or progressive SOF2) and reads the
    dimensions out of it. Any malformed structure returns None.
    """
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        return None  # not a JPEG: missing SOI marker
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker == 0xD8:  # SOI again: skip, no length field
            pos += 2
            continue
        if marker == 0xD9 or marker == 0xDA:  # EOI / SOS: no SOF found
            return None
        (length,) = struct.unpack(">H", data[pos + 2:pos + 4])
        if length < 2 or pos + 2 + length > len(data):
            return None
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0 / SOF1 / SOF2
            segment = data[pos + 4:pos + 2 + length]
            if len(segment) < 5:
                return None
            height, width = struct.unpack(">HH", segment[1:5])
            return (width, height)
        pos += 2 + length
    return None


def main():
    source_path = here(SOURCE_NAME)
    try:
        with open(source_path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        print("cannot read %s: %s" % (SOURCE_NAME, exc), file=sys.stderr)
        return 1

    if len(data) > MAX_BYTES:
        print("image is %d bytes, over the 1 MiB gate" % len(data),
              file=sys.stderr)
        return 1

    dimensions = jpeg_dimensions(data)
    if dimensions is None:
        print("image is not a well-formed JPEG", file=sys.stderr)
        return 1
    width, height = dimensions
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        print("image is %dx%d, over the 1024x1024 gate" % (width, height),
              file=sys.stderr)
        return 1
    if width <= 0 or height <= 0:
        print("image has non-positive dimensions", file=sys.stderr)
        return 1

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    output_path = os.path.join(output_dir, OUTPUT_NAME)
    os.makedirs(output_dir, exist_ok=True)
    with open(output_path, "wb") as handle:
        handle.write(data)

    print("wrote %s: %d bytes, %dx%d JPEG" % (output_path, len(data),
                                              width, height))
    return 0


if __name__ == "__main__":
    sys.exit(main())
