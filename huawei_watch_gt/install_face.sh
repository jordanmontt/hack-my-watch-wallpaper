#!/bin/zsh
# install_face.sh <face.hwt>: copy a face to the phone and open Gadgetbridge, over adb.
#
# Needs: phone unlocked, USB debugging on, Gadgetbridge installed and the watch paired in it.
# The script does the copying; the last taps are done on the phone (they are in GADGETBRIDGE.md,
# "Install a face"), because the button texts depend on the phone's language.
# It uses the Gadgetbridge that is installed and switched on; set APP=<package> to choose.
set -e
[ -f "$1" ] || { echo "usage: $0 face.hwt"; exit 1; }
[ "$(adb get-state 2>/dev/null)" = "device" ] || {
  echo "no phone over adb: plug it in, unlock it and accept the USB debugging prompt"; exit 1; }
if [ -z "$APP" ]; then   # the official app (F-Droid) first, then the nightlies
  enabled=$(adb shell pm list packages -e | tr -d '\r')
  for p in nodomain.freeyourgadget.gadgetbridge nodomain.freeyourgadget.gadgetbridge.nightly \
           nodomain.freeyourgadget.gadgetbridge.nightly_nopebble; do
    if echo "$enabled" | grep -qx "package:$p"; then APP=$p; break; fi
  done
fi
[ -n "$APP" ] || { echo "no Gadgetbridge is installed and switched on"; exit 1; }

name=$(basename "$1")
adb push "$1" "/sdcard/Download/$name" >/dev/null
# Let the file pickers see it at once.
adb shell am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE \
  -d "file:///sdcard/Download/$name" >/dev/null 2>&1 || true
adb shell monkey -p "$APP" -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1
echo "using $APP"
echo "copied to Download/$name and opened Gadgetbridge."
echo "On the phone: the watch's card -> Watchfaces (or App manager) -> + / Install -> Download -> $name -> Install."
