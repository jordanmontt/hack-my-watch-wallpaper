"""The Redmi Smart Band 2's watch face file (model mijia.watch.m69gl): writing one and reading it back.

    0x000  20 ASCII digits, then title length (1 byte) and title
    0x064  26 flag bytes: face type, number alignment, which widgets are present
    0x07E  widget table, one fixed position per widget, all fields big-endian:
           x, y, width, height (u16), image count (u8), file offset of the images (u32);
           number widgets add one more offset per extra digit
    0x470  preview, 122 x 224
    0xD9F0 background 172 x 320, then every other image
Images are opaque RGB565, big-endian, uncompressed; image lists are frames stored one after another.

The layout was read from official faces in Xiaomi's public store. FORMAT.md has the full tables.
"""
import struct

from drawing import Canvas

W, H = 172, 320
HEAD = "0015020113{:03d}0000200"         # as in every official digital face, with the face number inside
TITLE_LENGTH_AT, TITLE_AT, FLAGS_AT = 20, 21, 0x64
PREVIEW_AT, PREVIEW_SIZE, IMAGES_AT = 0x470, (122, 224), 0xD9F0

# Widget table positions.
BACKGROUND = 0x07E
BATTERY_IMAGES, BATTERY_PERCENT, BATTERY = 0x098, 0x0BF, 0x0CC
MONTH, DELIMITER, DAY = 0x108, 0x119, 0x126
WEEKDAY_IMAGES, AM_PM_IMAGES = 0x173, 0x180
HOUR_TENS, HOUR_ONES, COLON, MINUTE_TENS, MINUTE_ONES = 0x18D, 0x19A, 0x1A7, 0x1B4, 0x1C1
SECOND_TENS, SECOND_ONES = 0x1DB, 0x1E8
STEPS_IMAGES, STEPS = 0x1F5, 0x229
HEART_EMPTY, HEART = 0x26E, 0x27B
CALORIES_IMAGES, CALORIES = 0x29E, 0x2D2

NAMES = {
    BACKGROUND: "background",
    BATTERY_IMAGES: "battery images", BATTERY_PERCENT: "battery %", BATTERY: "battery number",
    MONTH: "month", DELIMITER: "date delimiter", DAY: "day",
    WEEKDAY_IMAGES: "weekday images", AM_PM_IMAGES: "AM/PM images",
    HOUR_TENS: "hour tens", HOUR_ONES: "hour ones", COLON: "colon",
    MINUTE_TENS: "minute tens", MINUTE_ONES: "minute ones",
    SECOND_TENS: "second tens", SECOND_ONES: "second ones",
    STEPS_IMAGES: "steps images", STEPS: "steps number",
    HEART_EMPTY: "heart rate empty", HEART: "heart rate number",
    CALORIES_IMAGES: "calories images", CALORIES: "calories number",
}

ENTRY = ">HHHHBI"                         # x, y, width, height, image count, offset of the images


def rgb565(c):
    out = bytearray()
    for r, g, bl, a in c.px:
        assert a > 0.999, "images must be opaque"
        out += struct.pack(">H", ((round(r * 255) >> 3) << 11) | ((round(g * 255) >> 2) << 5) | (round(bl * 255) >> 3))
    return bytes(out)


class Face:
    """A face being written. `number` is the three digits the band's ID ends with (official faces use
    001-122); `flags` are the 26 bytes at 0x64, which must name every widget added with widget()."""

    def __init__(self, title, number, flags):
        raw_title = title.encode()
        assert len(raw_title) <= 58 and len(flags) == 26 and 0 <= number <= 999
        self.table = bytearray(PREVIEW_AT)
        self.table[0:20] = HEAD.format(number).encode()
        self.table[TITLE_LENGTH_AT] = len(raw_title)
        self.table[TITLE_AT:TITLE_AT + len(raw_title)] = raw_title
        self.table[FLAGS_AT:FLAGS_AT + len(flags)] = flags
        self.images = bytearray()
        self.known = {}

    def store(self, frames):
        """Append frames (same size, one after another); identical image sets are stored once."""
        data = b"".join(rgb565(f) for f in frames)
        if data not in self.known:
            self.known[data] = IMAGES_AT + len(self.images)
            self.images += data
        return self.known[data]

    def widget(self, at, x, y, frames, digits=1):
        off = self.store(frames)
        w, h = frames[0].w, frames[0].h
        assert 0 <= x and x + w * digits <= W and 0 <= y and y + h <= H, (hex(at), x, y, w, h)
        struct.pack_into(ENTRY, self.table, at, x, y, w, h, len(frames), off)
        for k in range(digits - 1):
            struct.pack_into(">I", self.table, at + 13 + 4 * k, off)

    def data(self, preview):
        prev = rgb565(preview)
        assert PREVIEW_AT + len(prev) == IMAGES_AT
        return bytes(self.table) + prev + bytes(self.images)


def entry(data, at):
    """-> x, y, width, height, image count, offset of the widget at a table position."""
    return struct.unpack_from(ENTRY, data, at)


def redraw(data, values):
    """Read a face file back the way the band does and draw it. `values` gives what each widget
    shows: {table position: digits as text}, or None for a widget that is a single image."""
    def image(off, w, h, index=0):
        c = Canvas(w, h)
        base = off + index * w * h * 2
        for i in range(w * h):
            v, = struct.unpack_from(">H", data, base + 2 * i)
            c.px[i] = [(v >> 11) / 31, ((v >> 5) & 63) / 63, (v & 31) / 31, 1]
        return c

    x, y, w, h, n, off = entry(data, BACKGROUND)
    out = image(off, w, h)
    for at, text in values.items():
        x, y, w, h, n, off = entry(data, at)
        if text is None:
            out.blit(image(off, w, h), x, y)
            continue
        for i, ch in enumerate(text):
            if ch == " ":                        # a place the number leaves empty
                continue
            out.blit(image(off, w, h, int(ch)), x + i * w, y)
    return out
