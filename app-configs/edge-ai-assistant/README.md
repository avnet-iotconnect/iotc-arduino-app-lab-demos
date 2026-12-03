# /IOTCONNECT-Enabled: edge-ai-assistant

This is the /IOTCONNECT-enabled version of the Arduino example.

Original Arduino README:
- https://github.com/arduino/app-bricks-examples/blob/main/inspirational/platform_unoq/edge-ai-assistant/README.md
- VENTUNO Q variant (same `app.yaml`; the `llm` brick runs Qwen 3-4B Instruct on that board's NPU, and the copy has
  a longer system prompt):
  https://github.com/arduino/app-bricks-examples/blob/main/inspirational/platform_ventunoq/edge-ai-assistant/README.md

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
- `edge-ai-assistant-dashboard-template.json` (exported /IOTCONNECT dashboard, see below)
- `dashboard-images/` (the title panel and the three assistant-state images the dashboard shows)

The upstream `python/prompts.py` and `python/system_prompt.txt` are used unchanged from your App Lab copy of the example.

## Device Template
Quickstart: use the shared master template at `app-configs/arduino-app-lab-template.json`. It is imported once during onboarding and contains the telemetry fields and commands of every example, so a single device can run all of them.
- Template code: `arduino`
- Template name: `arduino`

Optional: `device-template.json` in this folder is a per-example template containing only this app's fields. Import it and bind a separate device to it if you prefer one template per example.
- Template code: `UnoQEAA`
- Template name: `UnoQEdgeAiAssistant`

## /IOTCONNECT Dynamic Dashboard

Dashboard template file: [edge-ai-assistant-dashboard-template.json](edge-ai-assistant-dashboard-template.json)

What it shows: the assistant's state as an image (thinking, answered, ready, driven by `status`), the latest
prompt and response previews, a gauge and a bar chart of `processing_time_ms`, the latest values of the chat
telemetry, an **Ask** button with a canned question, a **Clear** button and the command panel for your own
`ask <question>`. The widgets use the images in [dashboard-images/](dashboard-images/), served from
`https://avnetpublicaccess.s3.us-east-1.amazonaws.com/images/arduino/`.

Import into /IOTCONNECT:
1. Open /IOTCONNECT and go to **Dashboard**.
2. Click **Import Dashboard** and upload the JSON file linked above.
3. Save the imported dashboard and map it to your device on the `arduino` master template (the file is bound to
   a VENTUNO Q device named `ventunoQ0`; a UNO Q device on the same template works the same way).
4. Open the dashboard in live mode, run the app and ask it something: the images and values populate from telemetry.

## Telemetry Fields
| Field | Type |
| --- | --- |
| `UnoQdemo` | `STRING` |
| `model` | `STRING` |
| `source` | `STRING` |
| `message_count` | `INTEGER` |
| `prompt_preview` | `STRING` |
| `prompt_chars` | `INTEGER` |
| `response_preview` | `STRING` |
| `response_chars` | `INTEGER` |
| `processing_time_ms` | `INTEGER` |
| `status` | `STRING` |

Each prompt produces two messages: `status` = `requested` when it is sent to the model, and `complete` (with the response preview and timing) when streaming ends. `source` is `web_ui` or `iotconnect` depending on where the prompt came from. Previews are trimmed to 200 characters. `processing_time_ms` is a useful gauge of on-device inference speed.

## Commands
| Command | Parameters |
| --- | --- |
| `ask` | `prompt` |
| `clear-chat` | `(none)` |

`ask` sends a prompt to the local model from /IOTCONNECT; the answer streams to the web UI and its preview is returned in telemetry. The parameter can be plain text (`What is an Arduino?`) or JSON (`{"prompt":"What is an Arduino?"}`).

## How to Use in App Lab

On either board, start in App Lab: open **Examples**, pick the example and click **Copy and edit app**. Note the folder
name App Lab gives the copy (`<APP_LAB_FOLDER>` below, under `/home/arduino/ArduinoApps`). Then follow the steps for
your board in the App Lab terminal.

### On the UNO Q

Prerequisites: sections 1 to 4 of the [main README](../../README.md) (onboarded device, relay service installed).

1) Copy the /IOTCONNECT-enabled python files and the relay client into the app:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/edge-ai-assistant/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/ && \
   cp /opt/demo/iotc_relay_client.py /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   ```
   **Or, with the /IOTCONNECT brick** instead of the relay client (same `main.py`, telemetry and commands):
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/edge-ai-assistant/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER>
   ```
   `bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --remove` goes back to the relay client.
2) Get the model onto the board, once: the default on the UNO Q is **Qwen 3.5 0.8B** (507 MB). The first time you run the app on a board without the `llm` brick's default model, App Lab sees that it is missing and asks you to download it; accept and wait. To download ahead of time, or to check, open your copy of the app, select the **Large Language Model (LLM)** brick in the **Bricks** section of the editor sidebar and open **AI Models**: the model's card under **Suggested models** shows **Download** or **Installed**. From the board's terminal instead: `arduino-app-cli model install llamacpp:Qwen3.5-0.8B-Q4_0`.
3) Run the app and verify telemetry in /IOTCONNECT.

### On the VENTUNO Q

Prerequisites: sections 1 to 3 of the [main README](../../README.md) (onboarded device). The VENTUNO Q has no relay
service, so the app connects through the /IOTCONNECT brick (main README, section 7).

1) Copy the /IOTCONNECT-enabled python files and add the /IOTCONNECT brick in direct mode:
   ```bash
   cp /home/arduino/iotc-arduino-uno-q-workshop/app-configs/edge-ai-assistant/python/* /home/arduino/ArduinoApps/<APP_LAB_FOLDER>/python/
   bash /home/arduino/iotc-arduino-uno-q-workshop/scripts/add_iotconnect_brick.sh <APP_LAB_FOLDER> --direct
   ```
   The script copies the brick into the app, lists it in `app.yaml`, turns `python/iotc_relay_client.py` into a
   shim so `main.py` runs unchanged on the brick, and copies the device credentials that `credentials.sh` saved in
   section 3 (`/home/arduino/.iotconnect`, or `/opt/demo` if you created it) into `<APP_LAB_FOLDER>/data/iotconnect`.
   If it reports `Missing .../iotcDeviceConfig.json`, run section 3 again, or point it at the folder with
   `--creds-from <folder>`. Delete `data/iotconnect` before exporting or sharing the app.
2) Get the model onto the board, once: the default on the VENTUNO Q is **Qwen 3-4B Instruct** (3.0 GB, runs on the NPU; the download takes a while). The first time you run the app on a board without the `llm` brick's default model, App Lab sees that it is missing and asks you to download it; accept and wait. To download ahead of time, or to check, open your copy of the app, select the **Large Language Model (LLM)** brick in the **Bricks** section of the editor sidebar and open **AI Models**: the model's card under **Suggested models** shows **Download** or **Installed**. From the board's terminal instead: `arduino-app-cli model install genie:qwen3_4b_instruct_2507`.

   <img src="../../images/app-lab-ai-models.png" alt="The AI Models tab of the LLM brick on a VENTUNO Q: Qwen 3-4B Instruct installed and in use" width="800">
3) Run the app and verify telemetry in /IOTCONNECT.
   The first start installs the brick's /IOTCONNECT SDK, so the board needs internet access then. In App Lab's app
   logs, `Connected to /IOTCONNECT` confirms the link; if it does not appear, see
   [main README section 6](../../README.md#6-run-the-app-and-confirm-telemetry).

## Notes
- The model runs entirely on the board; the first response after startup can take a while as the model loads. The
  upstream VENTUNO Q copy keeps 20 chat messages in memory instead of 10; this version keeps the UNO Q value
  (`llm.with_memory(10)`), change it if you want the longer memory.
- If the example sends telemetry only on user action, you will not see data until that action occurs.
- If you change the device template in /IOTCONNECT, re-create the device or update it to match these fields.
