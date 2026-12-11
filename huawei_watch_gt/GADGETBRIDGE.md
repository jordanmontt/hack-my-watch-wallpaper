# Gadgetbridge and the Huawei Watch GT

## Why Gadgetbridge and not Huawei Health

Huawei Health only installs faces from Huawei's store. To try your own face on a watch through
Health, you need a HUAWEI ID with Huawei's "certified designer (watch face)" permission, which Huawei
grants after a review
([Huawei's watch face design tools](https://developer.huawei.com/consumer/en/doc/content/themes-design-tools-0000001054531194)).
Gadgetbridge installs any `.hwt` whose screen code matches the watch, with no account.

## What it needs

- A Gadgetbridge release with Huawei watch face upload. The official app from F-Droid has it.
  No patch is needed, unlike the Redmi Smart Band 2.
- The watch paired in Gadgetbridge. A watch can be connected to only one app at a time. Gadgetbridge
  explains how to move a watch from Huawei Health without a factory reset:
  [Huawei/Honor pairing](https://gadgetbridge.org/basics/pairing/huawei-honor-pairing/). Do not reset the watch.
- Only if pairing fails with "Authentication key negotiation failed": the owner's Huawei account ID
  (17 digits), typed by the owner as "Auth key" (long-press the watch on the discovery page). The
  guide shows where to find it. The owner's Watch GT paired without it.
- Huawei Health with all its permissions removed, so that it lets go of the watch. Do not unpair the
  watch in it: that invalidates the key.
- A firmware older than HarmonyOS 6.1. The Watch GT and GT 2 run LiteOS, so this should hold.

## What Gadgetbridge does with this watch (read in its source, December 2026)

- `HUAWEI WATCH GT-…` matches Gadgetbridge's "Huawei Watch GT" (`HuaweiWatchGTCoordinator`, names
  starting `huawei watch gt-`). It connects over Bluetooth LE.
- The Watchfaces / App manager entry is shown for every Huawei watch: seeing it does not prove the
  watch takes faces.
- The installer compares the `screen` of the `.hwt` with the size the watch reports when it
  connects (Watchface service 0x27, command 0x01, which also reports the highest face version the
  watch reads). If the watch never answers that command, Gadgetbridge has no size for it; opening a
  face may then fail or show a size of 0. That would be the first sign that this watch takes no
  faces.

## Install a face

1. Copy the `.hwt` to the phone: `zsh huawei_watch_gt/install_face.sh huawei_watch_gt/faces/illimani_prueba.hwt`
   copies it to Download and opens Gadgetbridge.
2. Open it with Gadgetbridge, either from the file manager ("Open with") or from Gadgetbridge's own
   file installer (the watch's card, then Watchfaces or App manager, then Install).
3. Gadgetbridge shows the preview and the title. Tap Install.
4. On the watch or in Gadgetbridge (Device → Watchfaces), pick the face.

Gadgetbridge refuses a face whose `screen` does not match the watch, with "resolution doesn't
match", and shows both sizes. That would mean the watch is not 454 × 454: the GT 2 42 mm is 390 × 390
(`HWHD01`). A size of `0*0` means the watch did not report one (see above).

If something fails, turn on Gadgetbridge's log (Settings → "Write log files"), try again, and pull
the log over adb for study:

```bash
adb shell find /sdcard/Android/data/nodomain.freeyourgadget.gadgetbridge -name gadgetbridge.log
```

## Problems found along the way

Tried on 2026-12-06 with the owner's original Watch GT. The installer accepted `illimani_prueba.hwt`
(so the watch reports 454 × 454), sent it in under two minutes, and the watch then listed
"Illimani prueba" among its faces. The owner confirmed that it looks right. The three full faces were
then installed the same way, and the watch lists them too.

- The list of installed faces is not refreshed after an install: leave the app manager and open it
  again to see the new face.
- Installing a new version of a face does not replace the old one: Gadgetbridge sends it under a new
  random name. Delete the old one first (long-press it in the list of installed faces, then Delete).
- After several installs in a row the watch disconnected, and Gadgetbridge stayed on "Authenticating"
  for at least 20 seconds. A later install worked. Cause unknown; the watch's battery had been
  at 20 % earlier.
- The installer's "Install" button stays active after the upload. Do not tap it again: it sends the
  file a second time. The notification says when the upload is complete.
