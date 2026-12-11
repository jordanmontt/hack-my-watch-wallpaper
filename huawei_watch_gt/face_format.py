"""The Huawei Watch GT 2 (46 mm) face format, `.hwt`, as far as it is understood: write a face and
read one back. FORMAT.md describes the format and where each fact comes from.

A `.hwt` is a zip: `description.xml`, `preview/cover.jpg` and `com.huawei.watchface`, the face
itself. Gadgetbridge sends only `com.huawei.watchface` to the watch. That file is:

    u16 layout version (1) | u16 layout length | u32 table length | u32 data length | u32 0
    layout     protobuf records, one per element on screen
    table      (u32 offset, u32 length) per image, offsets from the start of the data
    data       8-byte marker, then the images

Images are BGRA with straight alpha, compressed with a run-length code on 32-bit words.
"""
import io
import math
import struct
import zipfile

import drawing as d

W = H = 454
SCREEN = "HWHD02"                 # Gadgetbridge's code for 454 x 454
DESCRIPTION_VERSION = "2.5.1"     # Huawei accepts 2.5 to 2.7 on the GT 2 46 mm; Gadgetbridge ignores it
LAYOUT_VERSION = 1                # the layout below; newer watches also read version 2
MARKER = bytes.fromhex("5555555501000001")
THUMBNAIL = 250                   # image "001": the face as the watch lists it

# Element types of the version 1 layout (field 1 of an element)
IMAGE, HAND, TEXT, DIGIT = 0, 1, 3, 6

# Values the watch fills in (Huawei's value codes)
STEPS, HEART_RATE, TEMPERATURE, ALTITUDE, BATTERY = 0, 2, 4, 8, 9
HOUR_TENS, HOUR_ONES, MINUTE_TENS, MINUTE_ONES, SECOND_TENS, SECOND_ONES = 59, 60, 61, 62, 63, 64
SECOND_HAND = 154

# Text fonts seen on 454 x 454 faces, with the text height they were given
FONT_18, FONT_20, FONT_25 = 134, 135, 138
LEFT, CENTER, RIGHT = 0, 1, 2

# ---------------------------------------------------------------- images
IMAGE_MAGIC, BGRA = 0x2345, 0x8888
RUN = 0x23456789                  # escape word: RUN, pixel, count


def encode_image(c):
    """A canvas as the watch's image: header, then BGRA words with runs of 4 or more compressed."""
    words = []
    for r, g, b, a in c.px:
        a8 = round(a * 255)
        words.append(0 if a8 == 0 else (a8 << 24) | (round(r * 255) << 16) | (round(g * 255) << 8) | round(b * 255))
    out = [struct.pack("<HHHH", IMAGE_MAGIC, BGRA, c.w, c.h)]
    i = 0
    while i < len(words):
        j = i
        while j < len(words) and words[j] == words[i]:
            j += 1
        if j - i >= 4 or words[i] == RUN:        # a literal equal to the escape word must be a run
            out.append(struct.pack("<III", RUN, words[i], j - i))
        else:
            out.append(struct.pack(f"<{j - i}I", *words[i:j]))
        i = j
    return b"".join(out)


def decode_image(blob):
    magic, fmt, w, h = struct.unpack("<HHHH", blob[:8])
    if (magic, fmt) != (IMAGE_MAGIC, BGRA):
        raise ValueError(f"unknown image header {blob[:4].hex()}")
    words = struct.unpack(f"<{(len(blob) - 8) // 4}I", blob[8:])
    px, i = [], 0
    while i < len(words):
        if words[i] == RUN:
            px += [words[i + 1]] * words[i + 2]
            i += 3
        else:
            px.append(words[i])
            i += 1
    if len(px) != w * h:
        raise ValueError(f"image has {len(px)} pixels, header says {w} x {h}")
    c = d.Canvas(w, h)
    c.px = [[(p >> 16 & 255) / 255, (p >> 8 & 255) / 255, (p & 255) / 255, (p >> 24) / 255] for p in px]
    return c


# ---------------------------------------------------------------- protobuf
def _varint(n):
    out = bytearray()
    while True:
        b, n = n & 0x7F, n >> 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def pb(field, value):
    """One protobuf field: int as varint, float as 32-bit, bytes/str as length-delimited."""
    if isinstance(value, float):
        return _varint(field << 3 | 5) + struct.pack("<f", value)
    if isinstance(value, int):
        return _varint(field << 3) + _varint(value)
    if isinstance(value, str):
        value = value.encode()
    return _varint(field << 3 | 2) + _varint(len(value)) + value


def pb_fields(b):
    """Decode protobuf bytes into a list of (field, value); length-delimited values stay bytes."""
    out, i = [], 0
    while i < len(b):
        key, i = _read_varint(b, i)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, i = _read_varint(b, i)
        elif wire == 2:
            n, i = _read_varint(b, i)
            value, i = b[i:i + n], i + n
        elif wire == 5:
            value, i = struct.unpack("<f", b[i:i + 4])[0], i + 4
        else:
            raise ValueError(f"protobuf wire type {wire} at byte {i}")
        out.append((field, value))
    return out


def _read_varint(b, i):
    n = shift = 0
    while True:
        c = b[i]
        i += 1
        n |= (c & 0x7F) << shift
        shift += 7
        if c < 0x80:
            return n, i


# ---------------------------------------------------------------- layout elements (version 1)
def image_element(name, x, y):
    return pb(1, IMAGE) + pb(2, pb(1, name) + pb(2, x) + pb(3, y))


def digit_element(value, x, y, names):
    """One digit position: the watch shows names[digit] with its top-left corner at (x, y)."""
    slots = b"".join(pb(i + 1, names[i] if i < len(names) else "") for i in range(15))
    return pb(1, DIGIT) + pb(8, pb(1, x) + pb(2, y) + pb(3, value) + pb(4, 5) + pb(10, slots))


def text_element(value, rect, color, font=FONT_25, align=CENTER):
    """A number the watch writes with its own font inside rect = (x, y, w, h)."""
    x, y, w, h = rect
    r, g, b = color
    return pb(1, TEXT) + pb(5, pb(1, x) + pb(2, y) + pb(3, w) + pb(4, h) + pb(5, r) + pb(6, g) + pb(7, b)
                         + pb(8, value) + pb(9, 0) + pb(10, align) + pb(11, font) + pb(12, 255))


def hand_element(name, rect, pivot, value, start=0.0, end=360.0):
    """An image turned around the centre of rect; pivot is the point of the image put on that centre."""
    x, y, w, h = rect
    return pb(1, HAND) + pb(3, pb(1, name) + pb(2, x) + pb(3, y) + pb(4, w) + pb(5, h) + pb(6, pivot[0])
                         + pb(7, pivot[1]) + pb(8, float(start)) + pb(9, float(end)) + pb(10, value))


def layout(elements, title):
    """Each element is stored with the face's title twice, as in every face looked at."""
    return b"".join(pb(1, e) + pb(2, title) + pb(3, title) for e in elements)


def watchface_bin(elements, images, title):
    """The file the watch reads. `images` are canvases; the first is "001", the thumbnail."""
    blobs = [encode_image(c) for c in images]
    lay = layout(elements, title)
    table, pos = b"", len(MARKER)
    for blob in blobs:
        table += struct.pack("<II", pos, len(blob))
        pos += len(blob)
    data = MARKER + b"".join(blobs)
    return struct.pack("<HHIII", LAYOUT_VERSION, len(lay), len(table), len(data), 0) + lay + table + data


def name(i):
    """Images are named by their place in the table, from "001"."""
    return f"{i + 1:03d}"


DESCRIPTION = """<?xml version="1.0" encoding="UTF-8"?>
<HwTheme>
  <title>{title}</title>
  <title-cn>{title}</title-cn>
  <author>{author}</author>
  <designer>{author}</designer>
  <screen>{screen}</screen>
  <version>{version}</version>
  <font>Default</font>
  <font-cn>Default</font-cn>
  <briefinfo/>
</HwTheme>
"""


def hwt(title, author, face_bin, cover_png):
    """The file to install. The cover is a PNG under the name cover.jpg: Gadgetbridge only shows it,
    and Android reads the picture by its content, not its name."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("description.xml", DESCRIPTION.format(title=title, author=author, screen=SCREEN,
                                                         version=DESCRIPTION_VERSION))
        z.writestr("preview/cover.jpg", cover_png)
        z.writestr("com.huawei.watchface", face_bin)
    return out.getvalue()


# ---------------------------------------------------------------- reading a face back
def read_hwt(data):
    """(description text, header, elements, images) of a .hwt; elements are decoded dicts."""
    z = zipfile.ZipFile(io.BytesIO(data))
    description = z.read("description.xml").decode("utf-8-sig")
    face = z.read("com.huawei.watchface")
    if face[:2] == b"PK":                                  # older faces: a zip holding watchface.bin
        face = zipfile.ZipFile(io.BytesIO(face)).read("watchface.bin")
    return (description,) + read_bin(face)


def read_bin(face):
    version, lay_len, table_len, data_len, zero = struct.unpack("<HHIII", face[:16])
    if 16 + lay_len + table_len + data_len != len(face):
        raise ValueError("header lengths do not add up to the file size")
    lay = face[16:16 + lay_len]
    table = face[16 + lay_len:16 + lay_len + table_len]
    data = face[16 + lay_len + table_len:]
    images = []
    for k in range(table_len // 8):
        offset, length = struct.unpack("<II", table[k * 8:k * 8 + 8])
        images.append(data[offset:offset + length])
    elements = []
    for field, value in pb_fields(lay):
        if field == 1:
            e = dict(pb_fields(value))
            kind = e[1]
            body = {IMAGE: 2, HAND: 3, TEXT: 5, DIGIT: 8}.get(kind)
            fields = dict(pb_fields(e[body])) if body else {}
            if kind == DIGIT:
                fields["names"] = [v.decode() for _, v in pb_fields(fields.pop(10))]
            if kind in (IMAGE, HAND):
                fields[1] = fields[1].decode()
            elements.append((kind, fields))
    header = {"version": version, "layout": lay_len, "table": table_len, "data": data_len, "zero": zero,
              "marker": data[:8]}
    return header, elements, images


SAMPLE = {HOUR_TENS: 1, HOUR_ONES: 0, MINUTE_TENS: 0, MINUTE_ONES: 8, SECOND_TENS: 3, SECOND_ONES: 6,
          STEPS: "8432", HEART_RATE: "80", TEMPERATURE: "25", ALTITUDE: "1000", BATTERY: "80",
          SECOND_HAND: 36 / 60}


def redraw(elements, images, values=SAMPLE):
    """Draw a face from its file the way the watch is understood to: images, digits, hands, and
    numbers in a stand-in font (the watch uses its own)."""
    c = d.Canvas(W, H, (0, 0, 0))
    canvases = {}

    def image(n):
        if n not in canvases:
            canvases[n] = decode_image(images[int(n) - 1])
        return canvases[n]

    for kind, f in elements:
        if kind == IMAGE:
            c.blit(image(f[1]), f.get(2, 0), f.get(3, 0))
        elif kind == DIGIT:
            n = f["names"][values.get(f[3], 0)]
            if n:
                c.blit(image(n), f[1], f[2])
        elif kind == TEXT:
            x, y, w, h = (f.get(k, 0) for k in (1, 2, 3, 4))
            s = str(values.get(f[8], "?"))
            gh = h * 0.72
            gw = gh * 0.46
            tw = d.text_width(s, gw, gh * 0.12)
            tx = {LEFT: x, CENTER: x + (w - tw) / 2, RIGHT: x + w - tw}[f.get(10, CENTER)]
            d.stroke_text(c, s, tx, y + (h - gh) / 2, gw, gh, gh * 0.15, (f.get(5, 0), f.get(6, 0), f.get(7, 0)),
                          spacing=gh * 0.12)
        elif kind == HAND:
            ratio = values.get(f[10], 0)
            angle = math.radians(f.get(8, 0.0) + (f.get(9, 360.0) - f.get(8, 0.0)) * ratio)
            rotate_blit(c, image(f[1]), f[2] + f[4] / 2, f[3] + f[5] / 2, f[6], f[7], angle)
    return c


def rotate_blit(c, img, cx, cy, px, py, angle):
    """Draw img turned clockwise by angle around its point (px, py), which lands on (cx, cy)."""
    cos, sin = math.cos(angle), math.sin(angle)
    reach = math.hypot(max(px, img.w - px), max(py, img.h - py)) + 1
    for y in range(max(0, int(cy - reach)), min(c.h, int(cy + reach) + 1)):
        for x in range(max(0, int(cx - reach)), min(c.w, int(cx + reach) + 1)):
            dx, dy = x + 0.5 - cx, y + 0.5 - cy
            u, v = dx * cos + dy * sin + px, -dx * sin + dy * cos + py      # back into the image
            iu, iv = int(math.floor(u)), int(math.floor(v))
            if 0 <= iu < img.w and 0 <= iv < img.h:
                r, g, b, a = img.px[iv * img.w + iu]
                if a:
                    c.blend(x, y, (r * 255, g * 255, b * 255), a)
