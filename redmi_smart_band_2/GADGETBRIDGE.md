# Gadgetbridge and the Redmi Smart Band 2

## Which Gadgetbridge accepts these faces

Gadgetbridge pairs with the band and shows its data, but its installer rejects this band's face
files ("not a watchface"). The fix is proposed upstream:

**[Gadgetbridge pull request 7484](https://codeberg.org/Freeyourgadget/Gadgetbridge/pulls/7484)**,
"Redmi Smart Band 2: Install watchfaces" (opened 2026-11-30, not merged yet).

- Once it is merged and released, the normal Gadgetbridge (F-Droid) is all you need. To check a
  version, open a `.bin` in its installer: it must show the face's name and preview.
- Until then, build Gadgetbridge with that change applied.

### Building it with the change

Needs the Android SDK and Java 21. The Gradle cache takes about 2.6 GB.

```bash
git clone -b redmi-smart-band-2-watchfaces https://codeberg.org/jordanmontt/Gadgetbridge.git
```

```bash
cd Gadgetbridge && ./gradlew assembleMainlineNopebble
```

```bash
adb install -r app/build/outputs/apk/mainline/nopebble/*.apk
```

The `MainlineNopebble` variant installs beside the official app under its own name. Only one of
the two may be connected to the band at a time. The band has to be added in the new app with its
pairing key; the key stays valid as long as the band is not factory-reset.

A build signed with a different key cannot replace an installed one without uninstalling it, which
loses that app's pairing. Keep the pairing key somewhere safe.

## Known problems, checked on firmware 2.1.78

| Problem | State |
|---|---|
| The installer does not recognise the band's face files | fixed by pull request 7484 |
| Right after an upload the band lists the new face with the ID `Dial install...`; Gadgetbridge fails on that and shows no face list until the app manager is reopened | fixed by pull request 7484 |
| Gadgetbridge sends "set watchface" as soon as the upload ends, while the band is still installing; the band answers `ack: 0`. The band's later "install result" message (subtype 5) is logged as unknown. Harmless: the band activates the face by itself | not reported yet |
| The install reply arrives in a field Gadgetbridge's message definition lacks (field 9), so the status is read as 0. Harmless so far | not reported yet |
| Staying on the installer screen after the upload sends the file a second time | not reported yet |
| Another device, seen while reading the code and not tried: Redmi Watch 3 Active faces are parsed without an ID (`parseAsWatchfaceV3`), though the install command sends one | not reported yet |

The store's wrapped files (`AF AF AF 02`, see [FORMAT.md](FORMAT.md)) and photo-style faces are
not recognised by the proposed change either.
