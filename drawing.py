"""Drawing for watch faces, in plain Python: a small canvas with anti-aliased shapes, filled paths and
strokes, seven-segment digits, a pixel font, a condensed stroke font, scaling and PNG output.
Nothing here knows about any device or file format.

Colours are (r, g, b) from 0 to 255. A canvas keeps every pixel as [r, g, b, alpha] from 0 to 1.
"""
import math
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


# ---------------------------------------------------------------- filled paths and strokes
# A contour is a list of (x, y) points, closed implicitly. A shape is a contour or a list of contours
# filled even-odd (so a contour inside another one makes a hole). fill() paints the union of shapes.
def _contours(shape):
    return [shape] if shape and isinstance(shape[0][0], (int, float)) else shape


def fill(c, shapes, color, alpha=1.0):
    """Paint the union of `shapes`, anti-aliased (SS sub-scanlines, exact horizontal coverage)."""
    if shapes and isinstance(shapes[0][0], (int, float)):
        shapes = [shapes]
    edges = []                                       # per shape: list of (y0, y1, x at y0, dx/dy)
    ys = []
    for shape in shapes:
        es = []
        for pts in _contours(shape):
            for (ax, ay), (bx, by) in zip(pts, pts[1:] + pts[:1]):
                if ay != by:
                    if ay > by:
                        ax, ay, bx, by = bx, by, ax, ay
                    es.append((ay, by, ax, (bx - ax) / (by - ay)))
                    ys += (ay, by)
        edges.append(es)
    if not ys:
        return
    xs_all = [x for shape in shapes for pts in _contours(shape) for x, _ in pts]
    x0, x1 = max(0, int(min(xs_all))), min(c.w - 1, int(max(xs_all)) + 1)
    for y in range(max(0, int(min(ys))), min(c.h, int(max(ys)) + 1)):
        cov = [0.0] * (x1 - x0 + 2)
        for sub in range(SS):
            sy = y + (sub + 0.5) / SS
            spans = []
            for es in edges:
                xs = sorted(ex + (sy - ey0) * k for ey0, ey1, ex, k in es if ey0 <= sy < ey1)
                spans += zip(xs[0::2], xs[1::2])
            spans.sort()
            merged = []
            for a, b in spans:
                if merged and a <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            for a, b in merged:
                a, b = max(a, x0), min(b, x1 + 1)
                px = int(a)
                while px < b:
                    cov[px - x0] += (min(b, px + 1) - max(a, px)) / SS
                    px += 1
        for i, v in enumerate(cov):
            if v > 0.001:
                c.blend(x0 + i, y, color, alpha * min(v, 1.0))


def circle(cx, cy, r, n=0):
    n = n or max(16, int(r * 2))
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def arc(cx, cy, rx, ry, a0, a1, n=0):
    """Points along an ellipse from angle a0 to a1 in degrees: 0 is right, 90 is up (y grows down)."""
    n = n or max(4, int(abs(a1 - a0) / 6))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy - ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def stroke(points, t, closed=False, caps=False):
    """Shapes for a polyline of width t: one quad per segment, round joins (and round caps if asked)."""
    pts = points + points[:1] if closed else points
    out = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        length = math.hypot(bx - ax, by - ay)
        if length == 0:
            continue
        nx, ny = -(by - ay) / length * t / 2, (bx - ax) / length * t / 2
        out.append([(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)])
    joints = pts if closed else pts[1:-1]
    if caps and not closed:
        joints = pts
    out += [circle(x, y, t / 2, max(12, int(t * 1.5))) for x, y in joints]
    return out


# ---------------------------------------------------------------- condensed stroke font
# Each glyph is a list of polylines inside the box (x, y, w, h), drawn with stroke width t: a bold,
# condensed, slightly rounded face for digits and the few capitals the faces use.
def _glyph(ch, x, y, w, h, t):
    L, R, T, B = x + t / 2, x + w - t / 2, y + t / 2, y + h - t / 2
    cx, M = (L + R) / 2, (T + B) / 2
    rx = (R - L) / 2

    def rounded(l, tp, r, b, rad):
        return (arc(r - rad, tp + rad, rad, rad, 90, 0) + arc(r - rad, b - rad, rad, rad, 0, -90)
                + arc(l + rad, b - rad, rad, rad, -90, -180) + arc(l + rad, tp + rad, rad, rad, 180, 90))

    def bowl(top):                      # lower bowl of 3, 5, 6: an ellipse from `top` down to B
        return cx, (top + B) / 2, rx, (B - top) / 2

    if ch == "0":
        p = rounded(L, T, R, B, rx * 0.9)
        return [p + p[:1]]
    if ch == "1":
        s = cx + rx * 0.25
        return [[(s - rx * 0.75, T + rx * 0.55), (s, T), (s, B + t / 2)]]
    if ch == "2":
        return [arc(cx, T + rx, rx, rx, 175, -25) + [(L, B), (R + t / 2, B)]]
    if ch == "3":
        bx, by, brx, bry = bowl(M - (B - T) * 0.04)
        return [[(L, T), (R, T), (cx, by - bry)] + arc(bx, by, brx, bry, 90, -150)]
    if ch == "4":
        s, bar = L + (R - L) * 0.74, T + (B - T) * 0.68
        return [[(s, B + t / 2), (s, T), (L, bar), (R + t / 2, bar)]]
    if ch == "5":
        bx, by, brx, bry = bowl(M - (B - T) * 0.06)
        return [[(R, T), (L, T), (L, by - bry), (cx, by - bry)] + arc(bx, by, brx, bry, 90, -150)]
    if ch == "6":
        bx, by, brx, bry = bowl(M - (B - T) * 0.08)
        return [arc(bx, by, brx, bry, 0, 360, 48),
                arc(cx, T + rx, rx, rx, 30, 180) + [(L, by)]]
    if ch == "9":
        return [[(2 * x + w - px, 2 * y + h - py) for px, py in line] for line in _glyph("6", x, y, w, h, t)]
    if ch == "7":
        return [[(L - t / 2, T), (R, T), (L + (R - L) * 0.3, B + t / 2)]]
    if ch == "8":
        top = M - (B - T) * 0.02
        return [arc(cx, (T + top) / 2, rx * 0.86, (top - T) / 2, 0, 360, 48),
                arc(cx, (top + B) / 2, rx, (B - top) / 2, 0, 360, 48)]
    if ch == "I":
        return [[(cx, T - t / 2), (cx, B + t / 2)]]
    if ch == "L":
        return [[(L, T - t / 2), (L, B), (R + t / 2, B)]]
    if ch == "M":
        return [[(L, B + t / 2), (L, T), (cx, M + (B - T) * 0.1), (R, T), (R, B + t / 2)]]
    if ch == "N":
        return [[(L, B + t / 2), (L, T), (R, B), (R, T - t / 2)]]
    if ch == "A":
        return [[(L, B + t / 2), (cx, T), (R, B + t / 2)], [(L + rx * 0.45, M + (B - T) * 0.18), (R - rx * 0.45, M + (B - T) * 0.18)]]
    raise KeyError(f"no glyph for {ch!r}")


GLYPH_WIDTH = {"I": 0.25, "M": 1.2, "N": 1.0, "A": 1.0}       # relative to a digit's width


def glyph_shapes(ch, x, y, w, h, t):
    """Fill shapes for one character drawn in the box (x, y, w, h) with stroke width t."""
    caps = ch in "IL"
    return [s for line in _glyph(ch, x, y, w, h, t) for s in stroke(line, t, caps=caps)]


def text_width(s, w, spacing):
    return sum(w * GLYPH_WIDTH.get(ch, 1) for ch in s) + spacing * (len(s) - 1)


def stroke_text(c, s, x, y, w, h, t, color, spacing=0, alpha=1.0):
    """Draw `s` with the stroke font, top-left at (x, y), each digit w by h."""
    shapes = []
    for ch in s:
        gw = w * GLYPH_WIDTH.get(ch, 1)
        if ch != " ":
            shapes += glyph_shapes(ch, x, y, gw, h, t)
        x += gw + spacing
    fill(c, shapes, color, alpha)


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


# Letters in the same style. Beyond the digits' seven segments: s is an unbroken left side with square
# corners, which tells B and D from 8 and 0; i and l are the upper and lower
# halves of a centre bar; h and j run from the top corners to the middle, k from the middle to the
# bottom right corner; p and q run from the sides' middle to the bottom centre.
LETTERS = {"A": "abcefg", "B": "abcdgs", "D": "abcds", "E": "adefg", "I": "adil", "J": "bcde", "L": "def",
           "M": "bcefhj", "N": "bcefhk", "O": "abcdef", "P": "abefg", "R": "abefgk", "S": "afgcd", "U": "bcdef", "V": "bfpq"}


def _slant(x1, y1, x2, y2, t):
    return [(x1 - t / 2, y1), (x1 + t / 2, y1), (x2 + t / 2, y2), (x2 - t / 2, y2)]


def letter_polys(x, y, w, h, t):
    g, mid, cx = t * 0.12, y + h / 2, x + w / 2
    L, R, T, B = x + t / 2, x + w - t / 2, y + t / 2, y + h - t / 2
    polys = segment_polys(x, y, w, h, t)
    polys.update(s=[(x, y), (x + t, y), (x + t, y + h), (x, y + h)], i=_v(cx, T + g, mid - g, t), l=_v(cx, mid + g, B - g, t),
                 h=_slant(L, T, cx, mid, t), j=_slant(R, T, cx, mid, t), k=_slant(cx, mid, R, B, t),
                 p=_slant(L, mid, cx, y + h, t), q=_slant(R, mid, cx, y + h, t))
    return polys


def letter_frame(ch, w, h, t, color):
    fw, fh = frame_size(w, h)
    c = Canvas(fw, fh)
    for k, pts in letter_polys(MARGIN, MARGIN, w, h, t).items():
        if k in LETTERS[ch]:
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
    "%": ["XX..X", "XX..X", "...X.", "..X..", ".X...", "X..XX", "X..XX"],
}


def pixels(c, rows, x, y, s, color):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "X":
                c.rect(x + i * s, y + j * s, s, s, color)


def text(c, s, x, y, color, scale=1):
    for i, ch in enumerate(s):
        pixels(c, FONT[ch], x + i * 6 * scale, y, scale, color)


# ---------------------------------------------------------------- PNG output
def png_bytes(c, scale=1):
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
    return png + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b"")


def write_png(path, c, scale=1):
    with open(path, "wb") as f:
        f.write(png_bytes(c, scale))
