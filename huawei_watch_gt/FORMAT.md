# The Huawei watch face format (`.hwt`), 454 × 454

What `face_format.py` writes and reads. Worked out on 2026-12-03 from community write-ups and from
reading community faces for the same screen in memory. On 2026-12-06 an original Watch GT showed a face with
a background and the time digits (types 0 and 6, values 59 to 62) correctly. The full faces
look right on it too, though each number was not compared with the watch's own.

Each line says how sure it is:

- **seen**: read in faces made by others, and `face_format.py` reads those faces back correctly.
  It also re-encodes their images byte for byte.
- **reported**: written down by others who installed faces, not seen here.
- **guess**: our reading, untested.

## The package

A `.hwt` is a zip (seen):

| File | What it is |
|---|---|
| `description.xml` | Root `HwTheme`: `title`, `title-cn`, `author`, `designer`, `screen` (`HWHD02` = 454 × 454), `version` |
| `preview/cover.jpg` | The picture Gadgetbridge shows before installing. We write a PNG under this name: Android reads pictures by content (guess, harmless: Gadgetbridge only displays it) |
| `com.huawei.watchface` | The face. In some older faces it is a zip holding `watchface.bin` |

Gadgetbridge accepts the file when `screen` matches the size the watch reports. It then sends only
`com.huawei.watchface`, under a random name; `version` is shown, not sent (seen in its source:
`HuaweiFwHelper`, `HuaweiInstallHandler`, `HuaweiWatchfaceManager`). For the Huawei Health app,
Huawei lists `version` 2.5 to 2.7 for the GT 2 46 mm; we write 2.5.1, as in a community face for
this screen.

## `com.huawei.watchface`

Little endian (seen):

```
u16 layout version | u16 layout length | u32 table length | u32 data length | u32 0
layout   (protobuf)
table    (u32 offset, u32 length) per image; offsets count from the start of the data
data     8-byte marker, then the images one after another
```

- The four lengths add up to the file size.
- Marker: `55 55 55 55 01 00 00 01` in two faces, `2E 2E 2E 2E 01 00 00 01` in another. Its meaning
  is unknown; we write the first.
- The first image starts at offset 8, right after the marker.
- Images are named by their place in the table, from `"001"`. `001` is a 250 × 250 thumbnail that
  no element uses. It is probably what the watch shows in its list of faces (guess).

## Images

Seen:

- An 8-byte header: `u16 0x2345`, `u16 0x8888` (BGRA), `u16 width`, `u16 height`.
- Then one 32-bit word per pixel: `0xAARRGGBB`, so the bytes are B, G, R, A, with straight alpha.
- A run is three words: `0x23456789`, the pixel, the count.
- Faces use runs for 4 or more equal pixels. A pixel that happens to equal `0x23456789` is written
  as a run of 1. Runs carry on from one row to the next.
- Transparent pixels are all zero.

A GT 2e is reported to crash on an image of about 690 KB or more, encoded.

## Layout, version 1

The layout is a series of records. Each record is field 1, an element, then fields 2 and 3, each
holding the face's title (seen). An element has its type in field 1, and its body in a field that
depends on the type (seen):

| Type | Body field | Body |
|---|---|---|
| 0 image | 2 | 1 image name, 2 x, 3 y (top-left) |
| 1 hand | 3 | 1 image, 2–5 rectangle x y w h, 6–7 point of the image placed on the rectangle's centre, 8 start angle, 9 end angle (32-bit floats), 10 value |
| 3 text | 5 | 1–4 rectangle, 5–7 colour R G B, 8 value, 9 `0`, 10 `1`, 11 font, 12 alpha |
| 6 digit | 8 | 1 x, 2 y (top-left), 3 value, 4 `5`, 10 a message of 15 strings: the image for digit 0, 1, 2… |

- Elements are drawn in order, the first at the back (reported).
- A digit element shows one digit. The hour takes two elements, tens and ones, which may share the
  same ten images (seen).
- Text is written by the watch in its own font.
- In type 3, field 10 is probably the alignment, with 1 for centred (guess, from the Theme Studio
  schema's `Text`). Every face seen uses 1. Field 9 is always 0.
- Fonts seen: 134 with an 18-pixel box, 135 with 20, 138 with 25.

Values (the number the watch fills in):

| Code | Value | Seen in a 454 × 454 face as |
|---|---|---|
| 59, 60, 61, 62 | hour tens, hour ones, minute tens, minute ones | digit |
| 63, 64 | second tens, second ones | not seen here; Huawei's code list (guess for this watch) |
| 0, 2, 9 | steps, heart rate, battery | text |
| 4, 8 | temperature, altitude | not seen here; Huawei's code list (guess) |
| 51, 52, 70, 71, 17 | month, weekday, day tens, day ones, date | digit, digit, digit, digit, text |
| 150, 153, 154 | hour, minute, second hand | hand |
| 157, 161, 163 | heart rate, steps, battery as a ratio | hand |

The second hand in one face is a dot turning around the screen centre. Its rectangle is the whole
screen and its point lies outside the image. Ours uses the same idea for the mark on the ring.

Layout version 2, used by newer watches, is a different protobuf (`watchface` with `Element`,
`Layer`, `Container`). Huawei Theme Studio has a schema for it. The faces read for this screen use
version 1, and so does `face_format.py`.

## Signatures

There is no signature in the file. Watches on HarmonyOS 6.1 and some later firmware want a
signature from Huawei's servers at install time, so Gadgetbridge cannot install faces on those
(reported: [Gadgetbridge issue 6005](https://codeberg.org/Freeyourgadget/Gadgetbridge/issues/6005)).
The GT 2 runs LiteOS, and self-made faces are reported to install on a GT 2e.

## Sources

- [huawei-hwt-from-scratch](https://github.com/lclpsoz/huawei-hwt-from-scratch): a face built from
  nothing, installed on a Watch Fit 3.
- [huawei-watchface-editor FORMAT.md](https://github.com/404foundOwO/huawei-watchface-editor/blob/main/FORMAT.md):
  the binary, value codes, screen codes.
- [hwt-gt2e research notes](https://github.com/Silenttttttt/hwt-gt2e/blob/main/docs/WATCHFACE_RESEARCH.md):
  454 × 454 faces on a GT 2e, the size limit, element order.
- [Huawei_Watchface_Unpacker](https://github.com/zhy8388608/Huawei_Watchface_Unpacker): Theme Studio's
  layout schema (version 2).
- Gadgetbridge's Huawei code: `service/devices/huawei/HuaweiFwHelper.java`,
  `HuaweiWatchfaceManager.java`, `devices/huawei/HuaweiInstallHandler.java`.

To look inside a face:

```bash
python3 -B -m huawei_watch_gt.face_lab scan FILE_OR_URL
```
