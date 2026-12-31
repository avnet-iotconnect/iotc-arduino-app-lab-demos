# Workshop Fleet Preparation

For the person who prepares a room of UNO Q boards before a workshop, so that attendees start with a board that is
updated, named, on the workshop Wi-Fi, onboarded to /IOTCONNECT and running the
[visual-inspection](../../app-configs/visual-inspection/README.md) app by itself. An attendee then needs a
browser, not Arduino App Lab. That includes a model the attendee trained: the board installs it from the
Edge Impulse project's API key ([The Model Installer](#the-model-installer)).

> [!IMPORTANT]
> **Status, 31 December 2026:** the dry run ran on one board, from the update to a served page and a model
> installed from an API key. That board had been onboarded for an earlier event and ran App Lab CLI 0.13.0. The
> results and the times are in the checklist of
> [PRESENTER-1H.md](../../app-configs/visual-inspection/PRESENTER-1H.md#the-dry-run). A second board, a phone and
> a power cycle by pulling the plug were not tried.
> - `provision_fleet.py` has run against /IOTCONNECT (`awspoc`) with that board on USB: `list`, `provision` to
>   the end (entity and device created, a certificate made on the board, the config written, the relay
>   restarted), `provision` again after `board_prep.sh` had renamed the board, and `cards`. The device showed as
>   connected. Four faults showed and are fixed:
>   - While a board is on no network, its Wi-Fi interface carries a random address that changes every few
>     minutes. The device id was taken from it. It now comes from the address the radio was made with.
>     `board_prep.sh` took the board's name from the same place and is fixed the same way.
>   - /IOTCONNECT answers a device id it does not know with HTTP 409, which the script took for a failure, so
>     no new board could be provisioned.
>   - /IOTCONNECT refuses a certificate it already has. A board that was onboarded before holds one: see
>     [The Manifest](#the-manifest).
>   - Restarting the relay ended the script's own `adb` shell.
>
>   Before that it was tested on a PC against a stand-in for the /IOTCONNECT REST API and a stand-in for `adb`:
>   a first run, a second run, a lost manifest, a reflashed board, a board without `/opt/demo`, a wrong password.
> - `board_check.sh` has run on that board, before and after the update. It gained a line for the clock: a
>   board whose clock is not yet set from the network can take the certificate of /IOTCONNECT for not yet valid,
>   and its relay service then does not connect.
> - `board_prep.sh` has run on that board three times with App Lab CLI 0.15.0: a first run, a second run with
>   `--wifi`, and a run with `--model`. Each ended with "No problems found". Two faults showed and are fixed:
>   - CLI 0.13.0 has neither `app brick config` nor `app restart --force`, so the script now stops on a board
>     with a CLI older than 0.15.0 and asks for the update.
>   - The readiness report gave the address of a Docker bridge as the board's IP address.
> - `model_agent.py` has run on that board: an install from the page, from the service itself and from the
>   cloud command `install-model`, a model that is in use, and a project without a trained model. The board
>   finds the project from the key alone. A wrong key and an app that does not start again were tried only on a
>   PC against stand-ins.
> - The app lost the relay service's connection once a minute while nobody used it, for 5 seconds each time, and
>   a cloud command that arrived then was lost. `python/main.py` of the example now keeps the connection.
> - Not fixed: after the relay service has lost and regained its connection to /IOTCONNECT, no command reaches
>   the board until the service is restarted. See
>   [PRESENTER-1H.md](../../app-configs/visual-inspection/PRESENTER-1H.md#where-attendees-get-stuck).
> - On that board `arduino-app-cli system check` asks to add the user to a group `fastrpc`, which does not exist
>   there. The app ran without it.
>
> See one board online in /IOTCONNECT after a power cycle by pulling the plug before you prepare the rest. Then
> update this note.

## The Files

| File | Where it runs | What it does |
| --- | --- | --- |
| `board_prep.sh` | On each board | Names the board, saves the workshop Wi-Fi, installs the relay service and the model installer, creates the app and makes it start with the board |
| `board_check.sh` | On a board | Reports what the board holds that the preparation depends on. Changes nothing |
| `provision_fleet.py` | On your PC, boards on USB | Creates each board's entity and device in /IOTCONNECT, keeps the manifest, prints the cards |
| `model_agent.py` | On each board, as a service | Installs an Edge Impulse model from a project API key, for attendees without App Lab |
| `portal/` | In AWS | The sign-up page for attendees and the fleet view for you |

## What You Need

- A PC with Python 3.8 or later and `adb` (Android platform-tools), and the boards on USB.
- In /IOTCONNECT: the solution key and an administrator login of the account, an entity for the event (the
  boards' entities are created under it) and the device template, `arduino` or `UnoQVI`.
- The workshop access point's name and password.
- Optional: a ready-made model, see [The Ready-Made Model](#the-ready-made-model).

## Steps

1. **Update each board** and restart it: section 1 of the [main README](../../README.md). This takes about half
   an hour per board, so run several at once.

   Check the free space first with `df -h /`. The update downloads the new container images before it removes
   the old ones. On the board of the dry run, which held the images of App Lab 0.13.0, 2.5 GB were free before
   the update and 0.1 GB at its lowest point. A board with less runs out of space on the way.

   Keep the terminal open until the update says `Upgrade completed. Restarting ...`. It ends with `Terminated`,
   because the update restarts the App Lab service it runs in.
2. **Clone this repository on each board:** section 2 of the main README.
3. **Prepare each board.** In the board's terminal:
   ```bash
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/workshop/board_prep.sh \
     --wifi "<workshop SSID>" "<password>" --model /home/arduino/workshop-model
   ```
   Run `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/workshop/board_check.sh` before and after: it
   reports the board's state and changes nothing.

   `board_prep.sh` names the board `unoq-XXXX` after its Wi-Fi MAC address and makes it reachable as
   `unoq-XXXX.local`, saves the workshop Wi-Fi, installs the relay service, creates the `visual-inspection` app
   with the lab's files, installs the model and the model installer, makes the app start with the board and
   starts it once. It ends with a readiness report. Run it again any time.

   It asks for the board's password once, for `sudo`, so run it in a terminal you can type in: the App Lab
   terminal, or `adb shell`. A command passed to `adb shell` has no terminal: use `adb shell -t` there.

   Add `--network-mode` to switch SSH on as well, as App Lab's network mode does. Attendees who have App Lab
   but whose USB ports are locked can then choose the board in App Lab over the workshop Wi-Fi, with the
   board's password. Leave it out if the boards should not accept SSH logins.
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
5. **Deploy the sign-up page** with the manifest: [portal/README.md](portal/README.md). Attendees create their
   /IOTCONNECT login there, with the event code and the board code from their card. It also serves the presenter's
   fleet view: every board with its latest values, and a command to all of them.
6. **Print the cards:**
   ```bash
   python scripts/workshop/provision_fleet.py cards --portal-url <sign-up page>
   ```
   One card per board: its name, device id, the address of its inspection page and its board code.
7. **Check the fleet.** Power every board on the workshop access point and open the fleet view, or the device list
   of the event's entity in /IOTCONNECT: every board must be reporting.

The hour itself is in [LAB-1H.md](../../app-configs/visual-inspection/LAB-1H.md) for attendees and
[PRESENTER-1H.md](../../app-configs/visual-inspection/PRESENTER-1H.md) for you, with the dates to work to and the
dry-run checklist.

## The Manifest

`provision` keeps `workshop-fleet.csv` in the current folder: seat number, board name, adb serial, MAC, device id,
entity, entity GUID and a six-character board code for each board. The board code is what ties an attendee to a
board at sign-up. Keep the file: a board that is in it is never created twice, and a lost manifest means new
board codes. Do not commit it.

A board that was reflashed after it was provisioned has lost its certificate. The script then stops for that
board and asks you to delete its device in /IOTCONNECT first.

A board that was onboarded before, by hand or for an earlier event, holds the certificate of that device, and
/IOTCONNECT accepts a certificate for one device only. For such a board the script keeps the old key and
certificate in `/opt/demo` under their names with the date and time added, and has the board make a new pair.
The board's earlier device stays in /IOTCONNECT, and the board no longer connects as it.

The root `.gitignore` leaves out `workshop-fleet.csv` and `workshop-cards.html`: both hold the board codes.

## The Model Installer

`board_prep.sh` installs `model_agent.py` as the service `iotc-model-agent`. It runs on the board itself, next to
the relay service, and listens on the Docker bridge address only (`172.17.0.1:8898`): the app can reach it, the
Wi-Fi network cannot. When the app hands it an Edge Impulse project API key, it has the board's App Lab service
build, download and install that project's model, selects the model for the app's brick, and stops and starts
the app. What the attendee does is in
[Install a Model without App Lab](../../app-configs/visual-inspection/README.md#install-a-model-without-app-lab).

`journalctl -u iotc-model-agent` shows each step of an install. The key is not in it.

In the dry run the board's App Lab service answered on `127.0.0.1:8800`, and an install took 75 seconds from
**Install** to the page coming back the first time (Edge Impulse builds the model) and about 30 seconds after
that. A key with the role **Ingestion + deployment** is enough.

## The Ready-Made Model

Every board should hold a model for the lab's pictures before the day, so that an attendee who does not train one
still has a working station. App Lab stores a model it installs as a folder, with a `model.yaml` and the `.eim`
file, under `/home/arduino/.arduino-bricks/models/custom-ei/`. To put the same model on every board:

1. Train the model and install it on one board from App Lab, as the [lab guide](../../app-configs/visual-inspection/LAB.md) describes.
2. Copy its folder from that board to the PC: `adb pull /home/arduino/.arduino-bricks/models/custom-ei/<folder> workshop-model`.
3. Copy it to each board: `adb push workshop-model /home/arduino/workshop-model`, then pass
   `--model /home/arduino/workshop-model` to `board_prep.sh`.

Instead of step 1, the model installer does the same without App Lab: on a prepared board, paste the project's API
key under **Use a model you trained** on the app's page.

This was tried on one board only: its own copy of the model and the app's choice of it were removed, and
`board_prep.sh --model` put the folder back and into use. Check on a second board that the app's page names the
model under **Model in use**.
