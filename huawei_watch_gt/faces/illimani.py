#!/usr/bin/env python3
"""The Illimani faces for the Huawei Watch GT 2 (46 mm): one dial, three drawings of the mountain.

    python3 -B -m huawei_watch_gt.faces.illimani      (from the top folder of the repository)

writes, next to this file, for each of nevado, mezcla and capas:
    illimani_<style>.hwt    the face, for Gadgetbridge's installer
    illimani_<style>.png    the face drawn back from that file: look at it before installing
and illimani_prueba.hwt/.png: background, hour and minute only, the first thing to try on a watch.

The design is the one accepted in huawei_watch_gt/design/ (aceptadas.svg). What the watch shows:
hour and minute, seconds as digits and as a mark going round the ring, heart rate, temperature,
steps and altitude. Those last four are written by the watch in its own font.
"""
import math
import os
import re

import drawing as d
from huawei_watch_gt import face_format as f
from huawei_watch_gt.design import mockups as m

OUT = os.path.dirname(os.path.abspath(__file__))
AUTHOR = "hack-my-watch-wallpaper"
STYLES = {"nevado": "Illimani nevado", "mezcla": "Illimani mezcla", "capas": "Illimani capas"}

BG = (0xB9, 0xB4, 0xA4)            # grey-beige LCD
INK = (0x1E, 0x1B, 0x16)
GHOST = 0.14                       # unlit second marks

# Time digits: top-left x of each, top y, width, height, stroke
HOUR_X, MINUTE_X = (71, 131), (209, 269)
TIME_Y, TIME_W, TIME_H, TIME_T = 218, 52, 104, 16
SECOND_X, SECOND_Y, SECOND_W, SECOND_H, SECOND_T = (348, 378), 272, 25, 50, 6.5

# Heart rate and temperature: an icon and its number each, the pair centred on the screen
HEART_X, WEATHER_X, ROW_Y, ICON_TO_NUMBER = 130, 254, 352, 34
# Steps: the feet and the number, centred together for four digits, with room for five. Everything
# stays inside MARK_R0, so that the second mark never runs into it.
FEET_X, FEET_Y, FEET_S, STEPS_BOX = 186, 393, 0.8, (208, 391, 72, 26)

# Numbers the watch writes: value, (x, y, w, h), font. Centred in their box.
TEXTS = [
    (f.HEART_RATE, (HEART_X + ICON_TO_NUMBER, ROW_Y + 1, 44, 26), f.FONT_25),
    (f.TEMPERATURE, (WEATHER_X + ICON_TO_NUMBER, ROW_Y + 1, 44, 26), f.FONT_25),
    (f.STEPS, STEPS_BOX, f.FONT_25),
    (f.ALTITUDE, (206, 183, 60, 24), f.FONT_20),
]

# The second mark: a short bar at twelve o'clock, turned by the watch around the screen centre
MARK_W, MARK_R0, MARK_R1 = 5, 204, 224


# ---------------------------------------------------------------- the mountain
def mountain_point(x, y):
    """From the mock-ups' 300 x 100 mountain box to the screen (as in the mock-up: 80 %, at 107, 68)."""
    return 107 + 0.8 * x, 68 + 0.8 * y


def path_points(svg_path):
    """Contours of an SVG path made only of M, L and Z."""
    contours = []
    for part in re.findall(r"M[^M]*", svg_path):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", part)]
        contours.append([mountain_point(x, y) for x, y in zip(nums[0::2], nums[1::2])])
    return contours


def mountain(c, style):
    massif = [mountain_point(x, y) for x, y in m.MASSIF]
    hills = path_points(m.HILLS_D)
    d.fill(c, massif, BG)
    d.fill(c, d.stroke(massif, 2.8 * 0.8), INK)           # open: no line along the foot
    if style in ("nevado", "mezcla"):
        ridges = [s for line in path_points(m.RIDGES) for s in d.stroke(line, 2 * 0.8)]
        d.fill(c, ridges, INK)
        d.fill(c, path_points(m.RIBS), INK)
    else:                                      # capas: ridges only, no rock ribs
        d.fill(c, [s for line in path_points(m.RIDGES) for s in d.stroke(line, 2 * 0.8)], INK)
    if style == "nevado":
        d.fill(c, hills, INK)
    else:
        middle = m.MEZCLA_MIDDLE if style == "mezcla" else m.CAPAS_MIDDLE
        d.fill(c, path_points(middle), INK, 0.45)
        d.fill(c, path_points(m.NEAR_HILLS), INK)
    pole = [mountain_point(210, 3), mountain_point(210, -16)]
    d.fill(c, d.stroke(pole, 2.4 * 0.8), INK)
    d.fill(c, [mountain_point(210, -16), mountain_point(224, -11), mountain_point(210, -6)], INK)


# ---------------------------------------------------------------- icons (24 x 24 boxes, as in the mock-ups)
def heart(c, x, y, s):
    def at(px, py):
        return x + px * s, y + py * s
    d.fill(c, [d.circle(*at(7, 8.7), 5 * s), d.circle(*at(17, 8.7), 5 * s), [at(2.2, 10), at(21.8, 10), at(12, 21)]], INK)
    pulse = [at(4, 11.5), at(8.5, 11.5), at(10.5, 8), at(13, 15), at(15, 11.5), at(20, 11.5)]
    d.fill(c, d.stroke(pulse, 1.6 * s), BG)


def weather(c, x, y, s):
    def at(px, py):
        return x + px * s, y + py * s
    sun = at(15, 8)
    d.fill(c, [[d.circle(*sun, 4.8 * s), d.circle(*sun, 3.2 * s)]], INK)
    rays = []
    for k in range(8):
        a = k * math.pi / 4
        rays += d.stroke([at(15 + 6 * math.cos(a), 8 + 6 * math.sin(a)), at(15 + 8 * math.cos(a), 8 + 8 * math.sin(a))], 1.4 * s)
    d.fill(c, rays, INK)

    def cloud(inset):
        return [d.circle(*at(17, 16), (4 - inset) * s), d.circle(*at(11.45, 14.3), (6 - inset) * s),
                d.circle(*at(5.9, 16.7), (3.3 - inset) * s),
                [at(6, 16), at(17, 16), at(17, 20 - inset), at(6, 20 - inset)]]
    d.fill(c, cloud(-0.8), INK)            # the cloud's outline, then its inside over the sun
    d.fill(c, cloud(0.8), BG)


def feet(c, x, y, s):
    d.fill(c, [d.arc(x + ex * s, y + ey * s, rx * s, ry * s, 0, 360, 32)
               for ex, ey, rx, ry in ((5, 8, 4, 6.5), (5, 18.5, 3.2, 3), (17, 12, 4, 6.5), (17, 22.5, 3.2, 3))], INK)


# ---------------------------------------------------------------- images
def background(style):
    c = d.Canvas(f.W, f.H)
    d.fill(c, d.circle(227, 227, 227, 400), BG)
    for i in range(60):                                       # the ring the second mark runs on
        a = i * math.pi / 30
        r0, width = (214, 3) if i % 5 else (206, 5)
        line = [(227 + r0 * math.sin(a), 227 - r0 * math.cos(a)), (227 + 223 * math.sin(a), 227 - 223 * math.cos(a))]
        d.fill(c, d.stroke(line, width), INK, GHOST)
    mountain(c, style)
    d.fill(c, [[(80, 148), (374, 148), (374, 151), (80, 151)]], INK)
    word = "ILLIMANI"
    lw, lh, spacing = 9, 13, 6
    d.stroke_text(c, word, 227 - d.text_width(word, lw, spacing) / 2, 161, lw, lh, 2.3, INK, spacing)
    d.fill(c, [(190, 202), (197.5, 187), (205, 202)], INK)        # altitude mark; the watch writes the number
    for dot_y in (TIME_Y + 0.3 * TIME_H, TIME_Y + 0.72 * TIME_H):  # the colon between hour and minute
        d.fill(c, [[(190, dot_y - 6), (202, dot_y - 6), (202, dot_y + 6), (190, dot_y + 6)]], INK)
    d.fill(c, [[(50, 340), (404, 340), (404, 343), (50, 343)]], INK)
    heart(c, HEART_X, ROW_Y, 1.15)
    weather(c, WEATHER_X, ROW_Y, 1.15)
    feet(c, FEET_X, FEET_Y, FEET_S)
    return c


def digit_images(w, h, t):
    out = []
    for n in range(10):
        c = d.Canvas(w + 2, h + 2)
        d.stroke_text(c, str(n), 1, 1, w, h, t, INK)
        out.append(c)
    return out


def second_mark():
    c = d.Canvas(MARK_W + 2, MARK_R1 - MARK_R0 + 2)
    d.fill(c, [[(1, 1), (1 + MARK_W, 1), (1 + MARK_W, c.h - 1), (1, c.h - 1)]], INK)
    return c


# ---------------------------------------------------------------- the face
def build(style, basic=False):
    """The .hwt file, the face file inside it, and the face drawn back from it. `basic` keeps only
    the background and hour and minute: a first test that leaves out every guessed part."""
    title = "Illimani prueba" if basic else STYLES[style]
    images = [d.Canvas(f.THUMBNAIL, f.THUMBNAIL), background(style)]       # 001 thumbnail (below), 002
    first_time = len(images)
    images += digit_images(TIME_W, TIME_H, TIME_T)
    time_names = [f.name(first_time + n) for n in range(10)]
    elements = [f.image_element(f.name(1), 0, 0)]
    for value, x in zip((f.HOUR_TENS, f.HOUR_ONES, f.MINUTE_TENS, f.MINUTE_ONES), HOUR_X + MINUTE_X):
        elements.append(f.digit_element(value, x - 1, TIME_Y - 1, time_names))
    if not basic:
        first_second = len(images)
        images += digit_images(SECOND_W, SECOND_H, SECOND_T)
        second_names = [f.name(first_second + n) for n in range(10)]
        for value, x in zip((f.SECOND_TENS, f.SECOND_ONES), SECOND_X):
            elements.append(f.digit_element(value, x - 1, SECOND_Y - 1, second_names))
        for value, rect, font in TEXTS:
            elements.append(f.text_element(value, rect, INK, font))
        mark = len(images)
        images.append(second_mark())
        pivot = (images[mark].w // 2, MARK_R1 + 1)      # the screen centre, MARK_R1 below the mark's top
        elements.append(f.hand_element(f.name(mark), (0, 0, f.W, f.H), pivot, f.SECOND_HAND))

    face = f.watchface_bin(elements, images, title)
    _, decoded, blobs = f.read_bin(face)
    drawn = f.redraw(decoded, blobs)
    images[0] = thumbnail(drawn)
    face = f.watchface_bin(elements, images, title)
    return f.hwt(title, AUTHOR, face, d.png_bytes(drawn)), face, drawn


def thumbnail(c):
    small = d.scaled(c, f.THUMBNAIL, f.THUMBNAIL)
    out = d.Canvas(f.THUMBNAIL, f.THUMBNAIL)
    r = f.THUMBNAIL / 2
    for y in range(out.h):
        for x in range(out.w):
            if (x + 0.5 - r) ** 2 + (y + 0.5 - r) ** 2 <= r * r:
                out.px[y * out.w + x] = small.px[y * out.w + x]
    return out


def main():
    for style, basic in [(style, False) for style in STYLES] + [("nevado", True)]:
        data, face, drawn = build(style, basic)
        base = os.path.join(OUT, "illimani_prueba" if basic else f"illimani_{style}")
        with open(base + ".hwt", "wb") as fh:
            fh.write(data)
        _, _, elements, images = f.read_hwt(data)
        d.write_png(base + ".png", f.redraw(elements, images))
        biggest = max(len(b) for b in images)
        print(f"{base}.hwt: {len(data)} bytes, face {len(face)} bytes, {len(images)} images, "
              f"largest image {biggest} bytes")


if __name__ == "__main__":
    main()
