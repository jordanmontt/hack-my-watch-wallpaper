# Redmi Smart Band 2: watch face file format

Worked out by comparing official faces from Xiaomi's public store, and confirmed by installing a
face written from scratch (`faces/retro_lcd.py`). [face_format.py](face_format.py) is the code for
what this page describes.

The store answers without login:

    https://watch-appstore.iot.mi.com/api/watchface/prize/detail?model=mijia.watch.m69gl&id=269210023

Store IDs for this band are 269210001–269210122 (digital faces) and 269219950–269219953
(photo-style faces). The built-in faces are 269110001 "Digital show" and 269110002 "Walk it out".

## The plain file

All numbers are big-endian.

| Offset | Content |
|---|---|
| `0x000` | 20 ASCII digits: `0015020113` + 3-digit face number + `0000200` |
| `0x014` | title length (1 byte), then the title |
| `0x064` | 26 flag bytes: face type (1 = digital, 2 = photo-style), number alignment, which widgets exist |
| `0x07E` | widget table. Each widget has a fixed position; an entry is x, y, width, height (u16), image count (u8), image offset (u32). Number widgets add one offset per extra digit |
| `0x470` | preview, 122 × 224 |
| `0xD9F0` | background 172 × 320, then all other images |

Images are opaque RGB565, big-endian, uncompressed. Digits are ten frames stored one after another,
drawn side by side at the frame width.

The band lists an installed face under the ID `269210` followed by the file's face number.

## Widgets and flags

Flag bytes are counted from `0x64`.

| Table position | Widget | Flag |
|---|---|---|
| `0x07E` | background | always |
| `0x098`, `0x0BF`, `0x0CC` | battery: level images (11), `%` image, number (3 digits) | byte 14: `0x80`, `0x10`, `0x08` |
| `0x108`, `0x119`, `0x126` | month (2 digits), delimiter image, day (2 digits) | byte 15: `0x80` month, `0x40` delimiter, `0x20` day |
| `0x173`, `0x180` | weekday images (21: Monday to Sunday in English, then simplified and traditional Chinese), AM/PM images (6: AM and PM, in the same three languages; the band shows none when it displays 24 hours) | byte 17: `0x80`, `0x40` |
| `0x18D`, `0x19A`, `0x1A7`, `0x1B4`, `0x1C1` | hour tens, hour ones, colon, minute tens, minute ones | byte 18: `0xD8` for the four digits, `0x20` colon |
| `0x1DB`, `0x1E8` | seconds tens, ones | byte 18: `0x03` |
| `0x1F5`, `0x229` | steps: progress images (11), number (5 digits) | byte 19: `0x80`, `0x08` |
| `0x26E`, `0x27B` | heart rate: "no value" image, number (3 digits) | byte 20: `0x20` and `0x10` (always seen together) |
| `0x29E`, `0x2D2` | calories: progress images (11), number (4 digits) | byte 21: `0x80`, `0x08` |

Other flag bytes:

- Byte 0: face type.
- Bytes 1–6: how the battery, month, day, steps, heart rate and calories numbers are laid out.
  `0x00` left, `0x20` right, `0x40` centred. This comes from official faces: the icon sits left of
  the `0x00` numbers and right of the `0x20` ones. Bit `0x80` probably adds leading zeros: month
  and day have `0x80` in all 98 digital faces that could be read. Right alignment without
  leading zeros (`0x20`) is confirmed on the band.
- Bytes 7–13: `00 00 00 00 04 70 40` in every official face (two end in `80`).
- Byte 24: `0x10` in 89 of 98 faces. The others have `0xD0` or `0xF0`, probably for analog hands.

The flags of `faces/retro_lcd.py` and of `faces/retro_lcd_table.py` (with AM/PM):

    01 40 80 80 00 00 40 00 00 00 00 04 70 40 00 e0 00 00 d8 08 30 00 00 00 10 00
    01 20 80 80 20 20 40 00 00 00 00 04 70 40 08 e0 00 c0 d8 08 30 00 00 00 10 00

Not found: a blood oxygen widget. None of the 98 readable digital faces shows it. Positions
`0xA5`, `0x202`, `0x20F`, `0x2AB` and `0x2B8` hold label images, one per language.

Tried on the band (firmware 2.1.78), in space that every official face leaves empty:

- Byte 22 turns on a widget of unknown meaning: level images at `0x2F9` (`0x80`), label images at
  `0x306` and `0x313` (`0x40`, `0x20`), number at `0x320` (3 digits, `0x10`). It read 100 both
  before and after a blood oxygen measurement with another result, so **do not present it as blood oxygen**.
- Byte 16 with images at `0x137`, and byte 23 with images at `0x343`, showed nothing.

## The store's wrapper

Most store files are wrapped:

| Offset | Content (little-endian) |
|---|---|
| 0 | magic `AF AF AF 02` |
| 4 | plain size (u32), a checksum (u32), packed size (u32), a checksum (u32), zero (u32) |
| 24 | block count (u16), then one u16 per block: bit 15 = compressed, the rest = size |
| … | the blocks: LZO1X, 4096 plain bytes each |

The two checksums are not identified (CRC32 variants, Adler, FNV, xxHash and Murmur do not match).
They are not needed: the band accepts the plain file. One store face, "Fresh youth" (269219950),
is served unwrapped.

## Installing over Bluetooth

Gadgetbridge's Xiaomi protocol is used as is. What the band answers:

- Install result codes: 0 verification failed, 1 install failed, 2 installed, 3 installed and in
  use. Fuller message definitions than Gadgetbridge's are in
  [AstroBox-NG-Module-Pb](https://github.com/AstralSightStudios/AstroBox-NG-Module-Pb)
  (`wear_watch_face.proto`).
- While it installs a face, the band lists it under the ID `Dial install...`.
- The band activates the new face by itself about four seconds after the upload.

## Sources

- Store lookup: [aurysian-yan/get-mi-watchface](https://github.com/aurysian-yan/get-mi-watchface).
- Formats of other Xiaomi devices, which this band does **not** use:
  [ooflet/Mi-Create](https://github.com/ooflet/Mi-Create) and
  [ptrinh/miband-hack](https://github.com/ptrinh/miband-hack) (Mi Band 8 family),
  [RedKage/Xiaomi_Band_Tools](https://github.com/RedKage/Xiaomi_Band_Tools) (Redmi Watch 3 Active),
  [bernardmotoni/n69face-editor](https://github.com/bernardmotoni/n69face-editor) (Smart Band 9 Active).
