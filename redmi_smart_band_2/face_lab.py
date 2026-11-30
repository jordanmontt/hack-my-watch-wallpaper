#!/usr/bin/env python3
"""Look inside official watch faces from Xiaomi's public store, without saving them.

Run from the top folder of the repository:

    python3 -B -m redmi_smart_band_2.face_lab list 269210001 269210130     # which IDs exist
    python3 -B -m redmi_smart_band_2.face_lab head 269210023               # first bytes, wrapped and unwrapped
    python3 -B -m redmi_smart_band_2.face_lab scan 269210023 269210008     # widget table of each face
    python3 -B -m redmi_smart_band_2.face_lab art 269210023 0x30484 26 36 7   # one image as text (offset w h [frame])

Add `--model miwear.watch.n66gl` (before the command) for another Xiaomi device; the default is the
Redmi Smart Band 2. Files are fetched into memory and treated as data: nothing is written to disk.

`scan` and `art` know the Redmi Smart Band 2 layout (see FORMAT.md). For another device, start
with `list` and `head` (see ../docs/new-device.md).
"""
import json
import struct
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from redmi_smart_band_2.face_format import ENTRY, FLAGS_AT, H, NAMES, TITLE_AT, TITLE_LENGTH_AT, W

API = "https://watch-appstore.iot.mi.com/api/watchface/prize/detail?model={model}&id={id}"
MODEL = "mijia.watch.m69gl"
CDN_HOSTS = ("xiaomiwear.com", "mi-img.com", "xiaomi.com", "mi.com")   # only fetch files from Xiaomi
WRAPPER = b"\xaf\xaf\xaf\x02"


# ---------------------------------------------------------------- store
def detail(face_id):
    url = API.format(model=urllib.parse.quote(MODEL), id=urllib.parse.quote(str(face_id)))
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)["data"]


def fetch(face_id):
    """-> (store record, file bytes). Built-in faces have a PNG here, not a face file."""
    d = detail(face_id)
    host = urllib.parse.urlparse(d["config_file"]).hostname or ""
    if not host.endswith(CDN_HOSTS):
        raise SystemExit(f"unexpected download host {host!r}")
    with urllib.request.urlopen(d["config_file"], timeout=60) as r:
        data = r.read()
    return d, data


# ---------------------------------------------------------------- wrapper (AF AF AF 02)
def lzo1x(src):
    """LZO1X decompressor, the same state machine as lzo1x_decompress_safe."""
    out = bytearray()
    ip = 0

    def copy_match(dist, n):
        pos = len(out) - dist
        if pos < 0:
            raise ValueError("match before start of block")
        for _ in range(n):
            out.append(out[pos])
            pos += 1

    def literals(n):
        nonlocal ip
        out.extend(src[ip:ip + n])
        ip += n

    def extended(t, base):
        nonlocal ip
        while src[ip] == 0:
            t += 255
            ip += 1
        t += base + src[ip]
        ip += 1
        return t

    t = src[ip]
    state = "run"
    if t > 17:
        ip += 1
        t -= 17
        if t < 4:
            state = "trailing"
        else:
            literals(t)
            state = "after_run"
    while True:
        if state == "run":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
                continue
            if t == 0:
                t = extended(t, 15)
            literals(t + 3)
            state = "after_run"
        if state == "after_run":
            t = src[ip]
            ip += 1
            if t >= 16:
                state = "match"
            else:
                copy_match(1 + 0x800 + (t >> 2) + (src[ip] << 2), 3)
                ip += 1
                state = "match_done"
        if state == "match":
            if t >= 64:
                copy_match(1 + ((t >> 2) & 7) + (src[ip] << 3), (t >> 5) + 1)
                ip += 1
            elif t >= 32:
                t &= 31
                if t == 0:
                    t = extended(t, 31)
                copy_match(1 + ((src[ip] | src[ip + 1] << 8) >> 2), t + 2)
                ip += 2
            elif t >= 16:
                dist = (t & 8) << 11
                t &= 7
                if t == 0:
                    t = extended(t, 7)
                dist += (src[ip] | src[ip + 1] << 8) >> 2
                ip += 2
                if dist == 0:
                    return bytes(out)                           # end marker
                copy_match(dist + 0x4000, t + 2)
            else:
                copy_match(1 + (t >> 2) + (src[ip] << 2), 2)
                ip += 1
            state = "match_done"
        if state == "match_done":
            t = src[ip - 2] & 3
            state = "run" if t == 0 else "trailing"
        if state == "trailing":
            literals(t)
            t = src[ip]
            ip += 1
            state = "match"


def unwrap(data):
    """Store files are usually wrapped: magic, plain size, checksum, packed size, checksum, zero,
    block count, one u16 per block (bit 15 = compressed, rest = size), then LZO1X blocks of 4096 bytes."""
    if data[:4] != WRAPPER:
        return data
    plain_size, _, _, _, _, count = struct.unpack_from("<IIIIIH", data, 4)
    sizes = struct.unpack_from(f"<{count}H", data, 0x1A)
    at = 0x1A + 2 * count
    out = bytearray()
    for s in sizes:
        block = data[at:at + (s & 0x7FFF)]
        out += lzo1x(block) if s & 0x8000 else block
        at += s & 0x7FFF
    assert at == len(data) and len(out) == plain_size, "wrapper does not add up"
    return bytes(out)


# ---------------------------------------------------------------- Redmi Smart Band 2 layout
def entries(raw):
    """Find table entries: x, y, w, h (u16 BE), image count (u8), offset (u32 BE) whose images fit the file."""
    found, p, first = [], FLAGS_AT, len(raw)
    while p + 13 <= min(first, len(raw)):
        x, y, w, h, n, off = struct.unpack_from(ENTRY, raw, p)
        if (0 < w and x + w <= W and 0 < h and y + h <= H and n and 0x100 < off
                and off + w * h * 2 * n <= len(raw)):
            found.append((p, x, y, w, h, n, off))
            first = min(first, off)
            p += 13
        else:
            p += 1
    return found, first


def pixel(raw, at):
    v, = struct.unpack_from(">H", raw, at)
    return (v >> 11) * 8, ((v >> 5) & 63) * 4, (v & 31) * 8


# ---------------------------------------------------------------- commands
def hexdump(data, start, length):
    for at in range(start, min(len(data), start + length), 16):
        row = data[at:at + 16]
        print(f"{at:06x}  {row.hex(' '):47s}  {''.join(chr(c) if 32 <= c < 127 else '.' for c in row)}")


def cmd_list(first, last):
    def one(i):
        try:
            d = detail(i)
            return i, d.get("display_name", ""), d.get("file_size", 0)
        except Exception as e:                                  # network hiccup: report, keep going
            return i, f"error: {e}", 0
    with ThreadPoolExecutor(6) as pool:
        for i, name, size in pool.map(one, range(int(first), int(last) + 1)):
            if name:
                print(i, repr(name), size)


def cmd_head(face_id, length="256"):
    d, data = fetch(face_id)
    print(d["display_name"], len(data), "bytes as served")
    hexdump(data, 0, 64)
    raw = unwrap(data)
    if raw is not data:
        print("unwrapped:", len(raw), "bytes")
        hexdump(raw, 0, int(length, 0))


def cmd_scan(*face_ids):
    for face_id in face_ids:
        d, data = fetch(face_id)
        raw = unwrap(data)
        title = raw[TITLE_AT:TITLE_AT + raw[TITLE_LENGTH_AT]].decode(errors="replace")
        print(f"=== {face_id} {title!r}: {len(data)} bytes served, {len(raw)} plain, wrapped={raw is not data}")
        print("  head :", raw[:20].decode(errors="replace"))
        print("  flags:", raw[FLAGS_AT:FLAGS_AT + 26].hex(" "))
        found, first = entries(raw)
        for p, x, y, w, h, n, off in found:
            print(f"  @{p:#05x} {NAMES.get(p, '?'):18s} x={x:3d} y={y:3d} {w:3d}x{h:<3d} images={n:2d} at {off:#07x}")
        print(f"  first image at {first:#x}")


def cmd_art(face_id, offset, w, h, frame="0"):
    _, data = fetch(face_id)
    raw = unwrap(data)
    w, h = int(w), int(h)
    base = int(offset, 0) + int(frame) * w * h * 2
    for y in range(0, h, 2):                                    # every other row: characters are tall
        row = ""
        for x in range(w):
            r, g, b = pixel(raw, base + 2 * (y * w + x))
            row += " .:*#"[min(4, int((0.3 * r + 0.59 * g + 0.11 * b) / 52))]
        print(row)


COMMANDS = {"list": cmd_list, "head": cmd_head, "scan": cmd_scan, "art": cmd_art}

if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--model"]:
        MODEL, args = args[1], args[2:]
    if not args or args[0] not in COMMANDS:
        raise SystemExit(__doc__)
    COMMANDS[args[0]](*args[1:])
