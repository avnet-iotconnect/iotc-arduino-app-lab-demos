# /IOTCONNECT-Enabled: air-quality-monitoring

This is the /IOTCONNECT-enabled version of the Arduino example.

Original Arduino README:
- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/common/air-quality-monitoring/README.md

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

## Device Template
Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQAQM`
- Template name: `UnoQAirQualityMonitoring`

## /IOTCONNECT Dynamic Dashboard

![air-quality-monitoring dashboard](aqm-dashboard.jpg)

Dashboard template file: [aqm-dashboard-template.json](aqm-dashboard-template.json)

Import into /IOTCONNECT:
1. Open /IOTCONNECT and go to **Dashboard**.
2. Click **Import Dashboard** and upload the JSON file linked above.
3. Save the imported dashboard and map it to the correct device/template.
4. Open the dashboard in live mode and verify widgets populate from telemetry.

## Telemetry Fields
| Field | Type |
| --- | --- |
| `city` | `STRING` |
| `aqi` | `INTEGER` |
| `aqi_level` | `STRING` |
| `UnoQdemo` | `STRING` |
| `interval_sec` | `INTEGER` |

## Commands
| Command | Parameters |
| --- | --- |
| `set-city` | `city` |
| `set-interval` | `seconds` |

## How to Use in App Lab

On either board, start in App Lab: open **Examples**, pick the example and click **Copy and edit app**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/air-quality-monitoring/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/air-quality-monitoring/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Get a free AQICN API token at https://aqicn.org/data-platform/token/ (just an email address, delivered
   instantly) and replace `"demo"` with your token on line 21 of `python/main.py`:
   ```python
   API_TOKEN = "demo"  # <-- replace "demo" with your real token
   ```
   App file editing can be done directly in the Arduino App Lab interface on the same page you Run/Stop the app
   from; the file saves to the board automatically.
3) Run the app and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/air-quality-monitoring/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml`, turns `python/iotc_relay_client.py` into a
   shim so `main.py` runs unchanged on the brick, and copies the device credentials that `credentials.sh` saved in
   section 3 (`/home/arduino/.iotconnect`, or `/opt/demo` if you created it) into `<APP_LAB_FOLDER>/data/iotconnect`.
   If it reports `Missing .../iotcDeviceConfig.json`, run section 3 again, or point it at the folder with
   `--creds-from <folder>`. Delete `data/iotconnect` before exporting or sharing the app.
   This example includes a sketch, so the board needs the `arduino:zephyr` core 1.1.0 or newer, which the board update of section 1 of the main README installs (otherwise the app fails to start with `Invalid FQBN: board arduino:zephyr:ventunoq not found`).
2) Get a free AQICN API token at https://aqicn.org/data-platform/token/ (just an email address, delivered
   instantly) and replace `"demo"` with your token on line 21 of `python/main.py`:
   ```python
   API_TOKEN = "demo"  # <-- replace "demo" with your real token
   ```
   App file editing can be done directly in the Arduino App Lab interface on the same page you Run/Stop the app
   from; the file saves to the board automatically.
3) Run the app and verify telemetry in /IOTCONNECT.
   The first start installs the brick's /IOTCONNECT SDK, so the board needs internet access then. In App Lab's app
   logs, `Connected to /IOTCONNECT` confirms the link; if it does not appear, see
   [main README section 6](../../README.md#6-run-the-app-and-confirm-telemetry).

## Notes
- If the example sends telemetry only on user action, you will not see data until that action occurs.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.
- The default `API_TOKEN = "demo"` in `main.py` does **not** return real per-city data — it always returns the same fixed Shanghai sample reading (`aqi: 42`) for any recognized city name, and `"Unknown station"` for anything it doesn't recognize. Replace it with a real token (step 3 above) to get distinct air quality data for different cities.

