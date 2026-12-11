#!/bin/zsh
# install_face.sh <face.bin>: send a face to the Redmi Smart Band 2 through Gadgetbridge, over adb.
#
# Needs: phone unlocked, USB debugging on, the band connected in a Gadgetbridge that knows this
# band's face format (the patched build, or an official one that includes the change).
# It uses the Gadgetbridge that is installed and switched on; set APP=<package> to choose.
# The buttons are found by their text, in English, Spanish or French (FACES to DOWNLOADS below).
# Doing it by hand instead is four taps: see "Install it" in README.md.
set -e
[ -f "$1" ] || { echo "usage: $0 face.bin"; exit 1; }
[ "$(adb get-state 2>/dev/null)" = "device" ] || {
  echo "no phone over adb: plug it in, unlock it and accept the USB debugging prompt"; exit 1; }

# Regular expressions for the lines that screen() prints.
FACES='(Installed watchfaces|Esferas instaladas|Cadrans installés)'
APPS="(App Manager|Gestor de aplicaciones|Gestionnaire d'application)"
CONNECTED='device_status [|] (Connected|Conectado|Connecté)'
DISCONNECTED='device_status [|] (Not connected|No conectado|Non connecté)'
INSTALL='[|] (Install|Instalar|Installer)( [|]|$)'
ROOTS='(Show roots|Mostrar raíces|Afficher les répertoires racines)'
DOWNLOADS='title [|] (Downloads?|Descargas|Téléchargements) [|]'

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

tap() {      # tap the first element whose line matches $1
  for try in 1 2 3 4 5; do
    line=$(screen | grep -E -- "$1" | head -1)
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
if ! screen | grep -qE "$FACES"; then
  tap "bottom_nav_devices"; sleep 1
  if [ "$(screen | grep -c "device_name |")" -gt 1 ]; then
    echo "Gadgetbridge has several devices: install by hand (see README.md)"; exit 1
  fi
  if screen | grep -qE "$DISCONNECTED"; then   # tapping the band's card connects it
    tap "device_name"
    for try in 1 2 3 4 5 6 7 8; do
      sleep 5
      screen | grep -qE "$CONNECTED" && break
    done
    screen | grep -qE "$CONNECTED" || { echo "the band did not connect"; exit 1; }
  fi
  tap "$APPS"; sleep 2
fi
tap "$INSTALL"; sleep 4
tap "$ROOTS"; sleep 2
tap "$DOWNLOADS"; sleep 2
tap "title [|] $name"; sleep 3
screen | grep -E "item_details|infoTextView" | cut -c1-200
tap "installConfirmationCheckBox"; sleep 1
tap "installButton"
echo "uploading (about 10 KB per second), then the band installs for a few seconds..."
sleep $(( $(stat -f %z "$1") / 9000 + 12 ))
adb shell input keyevent KEYCODE_BACK     # leave the installer: staying there re-sends the file
echo "done. The band switches to the new face by itself."
