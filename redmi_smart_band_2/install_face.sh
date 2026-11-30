#!/bin/zsh
# install_face.sh <face.bin>: send a face to the Redmi Smart Band 2 through Gadgetbridge, over adb.
#
# Needs: phone unlocked, USB debugging on, the band connected in a Gadgetbridge that knows this
# band's face format (the patched build, or an official one that includes the change).
# It uses the Gadgetbridge that is installed and switched on; set APP=<package> to choose.
# The button texts below are French, the language of the phone this was written on: change them
# to your phone's language (the lines that call tap or grep with a quoted text).
# Doing it by hand instead is four taps: see "Install it" in README.md.
set -e
[ -f "$1" ] || { echo "usage: $0 face.bin"; exit 1; }
if [ -z "$APP" ]; then   # patched build first, then the official app (F-Droid), then the nightly
  enabled=$(adb shell pm list packages -e --user "$(adb shell am get-current-user | tr -d '\r')" nodomain.freeyourgadget.gadgetbridge | tr -d '\r')
  for p in nodomain.freeyourgadget.gadgetbridge.nightly_nopebble nodomain.freeyourgadget.gadgetbridge \
           nodomain.freeyourgadget.gadgetbridge.nightly; do
    if echo "$enabled" | grep -qx "package:$p"; then APP=$p; break; fi
  done
fi
[ -n "$APP" ] || { echo "no Gadgetbridge is installed and switched on"; exit 1; }
echo "using $APP"
name=$(basename "$1")

screen() {   # every text or clickable element on screen: "(x,y) id | text | description"
  adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1
  adb shell cat /sdcard/ui.xml | python3 -I -c '
import re, sys, xml.etree.ElementTree as ET
for n in ET.fromstring(sys.stdin.read()).iter("node"):
    text, desc, rid = n.get("text") or "", n.get("content-desc") or "", (n.get("resource-id") or "").split("/")[-1]
    if not (text or desc) and n.get("clickable") != "true":
        continue
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
    print(f"({(x1 + x2) // 2},{(y1 + y2) // 2}) {rid} | {text} | {desc}")'
}

tap() {      # tap the first element whose line contains $1
  for try in 1 2 3 4 5; do
    line=$(screen | grep -F -- "$1" | head -1)
    if [ -n "$line" ]; then
      adb shell input tap $(echo "$line" | sed -E 's/^\(([0-9]+),([0-9]+)\).*/\1 \2/' | tr ' ' '\n')
      echo "tapped: $1"
      return 0
    fi
    sleep 1
  done
  echo "not on screen: $1"; exit 1
}

adb push "$1" "/sdcard/Download/$name" >/dev/null 2>&1
adb shell am force-stop com.android.documentsui 2>/dev/null || true
adb shell monkey -p $APP -c android.intent.category.LAUNCHER 1 >/dev/null 2>&1; sleep 2
if ! screen | grep -q "Cadrans installés"; then
  tap "bottom_nav_devices"; sleep 1
  if screen | grep -q "device_status | Non connecté"; then   # tapping the band's card connects it
    tap "device_name"
    for try in 1 2 3 4 5 6 7 8; do
      sleep 5
      screen | grep -q "device_status | Connecté" && break
    done
    screen | grep -q "device_status | Connecté" || { echo "the band did not connect"; exit 1; }
  fi
  tap "Gestionnaire d'application"; sleep 2
fi
tap "| Installer"; sleep 4
tap "Afficher les répertoires racines"; sleep 2
tap "title | Téléchargements"; sleep 2
tap "title | $name"; sleep 3
screen | grep -E "item_details|infoTextView" | cut -c1-200
tap "installConfirmationCheckBox"; sleep 1
tap "installButton"
echo "uploading (about 10 KB per second), then the band installs for a few seconds..."
sleep $(( $(stat -f %z "$1") / 9000 + 12 ))
adb shell input keyevent KEYCODE_BACK     # leave the installer: staying there re-sends the file
echo "done. The band switches to the new face by itself."
