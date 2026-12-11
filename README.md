# Hack my watch wallpaper

Home-made wallpapers (watch faces) for smart watches and bands, written as small Python scripts and
installed with [Gadgetbridge](https://gadgetbridge.org), without the maker's app. Free software.

<img src="redmi_smart_band_2/faces/retro_lcd.png" width="172" alt="The Retro LCD face: date, hour over minute, heart rate and steps on a grey-green LCD">
<img src="redmi_smart_band_2/faces/retro_lcd_table.png" width="172" alt="The Retro LCD table face: weekday and date, hour over minute, then battery, heart rate, steps and AM/PM">

Each device has its own folder with the face scripts, the description of its file format and the
tools used to work that format out.

| Device | Folder | State |
|---|---|---|
| Redmi Smart Band 2 (`mijia.watch.m69gl`) | [redmi_smart_band_2](redmi_smart_band_2/README.md) | Works: time, date, weekday, battery, heart rate and steps confirmed on the band. Needs a Gadgetbridge that includes [this change](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/7484) |
| Huawei Watch GT and GT 2 46 mm (`HWHD02`, 454 × 454) | [huawei_watch_gt](huawei_watch_gt/README.md) | Works: the Illimani faces are on a Watch GT and look right. Any Gadgetbridge with Huawei watch face upload |

## Build a face

Python 3.9 or newer, nothing to install. From the top folder:

```bash
python3 -B -m redmi_smart_band_2.faces.retro_lcd
```

This writes `retro_lcd.bin` (the face) and `retro_lcd.png` (the face drawn back from that file) in
`redmi_smart_band_2/faces/`. The device's README says how to change the design and how to install it.

`-B` keeps Python from writing `__pycache__` folders.

## What is here

| Path | What it is |
|---|---|
| `drawing.py` | Drawing shared by all devices: canvas, filled paths and strokes, seven-segment digits, pixel font, condensed stroke font, PNG output |
| `redmi_smart_band_2/`, `huawei_watch_gt/` | One device each: its faces, file format, tools |
| `docs/new-device.md` | How the format of a device was worked out, as steps to repeat for another one |
| `tests/` | `python3 -B -m unittest discover -s tests` (no network needed) |
| `AGENTS.md` | Short instructions for AI coding agents working in this repository |

## Another device

[docs/new-device.md](docs/new-device.md) describes the method: find the device's official faces,
compare a few of them, write the smallest face that copies their structure. A wrong format is
harmless (the screen stays black until another face is chosen), but read the safety notes there first.

## Notes

- This project is not affiliated with Xiaomi or with Gadgetbridge.
- No official watch face is included. The tools read official faces from the maker's public store
  into memory, to study their structure; they do not save them.
- Licence: [MIT](LICENSE).
