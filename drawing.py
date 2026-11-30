"""Drawing for watch faces, in plain Python: a small canvas with anti-aliased shapes, seven-segment
digits, a pixel font, scaling and PNG output. Nothing here knows about any device or file format.

Colours are (r, g, b) from 0 to 255. A canvas keeps every pixel as [r, g, b, alpha] from 0 to 1.
"""
import struct
import zlib

# ---------------------------------------------------------------- canvas
SS = 4  # supersampling per axis


class Canvas:
    def __init__(self, w, h, fill=(0, 0, 0, 0)):
        self.w, self.h = w, h
        r, g, b, a = fill if len(fill) == 4 else (*fill, 255)
        self.px = [[r / 255, g / 255, b / 255, a / 255] for _ in range(w * h)]

    def blend(self, x, y, color, alpha):
        if alpha <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        p = self.px[y * self.w + x]
        sr, sg, sb = (c / 255 for c in color)
        out_a = alpha + p[3] * (1 - alpha)
        if out_a == 0:
            return
        for i, s in enumerate((sr, sg, sb)):
            p[i] = (s * alpha + p[i] * p[3] * (1 - alpha)) / out_a
        p[3] = out_a

    def shape(self, inside, bbox, color, alpha=1.0):
        x0, y0, x1, y1 = bbox
        for y in range(max(0, int(y0) - 1), min(self.h, int(y1) + 2)):
            for x in range(max(0, int(x0) - 1), min(self.w, int(x1) + 2)):
                hits = 0
                for sy in range(SS):
                    for sx in range(SS):
                        if inside(x + (sx + 0.5) / SS, y + (sy + 0.5) / SS):
                            hits += 1
                if hits:
                    self.blend(x, y, color, alpha * hits / (SS * SS))

    def polygon(self, pts, color, alpha=1.0):
        n = len(pts)

        def inside(px, py):
            sign = 0
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                c = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
                if c != 0:
                    s = 1 if c > 0 else -1
                    if sign and s != sign:
                        return False
                    sign = s
            return True

        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.shape(inside, (min(xs), min(ys), max(xs), max(ys)), color, alpha)

    def rect(self, x, y, w, h, color, alpha=1.0):
        self.shape(lambda px, py: x <= px < x + w and y <= py < y + h, (x, y, x + w, y + h), color, alpha)

    def rounded_ring(self, x, y, w, h, r, stroke, color):
        def in_rr(px, py, x, y, w, h, r):
            cx = min(max(px, x + r), x + w - r)
            cy = min(max(py, y + r), y + h - r)
            return (px - cx) ** 2 + (py - cy) ** 2 <= r * r and x <= px <= x + w and y <= py <= y + h

        s = stroke / 2
        self.shape(lambda px, py: in_rr(px, py, x - s, y - s, w + 2 * s, h + 2 * s, r + s)
                   and not in_rr(px, py, x + s, y + s, w - 2 * s, h - 2 * s, r - s),
                   (x - s, y - s, x + w + s, y + h + s), color)

    def blit(self, other, ox, oy):
        for y in range(other.h):
            for x in range(other.w):
                r, g, b, a = other.px[y * other.w + x]
                if a:
                    self.blend(ox + x, oy + y, (r * 255, g * 255, b * 255), a)

    def rgba_bytes(self):
        out = bytearray()
        for r, g, b, a in self.px:
            out += bytes((round(r * 255), round(g * 255), round(b * 255), round(a * 255)))
        return bytes(out)


def crop(c, x, y, w, h):
    out = Canvas(w, h)
    for yy in range(h):
        out.px[yy * w:(yy + 1) * w] = [list(p) for p in c.px[(y + yy) * c.w + x:(y + yy) * c.w + x + w]]
    return out


def scaled(c, w, h):
    out = Canvas(w, h)
    for y in range(h):
        for x in range(w):
            x0, x1 = x * c.w / w, (x + 1) * c.w / w
            y0, y1 = y * c.h / h, (y + 1) * c.h / h
            acc, n = [0, 0, 0, 0], 0
            for yy in range(int(y0), max(int(y0) + 1, int(y1 + 0.999))):
                for xx in range(int(x0), max(int(x0) + 1, int(x1 + 0.999))):
                    p = c.px[min(yy, c.h - 1) * c.w + min(xx, c.w - 1)]
                    acc = [a + b for a, b in zip(acc, p)]
                    n += 1
            out.px[y * w + x] = [a / n for a in acc]
    return out


# ---------------------------------------------------------------- seven-segment digits
SEGMENTS = {0: "abcdef", 1: "bc", 2: "abged", 3: "abgcd", 4: "fgbc", 5: "afgcd", 6: "afgedc",
            7: "abc", 8: "abcdefg", 9: "abcdfg", "-": "g"}


def _h(x1, x2, y, t):
    return [(x1, y), (x1 + t / 2, y - t / 2), (x2 - t / 2, y - t / 2), (x2, y), (x2 - t / 2, y + t / 2), (x1 + t / 2, y + t / 2)]


def _v(x, y1, y2, t):
    return [(x, y1), (x + t / 2, y1 + t / 2), (x + t / 2, y2 - t / 2), (x, y2), (x - t / 2, y2 - t / 2), (x - t / 2, y1 + t / 2)]


def segment_polys(x, y, w, h, t):
    # Small digits get tighter gaps so their segments read as strokes, not dots.
    g, m = t * (0.35 if h >= 40 else 0.12), y + h / 2
    L, R, T, B = x + t / 2, x + w - t / 2, y + t / 2, y + h - t / 2
    return {"a": _h(L + g, R - g, T, t), "d": _h(L + g, R - g, B, t), "g": _h(L + g, R - g, m, t),
            "f": _v(L, T + g, m - g, t), "b": _v(R, T + g, m - g, t),
            "e": _v(L, m + g, B - g, t), "c": _v(R, m + g, B - g, t)}


MARGIN = 1  # transparent pixels around each digit frame


def frame_size(w, h):
    return int(w + 0.999) + 2 * MARGIN, int(h + 0.999) + 2 * MARGIN


def digit_frame(d, w, h, t, color):
    fw, fh = frame_size(w, h)
    c = Canvas(fw, fh)
    for k, pts in segment_polys(MARGIN, MARGIN, w, h, t).items():
        if k in SEGMENTS[d]:
            c.polygon(pts, color)
    return c


# ---------------------------------------------------------------- pixel art
# 5 x 7 letters. Only the letters the faces use so far: add more as a face needs them.
FONT = {
    "B": ["XXXX.", "X...X", "X...X", "XXXX.", "X...X", "X...X", "XXXX."],
    "P": ["XXXX.", "X...X", "X...X", "XXXX.", "X....", "X....", "X...."],
    "M": ["X...X", "XX.XX", "X.X.X", "X.X.X", "X...X", "X...X", "X...X"],
    "S": [".XXXX", "X....", "X....", ".XXX.", "....X", "....X", "XXXX."],
    "T": ["XXXXX", "..X..", "..X..", "..X..", "..X..", "..X..", "..X.."],
    "E": ["XXXXX", "X....", "X....", "XXXX.", "X....", "X....", "XXXXX"],
}


def pixels(c, rows, x, y, s, color):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "X":
                c.rect(x + i * s, y + j * s, s, s, color)


def text(c, s, x, y, color):
    for i, ch in enumerate(s):
        pixels(c, FONT[ch], x + i * 6, y, 1, color)


# ---------------------------------------------------------------- PNG output
def write_png(path, c, scale=1):
    raw = bytearray()
    rgba = c.rgba_bytes()
    for y in range(c.h):
        row = rgba[y * c.w * 4:(y + 1) * c.w * 4]
        line = b"".join(row[x * 4:x * 4 + 4] * scale for x in range(c.w))
        for _ in range(scale):
            raw += b"\0" + line

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", c.w * scale, c.h * scale, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
