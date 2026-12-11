# Hack my watch wallpaper

Home-made watch faces for smart bands and watches, one folder per device, installed with
Gadgetbridge. So far: the Redmi Smart Band 2 (`redmi_smart_band_2/`) and the Huawei Watch GT
(`huawei_watch_gt/`, working on the owner's watch). The top [README.md](README.md) has the layout.

## A new face for the Redmi Smart Band 2, the short way

The format is solved. Do not research it again.

1. Copy `redmi_smart_band_2/faces/retro_lcd.py` to a new name and change the design
   ([redmi_smart_band_2/README.md](redmi_smart_band_2/README.md), "Make a face").
2. `python3 -B -m redmi_smart_band_2.faces.<name>`, then look at the `.png` it writes.
3. Ask the owner, then `zsh redmi_smart_band_2/install_face.sh redmi_smart_band_2/faces/<name>.bin`.
   The phone must run a Gadgetbridge that knows this band's format:
   [redmi_smart_band_2/GADGETBRIDGE.md](redmi_smart_band_2/GADGETBRIDGE.md).

If the band shows black: it is not damaged. The owner long-presses the screen and picks "Digital
show". Compare the face with an official one (`face_lab scan`) instead of guessing variants.

## Another device

Follow [docs/new-device.md](docs/new-device.md) step by step.

## Commands

- Tests: `python3 -B -m unittest discover -s tests` (no network).
- Inspect an official face: `python3 -B -m redmi_smart_band_2.face_lab scan 269210023`.
- Everything runs from the top folder.

## Rules

- Python standard library only, always `python3 -B`.
- Do not commit, push or open a pull request before the owner has reviewed the changes.
- Do not leave files outside this folder: clones, build caches and scratch files go in a temporary
  folder.
- `local/` is private and ignored by git (the patched Gadgetbridge app, notes). Never publish it.
- Everything published here is MIT. Do not copy code from Gadgetbridge (AGPL) or other projects
  into this repository; link to it.
- Official face files are read in memory for study. Do not save or redistribute them.
- Never factory-reset a device and never unpair it in the maker's app: that invalidates the
  pairing key.
- The pairing key is the owner's to type. Do not ask for it and do not write it anywhere.
- Ask before installing anything on a device or a phone.
- Gadgetbridge problems found along the way go in the device's `GADGETBRIDGE.md`, not in a shared
  list.
