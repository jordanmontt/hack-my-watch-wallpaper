#!/usr/bin/env python3
"""Design mock-ups for the Huawei Watch GT (454 x 454, round), drawn as plain SVG files.

    python3 -B -m huawei_watch_gt.design.mockups      (from the top folder of the repository)

writes, next to this file:
    illimani_nevado.svg      the accepted faces (2026-12-03): one dial, three ways of drawing the
    illimani_mezcla.svg      Illimani (snow massif; snow massif in front of layered hills; plain
    illimani_capas.svg       massif with layered hills)
    aceptadas.svg            the three side by side
    illimani_estilos.svg     the six styles that were tried, for reference

These are pictures to choose a design, not face files: the Huawei face format has not been
worked out yet (docs/new-device.md). The time shown is fixed at 10:08:36.
"""
import itertools
import math
import os

OUT = os.path.dirname(os.path.abspath(__file__))
FONT = "Oswald, 'Arial Narrow', 'Helvetica Neue', sans-serif"
H, M, S = 10, 8, 36
_IDS = itertools.count()          # unique ids for clip paths


class Face:
    """One dial: SVG elements in the 454 x 454 screen's coordinates."""

    def __init__(self, bg, ink):
        self.bg, self.ink, self.parts = bg, ink, []

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, size, txt, anchor="middle", weight=700, spacing=0, fill=None):
        self.add(f'<text x="{x}" y="{y}" font-size="{size}" font-family="{FONT}" font-weight="{weight}" '
                 f'letter-spacing="{spacing}" text-anchor="{anchor}" fill="{fill or self.ink}">{txt}</text>')

    def rect(self, x, y, w, h, opacity=1, fill=None, rx=0):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill or self.ink}" opacity="{opacity}"/>')

    def line(self, x1, y1, x2, y2, width, color=None, opacity=1, cap="butt"):
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color or self.ink}" '
                 f'stroke-width="{width}" opacity="{opacity}" stroke-linecap="{cap}"/>')

    def group(self, transform, body):
        self.add(f'<g transform="{transform}">{body}</g>')

    # ------------------------------------------------------------ pictures
    def illimani(self, transform, style="nevado"):
        """The Illimani in a 300 x 100 box (three summits, Pico Sur highest), in one of STYLES."""
        self.group(transform, STYLES[style](self.bg, self.ink, f"m{next(_IDS)}"))

    def heart(self, transform):
        self.group(transform,
            f'<path d="M12 21 C5 16 2 12.5 2 8.5 A4.8 4.8 0 0 1 12 6 A4.8 4.8 0 0 1 22 8.5 C22 12.5 19 16 12 21 Z" fill="{self.ink}"/>'
            f'<polyline points="4,11.5 8.5,11.5 10.5,8 13,15 15,11.5 20,11.5" stroke="{self.bg}" stroke-width="1.6" fill="none"/>')

    def weather(self, transform):
        rays = "".join(
            f'<line x1="{15 + 6 * math.cos(a):.2f}" y1="{8 + 6 * math.sin(a):.2f}" x2="{15 + 8 * math.cos(a):.2f}" '
            f'y2="{8 + 8 * math.sin(a):.2f}" stroke="{self.ink}" stroke-width="1.4"/>'
            for a in (i * math.pi / 4 for i in range(8)))
        self.group(transform,
            f'<circle cx="15" cy="8" r="4" fill="none" stroke="{self.ink}" stroke-width="1.6"/>{rays}'
            f'<path d="M6 20 H17 A4 4 0 0 0 17 12 A6 6 0 0 0 5.5 13.5 A3.3 3.3 0 0 0 6 20 Z" fill="{self.bg}" '
            f'stroke="{self.ink}" stroke-width="1.6"/>')

    def bolt(self, transform):
        self.group(transform, f'<polygon points="8,0 0,12 5,12 3,22 12,8 7,8 9,0" fill="{self.ink}"/>')

    def feet(self, transform):
        self.group(transform, "".join(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{self.ink}"/>'
            for cx, cy, rx, ry in ((5, 8, 4, 6.5), (5, 18.5, 3.2, 3), (17, 12, 4, 6.5), (17, 22.5, 3.2, 3))))

    def seconds_ring(self, s):
        for i in range(60):
            a = i * math.pi / 30
            r1 = 214 if i % 5 else 206
            self.line(227 + r1 * math.sin(a), 227 - r1 * math.cos(a), 227 + 223 * math.sin(a), 227 - 223 * math.cos(a),
                      3 if i % 5 else 5, opacity=1 if i <= s else 0.14)

    def svg(self):
        """The dial inside a dark watch body, as an SVG fragment of 522 x 522 units."""
        body = ['<circle cx="227" cy="227" r="261" fill="#111"/>', '<circle cx="227" cy="227" r="250" fill="#2a2a2a"/>']
        for i in range(60):
            a = i * math.pi / 30
            r1 = 246 - (6 if i % 5 else 12)
            body.append(f'<line x1="{227 + r1 * math.sin(a):.2f}" y1="{227 - r1 * math.cos(a):.2f}" '
                        f'x2="{227 + 246 * math.sin(a):.2f}" y2="{227 - 246 * math.cos(a):.2f}" stroke="#8a8a8a" '
                        f'stroke-width="{1.5 if i % 5 else 3}"/>')
        body.append(f'<circle cx="227" cy="227" r="227" fill="{self.bg}"/>')
        return "".join(body + self.parts)


# ---------------------------------------------------------------- the Illimani, several ways
# Each style returns SVG for a 300 x 100 box. `uid` keeps clip-path ids unique within a file.
MASSIF = [(15, 82), (50, 52), (72, 36), (95, 12), (108, 21), (122, 25), (136, 16), (150, 10), (163, 18),
          (175, 21), (192, 11), (210, 3), (232, 22), (255, 42), (288, 78)]          # Norte, Central, Sur
HILLS = [(0, 80), (30, 68), (55, 74), (82, 62), (110, 72), (140, 64), (170, 74), (200, 66), (230, 72),
         (262, 62), (300, 76)]
MASSIF_D = "M" + " L".join(f"{x} {y}" for x, y in MASSIF) + " Z"
HILLS_D = "M0 100 L" + " L".join(f"{x} {y}" for x, y in HILLS) + " L300 100 Z"
RIDGES = ("M97 16 L103 34 M101 20 L109 38 M152 13 L158 32 M156 17 L164 34 M213 7 L221 28 M218 12 L229 32 "
          "M224 20 L235 40 M78 40 L72 52 M108 21 L114 32 M175 21 L182 34")
CAPAS_MIDDLE = "M0 100 L0 70 L40 58 L80 66 L120 56 L160 68 L200 58 L240 66 L280 54 L300 60 L300 100 Z"
MEZCLA_MIDDLE = "M0 100 L0 74 L40 64 L80 70 L120 62 L160 72 L200 63 L240 70 L280 60 L300 66 L300 100 Z"
NEAR_HILLS = "M0 100 L0 86 L50 78 L100 88 L150 80 L200 90 L250 80 L300 88 L300 100 Z"
RIBS = ("M58 72 L66 46 L72 72 Z M116 68 L123 38 L130 68 Z M146 70 L151 44 L157 70 Z M176 72 L183 34 L190 72 Z "
        "M232 68 L240 40 L248 68 Z M262 70 L266 54 L271 70 Z")


def _flag(ink):
    return (f'<line x1="210" y1="3" x2="210" y2="-16" stroke="{ink}" stroke-width="2.4"/>'
            f'<path d="M210 -16 L224 -11 L210 -6 Z" fill="{ink}"/>')


def _nevado(bg, ink, uid):
    """Snow massif with an outline, rock ribs, dark foothills (the accepted prototype)."""
    return (f'<path d="{MASSIF_D}" fill="{bg}" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<path d="{RIDGES}" stroke="{ink}" stroke-width="2" fill="none"/>'
            f'<path d="{RIBS}" fill="{ink}"/><path d="{HILLS_D}" fill="{ink}"/>' + _flag(ink))


def _grabado(bg, ink, uid):
    """Line engraving: hatched shadow faces, foothills in horizontal lines."""
    shade = (f'<clipPath id="{uid}s"><path d="M95 12 L108 21 L122 25 L126 80 L100 80 Z M150 10 L163 18 L175 21 '
             f'L184 80 L156 80 Z M210 3 L232 22 L255 42 L288 78 L222 80 Z"/></clipPath>'
             f'<clipPath id="{uid}f"><path d="{HILLS_D}"/></clipPath>')
    hatch = "".join(f'<line x1="{k}" y1="0" x2="{k + 30}" y2="100" stroke="{ink}" stroke-width="1.4"/>'
                    for k in range(60, 300, 5))
    lines = "".join(f'<line x1="0" y1="{y}" x2="300" y2="{y}" stroke="{ink}" stroke-width="1.6"/>'
                    for y in range(64, 100, 4))
    hill_line = "M" + " L".join(f"{x} {y}" for x, y in HILLS)
    return (f'<defs>{shade}</defs><g clip-path="url(#{uid}s)">{hatch}</g>'
            f'<path d="{HILLS_D}" fill="{bg}"/><g clip-path="url(#{uid}f)">{lines}</g>'
            f'<path d="{MASSIF_D[:-2]}" fill="none" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<path d="{hill_line}" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M95 12 L92 30 M150 10 L146 28 M210 3 L206 24 M136 16 L134 30 M192 11 L190 26" '
            f'stroke="{ink}" stroke-width="1.6" fill="none"/>' + _flag(ink))


def _silueta(bg, ink, uid):
    """Dark massif, snow only along the crest, foothills in grey."""
    snow = ("M68 39 L72 36 L95 12 L108 21 L122 25 L136 16 L150 10 L163 18 L175 21 L192 11 L210 3 L232 22 L244 33 "
            "L236 36 L230 31 L222 42 L214 33 L206 44 L198 31 L190 40 L180 33 L170 42 L162 31 L154 40 L146 31 L136 42 "
            "L128 34 L118 44 L110 33 L102 45 L94 33 L86 44 L80 38 Z")
    return (f'<path d="{MASSIF_D}" fill="{ink}"/><path d="{snow}" fill="{bg}"/>'
            f'<path d="M150 10 L146 24 M210 3 L206 20 M95 12 L92 26" stroke="{ink}" stroke-width="1.6" fill="none"/>'
            f'<path d="{MASSIF_D}" fill="none" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<path d="{HILLS_D}" fill="{ink}" opacity=".55"/>' + _flag(ink))


def _height(points, x):
    if not points[0][0] <= x <= points[-1][0]:
        return 999
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return 999


def _pixel(bg, ink, uid):
    """8-bit blocks: outlined snow, rock couloirs, dithered base."""
    cells, couloirs = [], (66, 123, 151, 183, 240)
    for x in range(6, 294, 6):
        cx = x + 3
        top, foot = _height(MASSIF, cx), _height(HILLS, cx)
        for y in range(-6, 100, 6):
            cy = y + 3
            if cy < top - 3:
                continue
            if cy >= foot or cy < top + 3:
                on = True
            elif any(abs(c - cx) < 4 for c in couloirs) and cy > top + 16:
                on = True
            elif cy > foot - 12:
                on = (x + y) // 6 % 2 == 0
            else:
                on = False
            if on:
                cells.append((x, y))
    cells += [(210, -6), (210, -12), (210, -18), (216, -18), (222, -18), (216, -12)]      # flag
    return "".join(f'<rect x="{x}" y="{y}" width="5.4" height="5.4" fill="{ink}"/>' for x, y in cells)


def _sol(bg, ink, uid):
    """The snow massif with a striped retro sun rising between Pico Norte and Pico Central."""
    stripes = "".join(f'<rect x="80" y="{y}" width="90" height="{h}" fill="{bg}"/>'
                      for y, h in ((-4, 2), (3, 3), (10, 4), (18, 5)))
    return (f'<circle cx="122" cy="14" r="38" fill="{ink}"/>{stripes}' + _nevado(bg, ink, uid))


def _capas(bg, ink, uid):
    """Receding ranges: the snow massif, grey middle hills, dark near hills."""
    middle, near = CAPAS_MIDDLE, NEAR_HILLS
    return (f'<path d="{MASSIF_D}" fill="{bg}" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<path d="{RIDGES}" stroke="{ink}" stroke-width="2" fill="none"/>'
            f'<path d="{middle}" fill="{ink}" opacity=".45"/><path d="{near}" fill="{ink}"/>' + _flag(ink))


def _nevado_capas(bg, ink, uid):
    """The accepted snow massif (ridges and rock ribs) in front of receding layers: grey hills, dark hills."""
    middle, near = MEZCLA_MIDDLE, NEAR_HILLS
    return (f'<path d="{MASSIF_D}" fill="{bg}" stroke="{ink}" stroke-width="2.8" stroke-linejoin="round"/>'
            f'<path d="{RIDGES}" stroke="{ink}" stroke-width="2" fill="none"/><path d="{RIBS}" fill="{ink}"/>'
            f'<path d="{middle}" fill="{ink}" opacity=".45"/><path d="{near}" fill="{ink}"/>' + _flag(ink))


STYLES = {"nevado_capas": _nevado_capas, "nevado": _nevado, "grabado": _grabado, "silueta": _silueta, "pixel": _pixel, "sol": _sol,
          "capas": _capas}


def page(faces, captions=None, cols=1, size=480):
    """An SVG file with the faces in a grid, each `size` pixels wide, with optional captions."""
    cap_h = 40 if captions else 0
    gap = 24
    rows = math.ceil(len(faces) / cols)
    width = cols * size + (cols - 1) * gap
    height = rows * (size + cap_h) + (rows - 1) * gap
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">',  # scales to the window
           f'<rect width="{width}" height="{height}" fill="#ffffff"/>']
    for i, face in enumerate(faces):
        x, y = (i % cols) * (size + gap), (i // cols) * (size + cap_h + gap)
        out.append(f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="-34 -34 522 522">{face.svg()}</svg>')
        if captions:
            out.append(f'<text x="{x + size / 2}" y="{y + size + 28}" font-family="sans-serif" font-size="20" '
                       f'text-anchor="middle" fill="#222">{captions[i]}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


def hhmm():
    return f"{H:02d}:{M:02d}"


# ---------------------------------------------------------------- the accepted prototype
def illimani_v1(style="nevado"):
    """The accepted dial; only the drawing of the Illimani changes between the accepted faces."""
    f = Face("#b9b4a4", "#1e1b16")
    f.seconds_ring(S)
    f.illimani("translate(107,68) scale(.8)", style)
    f.rect(80, 148, 294, 3)
    f.text(227, 174, 18, "ILLIMANI", weight=500, spacing=6)
    f.text(227, 202, 24, "▲ 1000 m", weight=500)                     # altitude
    f.text(196, 322, 128, hhmm())
    f.text(348, 322, 62, f"{S:02d}", "start", 500)                     # seconds, no box
    f.rect(50, 340, 354, 3)
    f.heart("translate(70,356) scale(1.15)");    f.text(102, 379, 26, "80", "start")
    f.weather("translate(170,356) scale(1.15)"); f.text(202, 379, 26, "25°", "start")
    f.bolt("translate(282,358) scale(.95)");     f.text(298, 379, 26, "80%", "start")
    f.feet("translate(150,402) scale(.9)");      f.text(240, 426, 30, "123456")
    return f


# The accepted faces (2026-12-03): the same dial, three ways of drawing the Illimani.
ACCEPTED = {"nevado": "Illimani nevado", "nevado_capas": "Illimani mezcla", "capas": "Illimani capas"}
FILES = {"nevado": "illimani_nevado", "nevado_capas": "illimani_mezcla", "capas": "illimani_capas"}


def write(name, svg):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(svg)


def main():
    for style, file in FILES.items():
        write(file + ".svg", page([illimani_v1(style)]))
    write("aceptadas.svg", page([illimani_v1(k) for k in ACCEPTED], list(ACCEPTED.values()), cols=3))
    explored = {"nevado": "1 · Nevado", "grabado": "2 · Grabado", "silueta": "3 · Silueta", "pixel": "4 · Píxel",
                "sol": "5 · Sol andino", "capas": "6 · Capas"}
    write("illimani_estilos.svg", page([illimani_v1(k) for k in explored], list(explored.values()), cols=3))
    print("wrote", ", ".join(f + ".svg" for f in FILES.values()) + ", aceptadas.svg and illimani_estilos.svg in", OUT)


if __name__ == "__main__":
    main()
