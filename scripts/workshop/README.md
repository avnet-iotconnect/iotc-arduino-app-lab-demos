# Workshop Fleet Preparation

For the person who prepares a room of UNO Q boards before a workshop, so that attendees start with a board that is
updated, named, on the workshop Wi-Fi, onboarded to /IOTCONNECT and running the
[visual-inspection](../../app-configs/visual-inspection/README.md) app by itself. An attendee then needs a
browser, not Arduino App Lab.

> [!IMPORTANT]
> **Status, December 2026:** neither script has run on a board or against /IOTCONNECT yet.
> - `provision_fleet.py` was tested on a PC against a stand-in for the /IOTCONNECT REST API and a stand-in for
>   `adb`: a first run, a second run, a lost manifest, a reflashed board, a board without `/opt/demo`, a wrong
>   password. Its REST calls are the ones the i.MX 95 onboarding portal uses against `awspoc`.
> - `board_prep.sh` was run only against stand-ins for the board's commands. The App Lab CLI commands it uses
>   (`system set-name`, `app new --from-app`, `app brick config --model`, `properties set default`) were taken
>   from the source of App Lab CLI 0.15.0, not tried.
>
> Prepare one board from start to finish, and see it online in /IOTCONNECT after a power cycle, before you
> prepare the rest. Then update this note.

## What You Need

- A PC with Python 3.8 or later and `adb` (Android platform-tools), and the boards on USB.
- In /IOTCONNECT: the solution key and an administrator login of the account, an entity for the event (the
  boards' entities are created under it) and the device template, `arduino` or `UnoQVI`.
- The workshop access point's name and password.
- Optional: a ready-made model, see [The Ready-Made Model](#the-ready-made-model).

## Steps

1. **Update each board** and restart it: section 1 of the [main README](../../README.md). This takes about half
   an hour per board, so run several at once.
2. **Clone this repository on each board:** section 2 of the main README.
3. **Prepare each board.** In the board's terminal:
   ```bash
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/workshop/board_prep.sh \
     --wifi "<workshop SSID>" "<password>" --model /home/arduino/workshop-model
   ```
   It names the board `unoq-XXXX` after its Wi-Fi MAC address, saves the workshop Wi-Fi, installs the relay
   service, creates the `visual-inspection` app with the lab's files, installs the model, makes the app start
   with the board and starts it once. It ends with a readiness report. Run it again any time.
4. **Give each board its /IOTCONNECT identity.** On the PC, with the boards on USB:
   ```bash
   python scripts/workshop/provision_fleet.py list --env-file ../iotc.env
   python scripts/workshop/provision_fleet.py provision --env-file ../iotc.env --event MDT \
     --parent-entity <entity GUID> --template-guid <template GUID>
   ```
   `list` prints the GUIDs to pass. `--env-file` names a file outside the repository with `IOTC_SOLUTION_KEY`,
   `IOTC_ADMIN_USER` and `IOTC_ADMIN_PASS`, one `KEY=VALUE` per line; `IOTC_ENV` defaults to `poc` and `IOTC_PF`
   to `aws`. `--dry-run` shows what would happen. For every board `adb` sees, the script creates the entity
   `<event><device id>` and the device `unoq<last 6 digits of the MAC>` in it, writes `iotcDeviceConfig.json` to
   `/opt/demo` and restarts the relay service. The board makes its own key and certificate: the private key
   never leaves it.
5. **Print the cards:**
   ```bash
   python scripts/workshop/provision_fleet.py cards --portal-url <sign-up page>
   ```
   One card per board: its name, device id, the address of its inspection page and its board code.
6. **Check the fleet.** Power every board on the workshop access point and look at the device list of the event's
   entity in /IOTCONNECT: every device must show as connected.

## The Manifest

`provision` keeps `workshop-fleet.csv` in the current folder: seat number, board name, adb serial, MAC, device id,
entity, entity GUID and a six-character board code for each board. The board code is what ties an attendee to a
board at sign-up. Keep the file: a board that is in it is never created twice, and a lost manifest means new
board codes. Do not commit it.

A board that was reflashed after it was provisioned has lost its certificate. The script then stops for that
board and asks you to delete its device in /IOTCONNECT first.

## The Ready-Made Model

Every board should hold a model for the lab's pictures before the day, so that an attendee who does not train one
still has a working station. App Lab stores a model it installs as a folder, with a `model.yaml` and the `.eim`
file, under `/home/arduino/.arduino-bricks/models/custom-ei/`. To put the same model on every board:

1. Train the model and install it on one board from App Lab, as the [lab guide](../../app-configs/visual-inspection/LAB.md) describes.
2. Copy its folder from that board to the PC: `adb pull /home/arduino/.arduino-bricks/models/custom-ei/<folder> workshop-model`.
3. Copy it to each board: `adb push workshop-model /home/arduino/workshop-model`, then pass
   `--model /home/arduino/workshop-model` to `board_prep.sh`.

This has not been tried: check on the second board that the app's page names the model under **Model in use**.
