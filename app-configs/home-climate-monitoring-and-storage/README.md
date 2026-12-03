# /IOTCONNECT-Enabled: home-climate-monitoring-and-storage

This is the /IOTCONNECT-enabled version of the Arduino example.

Original Arduino README:
- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/common/home-climate-monitoring-and-storage/README.md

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

## Additional Hardware Required

This app requires a Modulino Thermo sensor and a Qwiic cable to connect it to the board.

**Modulino Thermo Sensor:**
- [Arduino Modulino Thermo](https://store-usa.arduino.cc/products/modulino-thermo?srsltid=AfmBOooBjqt7UCtENS440MK_8stLHrxES2SVECgwXTJdztwZsh08Md51)

**Qwiic Cable:**
- [elechawk Qwiic Cable](https://www.amazon.com/elechawk-SparkFun-Development-Breadboard-Connector/dp/B08HQ1VSVL)

## Device Template
Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQHC`
- Template name: `UnoQHomeClimate`

## /IOTCONNECT Dynamic Dashboard

![home-climate-monitoring-and-storage dashboard](home-climate-dashboard.jpg)

Dashboard template file: [Home_Climate_dashboard_export.json](Home_Climate_dashboard_export.json)

Import into /IOTCONNECT:
1. Open /IOTCONNECT and go to **Dashboard**.
2. Click **Import Dashboard** and upload the JSON file linked above.
3. Save the imported dashboard and map it to the correct device/template.
4. Open the dashboard in live mode and verify widgets populate from telemetry.

## Telemetry Fields
| Field | Type |
| --- | --- |
| `temperature_c` | `DECIMAL` |
| `humidity` | `DECIMAL` |
| `dew_point` | `DECIMAL` |
| `heat_index` | `DECIMAL` |
| `absolute_humidity` | `DECIMAL` |
| `ts` | `INTEGER` |
| `UnoQdemo` | `STRING` |
| `interval_sec` | `INTEGER` |

## Commands
| Command | Parameters |
| --- | --- |
| `set-interval` | `seconds` |

## How to Use in App Lab

On either board, start in App Lab: open **Examples**, pick the example and click **Copy and edit app**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/home-climate-monitoring-and-storage/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/home-climate-monitoring-and-storage/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Run the app and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/home-climate-monitoring-and-storage/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml` and copies the device credentials from
   `/home/arduino/.iotconnect` into `<APP_LAB_FOLDER>/data/iotconnect`; `main.py` runs unchanged through the brick's
   relay-client shim. Delete `data/iotconnect` before exporting or sharing the app.
   This example includes a sketch, so the board needs the `arduino:zephyr` core 1.1.0 or newer, which the board update of section 1 of the main README installs (otherwise the app fails to start with `Invalid FQBN: board arduino:zephyr:ventunoq not found`).
2) Run the app and verify telemetry in /IOTCONNECT.

## Notes
- If the example sends telemetry only on user action, you will not see data until that action occurs.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.

