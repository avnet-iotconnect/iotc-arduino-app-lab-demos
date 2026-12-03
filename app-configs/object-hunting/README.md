# /IOTCONNECT-Enabled: object-hunting

This is the /IOTCONNECT-enabled version of the Arduino example.

Original Arduino README:
- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/common/object-hunting/README.md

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
- `object-hunting-dashboard-template.json` (exported /IOTCONNECT dashboard, see below)
- `dashboard-images/` (the title panel and status images the dashboard shows)

## Additional Hardware Required

This app requires a USB camera. On the UNO Q it also needs a powered USB hub, because the UNO Q's single USB-C port is also its power input. On the VENTUNO Q, plug the device straight into one of the board's two USB-A ports; no hub is needed.

**USB Camera Recommendations:**
- [Logitech Brio 101](https://www.amazon.com/dp/B085TFF7M1?ref_=ppx_hzsearch_conn_dt_b_fed_asin_title_14&th=1)
- [Logitech Brio 101 (alternate listing)](https://www.amazon.com/Logitech-Webcam-Meetings-Streaming-Built/dp/B0BXGFFSL1)
- [Logitech Brio 300](https://www.amazon.com/Logitech-Reduction-Microphone-ceritified-Correction/dp/B09RGJWVG7/ref=sr_1_1?crid=1XGN6Z1TUMVER&dib=eyJ2IjoiMSJ9.b3jaFFykcIf7kAnwccsMPHXCrukugU3u-uQ8p41y2Cu-Xv0MJUA4oqvKkMbPzMhOPd2povyLUViBRE62Pz5-MPpEYLxILzpFZnJr6DA1FG2hcHIEO0YNDEcwsGDq909_Fle4j_EGkZhlpLKyFrCyaN0iIoPGotyuJDwcoB7MIp8qOsxfgAzR5-cAKTcxEtEQgfdnHZbwGfsxEd2k86d5SYiHnrQZ_u8yrndqAQh8aC4fswkQoi8t8rtHdLtsJJljKdErkEa1QhOgIz4ZxOHdmaNwM45Zdtpf-GLdKgpxi3k.RJZSn1oXn6BYwPdwWlTF_Yd1BlSOF35BmkjcwDWhJmc&dib_tag=se&keywords=logitech+brio+300&qid=1771353155&s=electronics&sprefix=logitech+brio+300%2Celectronics%2C165&sr=1-1)

**Powered USB Hub Recommendations (UNO Q):**
- [Sabrent 4-Port USB Hub](https://www.amazon.com/dp/B07H2ZS1B5?ref=cm_sw_r_cp_ud_dp_700AHY8JWV8DF6AR7V2Q&ref_=cm_sw_r_cp_ud_dp_700AHY8JWV8DF6AR7V2Q&social_share=cm_sw_r_cp_ud_dp_700AHY8JWV8DF6AR7V2Q&th=1)

> [!NOTE]
> Most USB cameras should work, but the models above have been tested and verified.

> [!IMPORTANT]
> When using a powered USB hub on the UNO Q, Arduino App Lab will no longer recognize the board via USB. You will need to connect to the board using the **Network** option instead.

## Device Template
Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQOH`
- Template name: `UnoQObjectHunting`

## /IOTCONNECT Dynamic Dashboard

Dashboard template file: [object-hunting-dashboard-template.json](object-hunting-dashboard-template.json)

What it shows: a status image driven by `class_name_1` (`person`, `cell phone`, `bottle`, `cup`), a gauge of `max_confidence`, the latest `class_name_1` and `class_name_2`, a bar chart of recent `detection_count`, a latest-values panel, 2 one-click command buttons and a panel for sending any command by hand.

The widgets load their images from `https://avnetpublicaccess.s3.us-east-1.amazonaws.com/images/arduino/`, so upload the 5 files in [dashboard-images/](dashboard-images/) to that bucket path before importing (the file names must stay the same).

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
| `detection_count` | `INTEGER` |
| `max_confidence` | `DECIMAL` |
| `avg_confidence` | `DECIMAL` |
| `detections_json` | `STRING` |
| `status` | `STRING` |
| `class_name_1` | `STRING` |
| `confidence_1` | `DECIMAL` |
| `class_name_2` | `STRING` |
| `confidence_2` | `DECIMAL` |
| `class_name_3` | `STRING` |
| `confidence_3` | `DECIMAL` |
| `class_name_4` | `STRING` |
| `confidence_4` | `DECIMAL` |

## Commands
| Command | Parameters |
| --- | --- |
| `set-interval` | `seconds` |
| `set-confidence` | `confidence` |

## How to Use in App Lab

On either board, start in App Lab: open **Examples**, pick the example and click **Copy and edit app**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/object-hunting/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/object-hunting/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Run the app and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/object-hunting/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml`, turns `python/iotc_relay_client.py` into a
   shim so `main.py` runs unchanged on the brick, and copies the device credentials that `credentials.sh` saved in
   section 3 (`/home/arduino/.iotconnect`, or `/opt/demo` if you created it) into `<APP_LAB_FOLDER>/data/iotconnect`.
   If it reports `Missing .../iotcDeviceConfig.json`, run section 3 again, or point it at the folder with
   `--creds-from <folder>`. Delete `data/iotconnect` before exporting or sharing the app.
2) If App Lab asks to download an AI model the first time you run the app, accept and wait for the download to
   finish (see "AI models" in [main README section 7](../../README.md#7-ventuno-q-notes)).
3) Run the app and verify telemetry in /IOTCONNECT.
   The first start installs the brick's /IOTCONNECT SDK, so the board needs internet access then. In App Lab's app
   logs, `Connected to /IOTCONNECT` confirms the link; if it does not appear, see
   [main README section 6](../../README.md#6-run-the-app-and-confirm-telemetry).

### Optional: the brick-native `main.py` (both boards)

A version written directly against the brick's API is in [`brick/main.py`](brick/main.py). With the brick installed
(either board), copy it over `python/main.py`:
```bash
cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/object-hunting/brick/main.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/main.py
```
To go back to the relay client on the UNO Q, copy the original `python/main.py` back first, then run
`bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove`:
```bash
cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/object-hunting/python/main.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/main.py
```

## Notes
- If the example sends telemetry only on user action, you will not see data until that action occurs.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.

## Live video (KVS brick)

With the [KVS brick](../../bricks/kvs/README.md) installed (`bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_kvs_brick.sh <APP_LAB_FOLDER>`)
and Video Streaming enabled on the device template, this example also streams the camera to /IOTCONNECT Video
Streaming (Kinesis Video Streams). `main.py` creates the brick when it is present and runs unchanged without it.
