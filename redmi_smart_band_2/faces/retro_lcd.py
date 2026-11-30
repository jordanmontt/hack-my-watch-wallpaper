#!/usr/bin/env python3
"""The "Retro LCD" face for the Redmi Smart Band 2: grey-green LCD, date, big hour over minute,
heart rate and steps.

    python3 -B -m redmi_smart_band_2.faces.retro_lcd      (from the top folder of the repository)

writes, next to this file:
    retro_lcd.bin    the face file for Gadgetbridge's installer
    retro_lcd.png    the face drawn back from that file, 3x enlarged: look at it before installing

This is the example face. To make another, copy this file under a new name, change the design,
NAME and FILE, and build it the same way. The band keeps one custom face at a time, so every
face can use the same NUMBER.
"""
import os

import drawing as d
from redmi_smart_band_2 import face_format as f

OUT = os.path.dirname(os.path.abspath(__file__))
FILE = "retro_lcd"            # name of the .bin and .png written

# ---------------------------------------------------------------- design
NAME = "Retro LCD"                # shown in Gadgetbridge's list of faces
NUMBER = 777                      # the band's ID for the face is 269210000 + this; official faces use 1-122
BG = (0xAB, 0xB3, 0x94)           # grey-green LCD
INK = (0x1D, 0x24, 0x19)          # lit segments, lines, labels
GHOST_ALPHA = 0.08                # unlit segments
SAMPLE = {"hour": "10", "minute": "08", "day": "28", "month": "11", "hr": "072", "steps": "04914"}

# Digit blocks: x, y, digit width, digit height, stroke, gap between digits, digit count
BLOCKS = {
    "day":    (53, 15, 12, 18, 3.2, 4, 2),
    "month":  (91, 15, 12, 18, 3.2, 4, 2),
    "hour":   (22, 48, 52, 94, 10.5, 24, 2),
    "minute": (22, 155, 52, 94, 10.5, 24, 2),
    "hr":     (109, 262, 11, 18, 3.0, 4, 3),
    "steps":  (90, 287, 9.5, 17, 2.8, 3, 5),
}

HEART = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
SHOE = [".XX....", ".XX....", ".XXX...", ".XXXXX.", "XXXXXXX", "XXXXXXX"]

# Flag bytes (see FORMAT.md). Alignment: 0x40 centres a number; 0x00 keeps it on the digit grid
# (right-aligned as far as the official faces show), which the unlit "8"s need.
ALIGN_GRID = 0x00
FLAGS = bytes((
    0x01,                               # face type: digital
    0x40, 0x80, 0x80,                   # battery, month, day number modes (as in official faces)
    ALIGN_GRID, ALIGN_GRID, 0x40,       # steps, heart rate, calories alignment
    0, 0, 0, 0, 0x04, 0x70, 0x40,       # constant in every official face
    0x00,                               # battery widgets: none
    0xE0,                               # month + delimiter + day
    0x00,
    0x00,                               # weekday, AM/PM: none
    0xD8,                               # hour tens/ones, minute tens/ones (0x20 would add a colon)
    0x08,                               # steps number
    0x30,                               # heart rate number + its "no value" image
    0x00,                               # calories: none
    0, 0, 0x10, 0,
))


def block_positions(name):
    """Top-left corner of each digit frame in a block, as the band lays out a number widget."""
    x, y, w, h, t, gap, n = BLOCKS[name]
    fw, _ = d.frame_size(w, h)
    spacing = round(gap - (fw - w))
    return [(x - d.MARGIN + i * (fw + spacing), y - d.MARGIN) for i in range(n)], spacing


def background():
    c = d.Canvas(f.W, f.H, BG)
    c.rounded_ring(7, 7, 158, 306, 10, 1.5, INK)
    c.rect(16, 39.5, 140, 1, INK)
    c.rect(22, 147, 128, 3, INK)
    c.rect(16, 255.5, 140, 1, INK)
    c.rect(84.5, 30, 3, 3, INK)                      # dot between day and month
    d.pixels(c, HEART, 18, 266, 2, INK)
    d.text(c, "BPM", 36, 268, INK)
    d.pixels(c, SHOE, 18, 291, 2, INK)
    d.text(c, "STEP", 36, 293, INK)
    for name in BLOCKS:                              # unlit "8" behind every digit
        x, y, w, h, t, gap, n = BLOCKS[name]
        ghost = d.digit_frame(8, w, h, t, INK)
        for p in ghost.px:
            p[3] *= GHOST_ALPHA
        for (px, py) in block_positions(name)[0]:
            c.blit(ghost, px, py)
    return c


def render_preview():
    """The face with the sample values, drawn directly (not through the file)."""
    c = background()
    for name, value in SAMPLE.items():
        _, _, w, h, t, _, _ = BLOCKS[name]
        for (px, py), ch in zip(block_positions(name)[0], value):
            c.blit(d.digit_frame(int(ch), w, h, t, INK), px, py)
    return c


# ---------------------------------------------------------------- the face file
def digit_frames(name, bg):
    """Ten opaque frames 0-9 for a digit block: the background under the first digit, with the
    digit drawn on top. A frame is as wide as the step to the next digit, so the band can lay
    several out side by side."""
    x, y, w, h, t, gap, n = BLOCKS[name]
    positions, spacing = block_positions(name)
    fw, fh = d.frame_size(w, h)
    px, py = positions[0]
    frames = []
    for digit in range(10):
        c = d.Canvas(fw + spacing, fh)
        c.blit(bg, -px, -py)
        c.blit(d.digit_frame(digit, w, h, t, INK), 0, 0)
        frames.append(c)
    return (px, py), frames


def frame_at(name, digit, bg, pos):
    x, y, w, h, t, gap, n = BLOCKS[name]
    fw, fh = d.frame_size(w, h)
    c = d.Canvas(fw, fh)
    c.blit(bg, -pos[0], -pos[1])
    c.blit(d.digit_frame(digit, w, h, t, INK), 0, 0)
    return c


def build():
    """-> the bytes of the face file."""
    bg = background()
    face = f.Face(NAME, NUMBER, FLAGS)
    face.widget(f.BACKGROUND, 0, 0, [bg])

    for at, name in ((f.DAY, "day"), (f.MONTH, "month")):
        (x, y), frames = digit_frames(name, bg)
        face.widget(at, x, y, frames, digits=2)
    (dx, dy), day = digit_frames("day", bg)
    (mx, _), _ = digit_frames("month", bg)
    gap_x = dx + 2 * day[0].w                                    # the dot between day and month
    face.widget(f.DELIMITER, gap_x, dy, [d.crop(bg, gap_x, dy, mx - gap_x, day[0].h)])

    for name, slots in (("hour", (f.HOUR_TENS, f.HOUR_ONES)), ("minute", (f.MINUTE_TENS, f.MINUTE_ONES))):
        for at, pos in zip(slots, block_positions(name)[0]):
            face.widget(at, pos[0], pos[1], [frame_at(name, digit, bg, pos) for digit in range(10)])

    (x, y), frames = digit_frames("steps", bg)
    face.widget(f.STEPS, x, y, frames, digits=5)

    (x, y), frames = digit_frames("hr", bg)
    face.widget(f.HEART, x, y, frames, digits=3)
    _, _, w, h, t, _, _ = BLOCKS["hr"]
    empty = d.crop(bg, x, y, 3 * frames[0].w, frames[0].h)       # "- - -" over the unlit digits
    for i in range(3):
        empty.blit(d.digit_frame("-", w, h, t, INK), i * frames[0].w, 0)
    face.widget(f.HEART_EMPTY, x, y, [empty])
    return face.data(d.scaled(render_preview(), *f.PREVIEW_SIZE))


def sample_values():
    """What redraw() should show: the sample values, keyed by table position."""
    return {f.DAY: SAMPLE["day"], f.MONTH: SAMPLE["month"], f.STEPS: SAMPLE["steps"], f.HEART: SAMPLE["hr"],
            f.HOUR_TENS: SAMPLE["hour"][0], f.HOUR_ONES: SAMPLE["hour"][1],
            f.MINUTE_TENS: SAMPLE["minute"][0], f.MINUTE_ONES: SAMPLE["minute"][1],
            f.DELIMITER: None}


def main():
    data = build()
    path = os.path.join(OUT, FILE + ".bin")
    with open(path, "wb") as out:
        out.write(data)
    d.write_png(os.path.join(OUT, FILE + ".png"), f.redraw(data, sample_values()), 3)
    print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
