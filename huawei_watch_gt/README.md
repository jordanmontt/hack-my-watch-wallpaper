# Huawei Watch GT (454 × 454)

Faces for the round 454 × 454 Huawei watches on LiteOS (Gadgetbridge screen code `HWHD02`): the
owner's original Watch GT, and the GT 2 46 mm and GT 2e, which read layout version 1.

**State on 2026-12-10:** the faces are built and checked by the tests. The owner's
original Watch GT has the three full faces (no battery; heart rate, temperature and steps centred),
and the owner confirmed that they look right. Before any install, read [What is not known yet](#what-is-not-known-yet).

The owner's watch turned out to be the **original Watch GT** (2018). Its Bluetooth name is
`HUAWEI WATCH GT-…`; a GT 2 would show as `HUAWEI WATCH GT 2-…`. It has the same 454 × 454 screen.
It accepts faces from outside Huawei's store, through Gadgetbridge.

| File | What it is |
|---|---|
| `faces/illimani.py` | The Illimani faces: one dial, three drawings of the mountain, and a basic test face |
| `face_format.py` | Writes a face in the watch's format and reads it back |
| `FORMAT.md` | The file format: what has been seen, what is reported, what is guessed |
| `face_lab.py` | Looks inside any `.hwt` (for studying the format) |
| `GADGETBRIDGE.md` | How to install with Gadgetbridge, and why not with Huawei Health |
| `install_face.sh` | Copies a face to the phone over adb and opens Gadgetbridge |
| `design/` | The mock-ups the design was chosen from (`aceptadas.svg`) |

## Build

```bash
python3 -B -m huawei_watch_gt.faces.illimani
```

This writes the following in `huawei_watch_gt/faces/`:

- `illimani_nevado`, `illimani_mezcla` and `illimani_capas`, each as a `.hwt` and a `.png`. The
  `.png` is the face drawn back from its `.hwt`.
- `illimani_prueba`, which keeps only the background, the hour and the minute.

Look at the `.png` files before installing. The watch writes heart rate, temperature, steps and
altitude in its own font. The preview uses a stand-in font for them.

## Install

See [GADGETBRIDGE.md](GADGETBRIDGE.md).

The first time, install `illimani_prueba.hwt`. It uses only parts read in existing faces for this
screen. If it shows the time correctly, install one of the three full faces.

## What is not known yet

- Whether seconds as digits (values 63 and 64), temperature (4) and altitude (8) show exact values.
  They come from Huawei's code list, and no other 454 × 454 face read so far uses them. The faces
  that use them look right on the watch, but each number was not compared with the watch's own.
- How the watch writes its own numbers: the font, whether a unit or `%` comes with them, and how a
  text is aligned in its box (`FORMAT.md`, type 3).
- The second mark: it is a mark that goes round the ring, not a ring that fills up second by second.
  Filling would need an arc element, which layout version 1 is not known to have.

## Make another face

Copy `faces/illimani.py` and change `background()`, the positions at the top and the `TEXTS` list.
What the format imposes:

- The screen is 454 × 454. Anything outside the circle is not shown.
- Images have transparency. A digit image only needs the digit itself.
- Each image must stay under about 690 KB once encoded. The faces here stay under 60 KB.
- Draw order is element order: the background first.
