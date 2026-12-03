# /IOTCONNECT-Enabled: mobile-remote-sensor

This is the /IOTCONNECT-enabled version of the Arduino example.

Original Arduino README:
- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/common/mobile-remote-sensor/README.md

**Boards:** UNO Q and VENTUNO Q, with the same `python/main.py`. Setup for each board is under [How to Use in App Lab](#how-to-use-in-app-lab).

## Overview
This version adds /IOTCONNECT telemetry, a device template and command handling so the app can publish telemetry and receive commands from /IOTCONNECT. The same `python/main.py` connects through the relay client on the UNO Q, or through the [/IOTCONNECT brick](../../bricks/iotconnect/README.md) on either board.

## What This Adds
- /IOTCONNECT wiring (relay client on the UNO Q, /IOTCONNECT brick on either board)
- Device template for telemetry + commands
- Optional commands (if defined below)
- Optional debug logs for telemetry send

App Lab folder: `/home/arduino/ArduinoApps/<APP_LAB_FOLDER>`

## Files
- `python/main.py` (/IOTCONNECT-enabled app code)
- `config.json` (telemetry/command definitions)
- `mobile-remote-sensor-dashboard-template.json` (exported /IOTCONNECT dashboard, see below)
- `dashboard-images/` (the title panel and status images the dashboard shows)

## Additional Hardware Required

This app streams sensor data from a smartphone to the board. The board itself needs no extra hardware, but you need:

**Smartphone (iOS or Android):**
- With the **Arduino IoT Remote** app installed
- On the same network as the board (the app pairs by scanning the QR code shown in the web UI)

## Device Template
Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQMRS`
- Template name: `UnoQMobileRemoteSensor`

## /IOTCONNECT Dynamic Dashboard

Dashboard template file: [mobile-remote-sensor-dashboard-template.json](mobile-remote-sensor-dashboard-template.json)

What it shows: a status image driven by `state` (`connected`, `disconnected`), a gauge of `compass`, the latest `status` and `state`, a bar chart of recent `x`, a latest-values panel, 2 one-click command buttons and a panel for sending any command by hand.

The widgets load their images from `https://avnetpublicaccess.s3.us-east-1.amazonaws.com/images/arduino/`, so upload the 3 files in [dashboard-images/](dashboard-images/) to that bucket path before importing (the file names must stay the same).

Import into /IOTCONNECT:
1. Open /IOTCONNECT and go to **Dashboard**.
2. Click **Import Dashboard** and upload the JSON file linked above.
3. Save it and map it to your device. The file is bound to the UNO Q device `unoQ0` on the `arduino`
   master template; on import, remap it to whichever device on that template runs this example.
4. Open the dashboard in live mode and run the app: the widgets populate from telemetry.

## Telemetry Fields
| Field | Type |
| --- | --- |
| `UnoQdemo` | `STRING` |
| `interval_sec` | `INTEGER` |
| `state` | `STRING` |
| `x` | `DECIMAL` |
| `y` | `DECIMAL` |
| `z` | `DECIMAL` |
| `gyro_x` | `DECIMAL` |
| `gyro_y` | `DECIMAL` |
| `gyro_z` | `DECIMAL` |
| `mag_x` | `DECIMAL` |
| `mag_y` | `DECIMAL` |
| `mag_z` | `DECIMAL` |
| `compass` | `DECIMAL` |
| `barometer` | `DECIMAL` |
| `brightness` | `DECIMAL` |
| `battery` | `DECIMAL` |
| `sound_level` | `DECIMAL` |
| `sound_pitch` | `DECIMAL` |
| `lat` | `DECIMAL` |
| `lon` | `DECIMAL` |
| `sensor_json` | `STRING` |
| `status` | `STRING` |

`x`, `y`, `z` are the phone accelerometer. `state` is the phone link (`connected` / `disconnected`); a telemetry message is sent immediately on each link change with `status` set to `sensor_connected` or `sensor_disconnected`. `sensor_json` carries the raw datapoint from the phone. Sensors the phone does not report arrive as `0`.

## Commands
| Command | Parameters |
| --- | --- |
| `set-interval` | `seconds` |

The phone streams many datapoints per second; telemetry is rate-limited to one message every `interval_sec` seconds (default 2).

## How to Use in App Lab

On either board, start in App Lab: open **Examples**, pick the example and click **Copy and edit app**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/mobile-remote-sensor/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/mobile-remote-sensor/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Run the app, pair the phone from the web UI, and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/mobile-remote-sensor/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml`, turns `python/iotc_relay_client.py` into a
   shim so `main.py` runs unchanged on the brick, and copies the device credentials that `credentials.sh` saved in
   section 3 (`/home/arduino/.iotconnect`, or `/opt/demo` if you created it) into `<APP_LAB_FOLDER>/data/iotconnect`.
   If it reports `Missing .../iotcDeviceConfig.json`, run section 3 again, or point it at the folder with
   `--creds-from <folder>`. Delete `data/iotconnect` before exporting or sharing the app.
2) Run the app, pair the phone from the web UI, and verify telemetry in /IOTCONNECT.
   The first start installs the brick's /IOTCONNECT SDK, so the board needs internet access then. In App Lab's app
   logs, `Connected to /IOTCONNECT` confirms the link; if it does not appear, see
   [main README section 6](../../README.md#6-run-the-app-and-confirm-telemetry).

## Notes
- If the example sends telemetry only on user action, you will not see data until that action occurs.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.
