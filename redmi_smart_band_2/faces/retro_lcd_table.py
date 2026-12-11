#!/usr/bin/env python3
"""The "Retro LCD table" face for the Redmi Smart Band 2: grey-green LCD, weekday and date,
big hour over minute, and a table of battery, heart rate, steps and AM/PM or seconds.

    python3 -B -m redmi_smart_band_2.faces.retro_lcd_table      (from the top folder of the repository)

writes, next to this file:
    retro_lcd_table.bin            the face with AM/PM. The band marks neither when it shows 24 hours
    retro_lcd_table_seconds.bin    the face with the seconds instead
and, for each, a .png drawn back from the file, 3x enlarged: look at it before installing.
"""
import os

import drawing as d
from redmi_smart_band_2 import face_format as f

OUT = os.path.dirname(os.path.abspath(__file__))
FILE, FILE_SECONDS = "retro_lcd_table", "retro_lcd_table_seconds"      # names of the .bin and .png written

# ---------------------------------------------------------------- design
NAME, NAME_SECONDS = "Retro LCD table", "Retro LCD seconds"     # shown in Gadgetbridge's list of faces
NUMBER = 777                      # the band's ID for the face is 269210000 + this; official faces use 1-122
BG = (0xAB, 0xB3, 0x94)           # grey-green LCD
INK = (0x1D, 0x24, 0x19)          # lit segments, lines, labels
GHOST_ALPHA = 0.08                # unlit segments
SAMPLE = {"hour": "10", "minute": "08", "day": "28", "month": "11", "hr": " 72", "steps": " 4914",
          "weekday": "5", "battery": " 80", "am_pm": "0", "second": "36"}    # Saturday

# Digit blocks: x, y, digit width, digit height, stroke, gap between digits, digit count
BLOCKS = {
    "day":    (80, 15, 12, 18, 3.2, 4, 2),
    "month":  (118, 15, 12, 18, 3.2, 4, 2),
    "hour":   (26, 48, 48, 81, 9.5, 24, 2),
    "minute": (26, 142, 48, 81, 9.5, 24, 2),
    # the table
    "battery": (39, 239, 8, 23, 2.8, 2, 3),
    "hr":     (126, 239, 8, 23, 2.8, 2, 3),
    "steps":  (33, 280, 8, 23, 2.8, 2, 5),
    "second": (136, 280, 8, 23, 2.8, 2, 2),     # only in the version with seconds
}

# Monday first, as the band counts. The band has a set of names for each of three languages
# (English, simplified and traditional Chinese): all three get these.
WEEKDAYS = ("LUN", "MAR", "MIE", "JUE", "VIE", "SAB", "DOM")
WEEKDAY_AT, WEEKDAY_SIZE = (25, 14), (46, 20)      # three letters, each like a digit of the date
AM_PM = (("AM", 93), ("PM", 129))                  # word, x; the half of the day that is not now is unlit
AM_PM_AT, AM_PM_SIZE = (91, 282), (64, 21)
AM_PM_LETTER, AM_PM_STEP = (10, 17, 2.6), 13       # width, height, stroke; step to the next letter
BOLT = ["...XX.", "..XX..", ".XX...", "XXXXXX", "...XX.", "..XX..", ".XX..."]
HEART = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
SHOE = [".XX....", ".XX....", ".XXX...", ".XXXXX.", "XXXXXXX", "XXXXXXX"]

CLOCK = ["..XXX..", "...X...", ".XXXXX.", "XXX.XXX", "XXX..XX", "XXXXXXX", ".XXXXX."]

# Flag bytes (see FORMAT.md). Right-aligned: a short number stays on the unlit "8"s and, for the
# battery, next to its "%".
ALIGN_RIGHT = 0x20
FLAGS = bytes((
    0x01,                               # face type: digital
    ALIGN_RIGHT, 0x80, 0x80,             # battery, month, day number modes (seen in official faces)
    ALIGN_RIGHT, ALIGN_RIGHT, 0x40,       # steps, heart rate, calories alignment
    0, 0, 0, 0, 0x04, 0x70, 0x40,       # constant in every official face
    0x08,                               # battery number; the bolt and % are in the background
    0xE0,                               # month + delimiter + day
    0x00,
    0xC0,                               # weekday and AM/PM images
    0xD8,                               # hour and minute tens/ones (0x20 would add a colon)
    0x08,                               # steps number
    0x30,                               # heart rate number + its "no value" image
    0x00,                               # calories: none
    0, 0, 0x10, 0,
))
FLAGS_SECONDS = FLAGS[:17] + bytes((0x80, 0xDB)) + FLAGS[19:]      # weekday without AM/PM; second tens/ones


def blocks(seconds):
    return [name for name in BLOCKS if seconds or name != "second"]


def digit(value, w, h, t):
    """A lit digit. A small 7 gets a straight bar on top: its segment alone is too short, and the
    7 looks like a 1 on the band."""
    c = d.digit_frame(value, w, h, t, INK)
    if value == 7 and w <= 12:
        c.rect(d.MARGIN, d.MARGIN, w, 3, INK)
    return c


def block_positions(name):
    """Top-left corner of each digit frame in a block, as the band lays out a number widget."""
    x, y, w, h, t, gap, n = BLOCKS[name]
    fw, _ = d.frame_size(w, h)
    spacing = round(gap - (fw - w))
    return [(x - d.MARGIN + i * (fw + spacing), y - d.MARGIN) for i in range(n)], spacing


def background(seconds=False):
    c = d.Canvas(f.W, f.H, BG)
    c.rounded_ring(7, 7, 158, 306, 10, 1.5, INK)
    c.rect(16, 39.5, 140, 1, INK)
    c.rect(26, 134, 120, 3, INK)
    c.rect(16, 230.5, 140, 1, INK)
    c.rect(16, 270.5, 140, 1, INK)                   # the table
    c.rect(85.5, 238, 1, 67, INK)
    c.rect(111.5, 30, 3, 3, INK)                      # dot between day and month
    d.pixels(c, HEART, 92, 245, 2, INK)
    d.pixels(c, SHOE, 16, 286, 2, INK)
    d.pixels(c, BOLT, 17, 244, 2, INK)
    d.text(c, "%", 71, 244, INK, 2)
    if seconds:
        d.pixels(c, CLOCK, 92, 284, 2, INK)
    else:
        for word, x in AM_PM:
            am_pm_word(c, word, x, GHOST_ALPHA * 1.5)
    for name in blocks(seconds):                              # unlit "8" behind every digit
        x, y, w, h, t, gap, n = BLOCKS[name]
        ghost = d.digit_frame(8, w, h, t, INK)
        for p in ghost.px:
            p[3] *= GHOST_ALPHA
        for (px, py) in block_positions(name)[0]:
            c.blit(ghost, px, py)
    return c


def weekday_frame(i, bg):
    c = d.crop(bg, *WEEKDAY_AT, *WEEKDAY_SIZE)
    _, _, w, h, t, gap, _ = BLOCKS["day"]
    for k, ch in enumerate(WEEKDAYS[i]):
        c.blit(d.letter_frame(ch, w, h, t, INK), k * (w + gap), 0)
    return c


def am_pm_word(c, word, x, alpha):
    for k, ch in enumerate(word):
        letter = d.letter_frame(ch, *AM_PM_LETTER, INK)
        for p in letter.px:
            p[3] *= alpha
        c.blit(letter, x + k * AM_PM_STEP - d.MARGIN, AM_PM_AT[1] + 2 - d.MARGIN)


def am_pm_frame(i, bg):
    c = d.Canvas(bg.w, bg.h)
    c.blit(bg, 0, 0)
    am_pm_word(c, *AM_PM[i], 1)
    return d.crop(c, *AM_PM_AT, *AM_PM_SIZE)


def render_preview(seconds=False):
    """The face with the sample values, drawn directly (not through the file)."""
    c = background(seconds)
    c.blit(weekday_frame(int(SAMPLE["weekday"]), c), *WEEKDAY_AT)
    if not seconds:
        c.blit(am_pm_frame(int(SAMPLE["am_pm"]), c), *AM_PM_AT)
    for name in blocks(seconds):
        value = SAMPLE[name]
        _, _, w, h, t, _, _ = BLOCKS[name]
        for (px, py), ch in zip(block_positions(name)[0], value):
            if ch != " ":
                c.blit(digit(int(ch), w, h, t), px, py)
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
    for value in range(10):
        c = d.Canvas(fw + spacing, fh)
        c.blit(bg, -px, -py)
        c.blit(digit(value, w, h, t), 0, 0)
        frames.append(c)
    return (px, py), frames


def frame_at(name, value, bg, pos):
    x, y, w, h, t, gap, n = BLOCKS[name]
    fw, fh = d.frame_size(w, h)
    c = d.Canvas(fw, fh)
    c.blit(bg, -pos[0], -pos[1])
    c.blit(digit(value, w, h, t), 0, 0)
    return c


def build(seconds=False):
    """-> the bytes of the face file."""
    bg = background(seconds)
    face = f.Face(NAME_SECONDS if seconds else NAME, NUMBER, FLAGS_SECONDS if seconds else FLAGS)
    face.widget(f.BACKGROUND, 0, 0, [bg])

    face.widget(f.WEEKDAY_IMAGES, *WEEKDAY_AT, [weekday_frame(i, bg) for i in range(7)] * 3)
    if not seconds:
        face.widget(f.AM_PM_IMAGES, *AM_PM_AT, [am_pm_frame(i, bg) for i in range(2)] * 3)
    (x, y), frames = digit_frames("battery", bg)
    face.widget(f.BATTERY, x, y, frames, digits=3)

    for at, name in ((f.DAY, "day"), (f.MONTH, "month")):
        (x, y), frames = digit_frames(name, bg)
        face.widget(at, x, y, frames, digits=2)
    (dx, dy), day = digit_frames("day", bg)
    (mx, _), _ = digit_frames("month", bg)
    gap_x = dx + 2 * day[0].w                                    # the dot between day and month
    face.widget(f.DELIMITER, gap_x, dy, [d.crop(bg, gap_x, dy, mx - gap_x, day[0].h)])

    slots_of = {"hour": (f.HOUR_TENS, f.HOUR_ONES), "minute": (f.MINUTE_TENS, f.MINUTE_ONES)}
    if seconds:
        slots_of["second"] = (f.SECOND_TENS, f.SECOND_ONES)
    for name, slots in slots_of.items():
        for at, pos in zip(slots, block_positions(name)[0]):
            face.widget(at, pos[0], pos[1], [frame_at(name, value, bg, pos) for value in range(10)])

    (x, y), frames = digit_frames("steps", bg)
    face.widget(f.STEPS, x, y, frames, digits=5)

    (x, y), frames = digit_frames("hr", bg)
    face.widget(f.HEART, x, y, frames, digits=3)
    _, _, w, h, t, _, _ = BLOCKS["hr"]
    empty = d.crop(bg, x, y, 3 * frames[0].w, frames[0].h)       # "- - -" over the unlit digits
    for i in range(3):
        empty.blit(d.digit_frame("-", w, h, t, INK), i * frames[0].w, 0)
    face.widget(f.HEART_EMPTY, x, y, [empty])
    return face.data(d.scaled(render_preview(seconds), *f.PREVIEW_SIZE))


def sample_values(seconds=False):
    """What redraw() should show: the sample values, keyed by table position."""
    values = {f.DAY: SAMPLE["day"], f.MONTH: SAMPLE["month"], f.STEPS: SAMPLE["steps"], f.HEART: SAMPLE["hr"],
            f.HOUR_TENS: SAMPLE["hour"][0], f.HOUR_ONES: SAMPLE["hour"][1],
            f.MINUTE_TENS: SAMPLE["minute"][0], f.MINUTE_ONES: SAMPLE["minute"][1],
            f.WEEKDAY_IMAGES: SAMPLE["weekday"], f.BATTERY: SAMPLE["battery"],
            f.DELIMITER: None}
    if seconds:
        values.update({f.SECOND_TENS: SAMPLE["second"][0], f.SECOND_ONES: SAMPLE["second"][1]})
    else:
        values[f.AM_PM_IMAGES] = SAMPLE["am_pm"]
    return values


def main():
    for file, seconds in ((FILE, False), (FILE_SECONDS, True)):
        data = build(seconds)
        path = os.path.join(OUT, file + ".bin")
        with open(path, "wb") as out:
            out.write(data)
        d.write_png(os.path.join(OUT, file + ".png"), f.redraw(data, sample_values(seconds)), 3)
        print(f"wrote {path} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
