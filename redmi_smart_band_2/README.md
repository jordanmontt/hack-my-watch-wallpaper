# Redmi Smart Band 2

Faces for the Redmi Smart Band 2 (hardware M2225B1, model code `mijia.watch.m69gl`, screen
172 × 320). Checked on firmware 2.1.78.

| File | What it is |
|---|---|
| `faces/retro_lcd.py` | The example face. Your own faces go next to it |
| `faces/retro_lcd_table.py` | The same style with weekday, date, and a table of battery, heart rate, steps and AM/PM; it also writes a version with seconds, for a band that shows 24 hours |
| `face_format.py` | Writes a face in the band's file format and reads it back |
| `FORMAT.md` | The file format |
| `face_lab.py` | Looks inside official faces from Xiaomi's store (for studying the format) |
| `install_face.sh` | Sends a face to the band through Gadgetbridge, over adb |
| `GADGETBRIDGE.md` | Which Gadgetbridge accepts these faces, and its known problems with this band |

Run every command from the top folder of the repository.

## What you need

- Python 3.9 or newer.
- The band paired in a Gadgetbridge that knows this band's face format. Until
  [the change](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/7484) is in a release, that
  means a build with the change applied: see [GADGETBRIDGE.md](GADGETBRIDGE.md).
- Optional: `adb` and a USB cable, to copy the file and tap through the installer automatically.

## Make a face

Copy `faces/retro_lcd.py` to a new name, for example `faces/my_face.py`, and change it:

| To change | Where |
|---|---|
| Name shown in Gadgetbridge, name of the files written | `NAME`, `FILE` |
| Colours | `BG`, `INK`, `GHOST_ALPHA` |
| Position and size of each number | `BLOCKS`: x, y, digit width, digit height, stroke, gap, digit count |
| Frame, lines, icons, labels | `background()` |
| Which widgets exist | `FLAGS` and the `face.widget(...)` calls in `build()` |

What the band imposes:

- The screen is 172 × 320. Every widget must fit inside it (the writer checks this).
- Images are **opaque**: there is no transparency. A digit image must contain the background behind
  it. The example does this by cutting the background under the first digit and drawing on top.
- Digits of one number sit side by side, one image width apart. So everything a digit image covers
  must look the same at each digit position.
- A pure black background (`0, 0, 0`) has not been tried.
- Official faces use images up to 110 × 110. The example's time digits are 54 × 96.
- The band keeps **one** custom face. A new install replaces the old one.
- Widgets that are worked out: battery, month, day, weekday, AM/PM, hour, minute, second, steps,
  heart rate, calories ([FORMAT.md](FORMAT.md)). Analog hands are not.

To add a widget the example does not use (say battery): call
`face.widget(f.BATTERY, x, y, frames, digits=3)` in `build()` and set its bit in `FLAGS`. Copy the
flag values from an official face that has the same widget:

```bash
python3 -B -m redmi_smart_band_2.face_lab scan 269210008
```

## Build it

```bash
python3 -B -m redmi_smart_band_2.faces.retro_lcd
```

This writes `faces/retro_lcd.bin` and `faces/retro_lcd.png`. The PNG is drawn by reading the
`.bin` back the way the band does, so if the PNG looks right the file is right. **Look at the PNG
before installing.**

## Install it

With adb (phone unlocked, USB debugging on, band connected in Gadgetbridge):

```bash
zsh redmi_smart_band_2/install_face.sh redmi_smart_band_2/faces/retro_lcd.bin
```

The script finds the Gadgetbridge that is installed and switched on. It taps buttons by their
text, in **English, Spanish or French**: for another language, add the texts at the top of the
script. With several devices in Gadgetbridge, or if the script stops, do it by hand:

1. Copy the `.bin` to the phone's Downloads folder.
2. Gadgetbridge → Devices → the band's **App manager** icon → the round **Install** button → pick
   the file.
3. Tick the box that says you understand the risk, press **Install**.
4. When the progress ends, press Back. Staying on that screen sends the file again.

The band switches to the new face by itself about four seconds after the upload.

## If the band shows black

Long-press the band's screen and pick the built-in **Digital show** face, or activate it from
Gadgetbridge's list of installed faces. Nothing is damaged: a face is only data. A face in the
wrong format installs normally and then shows black.

If a face you built shows black, compare it with an official one (`face_lab scan`) instead of
trying variants.

**Do not factory-reset the band** to recover. A reset invalidates the pairing key, and getting a
new one needs the official app and a Xiaomi account.

## Open questions

- Whether the band can show blood oxygen on a face: no official face does, and the one unknown
  widget found does not follow the measurement ([FORMAT.md](FORMAT.md)).
- Whether Gadgetbridge can also install photo-style faces (type 2): not tried.
- The two checksums of the store's wrapper ([FORMAT.md](FORMAT.md)). Not needed: the band takes
  the unwrapped file.
- Whether the Xiaomi Smart Band 8 Active (`mijia.watch.m69bgl`, same hardware) uses the same
  format: likely, not checked.
