# Working out the face format of another device

This is the method that worked for the Redmi Smart Band 2, written as steps to repeat. It is
about Xiaomi devices, because that is the only family done so far; the approach (get official
faces, compare them, copy their structure) carries over to other makers, the addresses do not.

Steps 1 to 3 need no device at all.

## Why it is needed

Every device family stores faces in its own file format. A face in the wrong format still
uploads, installs and becomes "active", but the device cannot read it and shows a **black
screen**. For the Redmi Smart Band 2, three formats of related devices were tried first; all
three gave black. Guessing does not converge: read official files.

## Step 1: find the device's model code

Xiaomi names every wearable internally, for example `mijia.watch.m69gl` (Redmi Smart Band 2) or
`miwear.watch.n66gl` (Smart Band 9).

- Lists: [OpenWearWiki](https://github.com/PieTech-WS/OpenWearWiki)
  (`Writerside/topics/xiaomi-wearable-codes.md`),
  [firmware-archives-public](https://github.com/hrk666666/firmware-archives-public).
- Or from the official app: with the device bound, `adb logcat | grep "model='"` shows a line like
  `Device(did=..., model='mijia.watch.m69gl', name='Redmi Smart Band 2')`.

## Step 2: find official face IDs

Connect the device in Gadgetbridge and open its app manager: the device reports its built-in
faces. On the Redmi Smart Band 2 they are `269110001` and `269110002`, and store faces are close
by: `26921` + four digits. The store's answer for any ID also has a `recommend_list` with more
valid IDs.

```bash
python3 -B -m redmi_smart_band_2.face_lab --model mijia.watch.m69gl list 269210001 269210130
```

The address behind it needs no login (found via
[get-mi-watchface](https://github.com/aurysian-yan/get-mi-watchface)):
`https://watch-appstore.iot.mi.com/api/watchface/prize/detail?model=MODEL&id=ID`.
A built-in face returns a PNG, a store face returns the real file.

## Step 3: read official files

```bash
python3 -B -m redmi_smart_band_2.face_lab --model mijia.watch.m69gl head 269210023
```

Compare the first bytes with the formats already known:

| First bytes | Format | Devices | Where it is documented |
|---|---|---|---|
| `5A A5 34 12` | Mi Band 8 family | Band 7 Pro, 8, 9, 10, Redmi Watch 2–5 | [Mi-Create](https://github.com/ooflet/Mi-Create), [miband-hack](https://github.com/ptrinh/miband-hack) |
| `00 00 06 07 00 02 00 01` | Redmi Watch 3 Active | Redmi Watch 3 Active | [Xiaomi_Band_Tools](https://github.com/RedKage/Xiaomi_Band_Tools) `RW3ActivePacker.cs` |
| `CD AB 34 12` | compiled code + images | Smart Band 9 Active, Redmi Band 3 | [n69face-editor](https://github.com/bernardmotoni/n69face-editor) |
| `AF AF AF 02` | wrapper around the Redmi Smart Band 2 format | Redmi Smart Band 2, probably Band 8 Active | [here](../redmi_smart_band_2/FORMAT.md) |
| 20 ASCII digits | Redmi Smart Band 2, unwrapped | same | [here](../redmi_smart_band_2/FORMAT.md) |

If the file is wrapped or compressed, the block sizes usually give it away: for the Redmi Smart
Band 2 the plain size divided by the block count was 4096, and the first compressed bytes decoded
as LZO1X.

## Step 4: work out the layout by comparing faces

Take four or five official faces with different features (one with only the time, one with
everything). The questions, and the trick that answered each:

| Question | Trick |
|---|---|
| Where are the images? | Look for groups of x, y, width, height, count, offset where each image block ends exactly where the next begins. `face_lab scan` does this for the Redmi Smart Band 2 |
| Pixel format? | Sizes tell: 172 × 320 × 2 bytes = 16-bit colour. Byte order: decode both ways and keep the one where neighbouring pixels differ least |
| Which entry is which widget? | Image count: 10 = digits, 7 or 21 = weekdays, 11 = progress steps. Print one as text: `face_lab art ID OFFSET W H FRAME` |
| What do the flag bytes mean? | Line up the flags of several faces and see which bit goes with which widget |
| Transparent or opaque? | Count pure-black pixels in a digit image. Few of them, and background texture visible in the image, means opaque |

## Step 5: build the smallest face modelled on an official one

Copy an official face's structure exactly and change only the pictures. Keep every byte you do not
understand the same as in the official file. Draw the result back from your own file before
installing (`face_format.redraw` does that for the Redmi Smart Band 2).

## Step 6: install, and read what the device says

- Installed but black = wrong format or wrong details. Go back to step 3; do not guess variants.
- The name the device lists for a face is read from the file. A garbled or shifted name shows
  where the device looks for the title. On the Redmi Smart Band 2, a face in a wrong format was
  listed under a name read from byte 21: that gave the title's position before any official file
  had been seen.
- Xiaomi install result codes: 0 verification failed, 1 install failed, 2 installed, 3 installed
  and in use.
- Gadgetbridge's release builds hide `LOG.debug`; to see what the device answers, use a debug
  build or add `LOG.warn` lines.
- The device can only tell you so much. Someone has to look at the screen.

## Step 7: add the device here

Make a folder like `redmi_smart_band_2/`: a `face_format.py` that writes the format and draws a
file back, a `FORMAT.md`, a `faces/` folder with one face, and tests. `drawing.py` at the top is
shared. Add the device to the table in the top README. If Gadgetbridge rejects the file, it needs
a parser for the format: propose it upstream.

## Dead ends on the Redmi Smart Band 2, so they are not repeated

| Tried | Why it looked plausible | Result |
|---|---|---|
| Mi Band 8 format, five image encodings | Same app, same protocol, Gadgetbridge supports it | black |
| Redmi Watch 3 Active format | Same title position | black |
| Band 9 Active format (a real face with pictures swapped) | Direct successor (N69 after M69), same screen | black |
| Reproducing the `AF AF AF 02` wrapper | Official digital faces use it | not needed; its two checksums were never identified |
| Getting a face file from the official app's cache | It keeps downloads in `Android/data/com.xiaomi.wearable/files/WatchFace` | only works while the device is still bound to the account |

## Safety

- **Never factory-reset the device, and do not unpair it in the official app,** while you depend
  on its pairing key: either one invalidates the key, and a new one needs the official app and an
  account.
- A face is only data. A bad one shows black until another face is chosen on the device.
- Read official files in memory to study their structure. Do not keep or redistribute them.
- Firmware files are a different matter: do not experiment with those.
