#!/usr/bin/env python3
"""Look inside a Huawei watch face (.hwt), ours or someone else's, to study the format.

    python3 -B -m huawei_watch_gt.face_lab scan FILE_OR_URL

Prints the description, the header, every image (size, encoded length) and every element of the
layout. A file given by URL is read into memory and not saved: other people's faces are for study,
not for keeping or passing on.
"""
import struct
import sys
import urllib.request

from huawei_watch_gt import face_format as f

KINDS = {f.IMAGE: "image", f.HAND: "hand", f.TEXT: "text", f.DIGIT: "digit"}
VALUES = {f.STEPS: "steps", f.HEART_RATE: "heart rate", f.TEMPERATURE: "temperature", f.ALTITUDE: "altitude",
          f.BATTERY: "battery", 17: "date", 51: "month", 52: "weekday", 70: "day tens", 71: "day ones",
          f.HOUR_TENS: "hour tens", f.HOUR_ONES: "hour ones", f.MINUTE_TENS: "minute tens",
          f.MINUTE_ONES: "minute ones", f.SECOND_TENS: "second tens", f.SECOND_ONES: "second ones",
          150: "hour hand", 153: "minute hand", f.SECOND_HAND: "second hand", 157: "heart rate ratio",
          161: "steps ratio", 163: "battery ratio"}


def read(source):
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source) as r:
            return r.read()
    with open(source, "rb") as fh:
        return fh.read()


def scan(source):
    description, header, elements, images = f.read_hwt(read(source))
    print(description.strip())
    print("header:", {k: (v.hex(" ") if isinstance(v, bytes) else v) for k, v in header.items()})
    for i, blob in enumerate(images):
        magic, fmt, w, h = struct.unpack("<HHHH", blob[:8])
        print(f"  image {f.name(i)}: {w} x {h}, format {fmt:04x}, {len(blob)} bytes")
    for kind, fields in elements:
        names = fields.pop("names", None)
        value = fields.get({f.DIGIT: 3, f.TEXT: 8, f.HAND: 10}.get(kind, -1))
        label = f" ({VALUES.get(value, '?')})" if value is not None else ""
        print(f"  {KINDS.get(kind, kind)}{label}: {fields}" + (f" images {names}" if names else ""))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "scan":
        sys.exit(__doc__)
    scan(sys.argv[2])
