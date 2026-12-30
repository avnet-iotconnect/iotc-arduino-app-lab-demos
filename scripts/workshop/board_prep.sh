#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
#
# Prepares one UNO Q for a workshop. Run it ON the board (App Lab terminal, adb shell or SSH) as the board's
# user, after the App Lab update of README section 1 and with this repository cloned (README section 2).
#
# Usage: board_prep.sh [--wifi <ssid> <password>] [--model <folder>] [--app <name>] [--no-start]
#
#   --wifi <ssid> <password>  Save the workshop access point, so the board joins it by itself in the room
#   --model <folder>          A model folder (model.yaml + .eim, as App Lab stores it under
#                             ~/.arduino-bricks/models) to install and put in use: the ready-made model
#   --app <name>              Name of the app to create (default: visual-inspection)
#   --no-start                Do not start the app at the end (the first start downloads its container images)
#
# What it does, each step once (run it again any time):
#   1. names the board unoq-XXXX after its Wi-Fi MAC address, so every board in the room has its own name
#   2. saves the workshop Wi-Fi
#   3. installs the /IOTCONNECT relay service (scripts/unoq_setup.sh) and makes /opt/demo writable
#   4. creates the visual-inspection app from the Concrete Crack Detector example and copies the lab's files in
#   5. installs the ready-made model and selects it for the app
#   6. installs the model installer (model_agent.py), so a model can be put in use without App Lab
#   7. makes the app the board's default app: it starts by itself when the board boots
#   8. starts the app once, and prints a readiness report
#
# It does NOT give the board an /IOTCONNECT identity: scripts/workshop/provision_fleet.py does that from the PC.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
LAB_DIR="$REPO_DIR/app-configs/visual-inspection"
APPS_DIR="${ARDUINO_APP_CLI__APPS_DIR:-$HOME/ArduinoApps}"
EXAMPLES_DIR="${ARDUINO_APP_CLI__DATA_DIR:-/var/lib/arduino-app-cli}/examples"
MODELS_DIR="${ARDUINO_APP_BRICKS__CUSTOM_MODEL_DIR:-$HOME/.arduino-bricks/models}"
BRICK="arduino:visual_anomaly_detection"
DEMO_DIR="/opt/demo"
APP="visual-inspection"
WIFI_SSID=""
WIFI_PASS=""
MODEL_SRC=""
START=1
PROBLEMS=()

usage() { sed -n '/^# Usage:/,/^# What it does/p' "${BASH_SOURCE[0]}" | sed -e '$d' -e 's/^# \{0,1\}//'; }
step() { printf '\n== %s\n' "$1"; }
problem() { PROBLEMS+=("$1"); printf '   ! %s\n' "$1"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --wifi)
      [[ $# -ge 3 ]] || { echo "--wifi needs an SSID and a password" >&2; exit 2; }
      WIFI_SSID="$2"; WIFI_PASS="$3"; shift 2 ;;
    --model)
      [[ $# -ge 2 ]] || { echo "--model needs a folder" >&2; exit 2; }
      MODEL_SRC="$2"; shift ;;
    --app)
      [[ $# -ge 2 ]] || { echo "--app needs a name" >&2; exit 2; }
      APP="$2"; shift ;;
    --no-start) START=0 ;;
    -h | --help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done
APP_DIR="$APPS_DIR/$APP"

command -v arduino-app-cli > /dev/null || { echo "arduino-app-cli not found: run this on the board." >&2; exit 1; }
[[ -d "$LAB_DIR/python" ]] || { echo "Lab files not found at $LAB_DIR" >&2; exit 1; }
[[ "$(id -u)" -ne 0 ]] || { echo "Run this as the board's user, not as root: it asks for sudo itself." >&2; exit 1; }
echo "Some steps need sudo. Enter the board's password if asked."
sudo -v || { echo "sudo is needed." >&2; exit 1; }

# 1. A name of its own. The card on the board carries it, and <name>.local is its address in the room.
step "1. Board name"
WLAN="$(for d in /sys/class/net/wl*; do [[ -e "$d" ]] && { basename "$d"; break; }; done)"
MAC="$(cat "/sys/class/net/${WLAN:-none}/address" 2> /dev/null || true)"
if [[ -n "$MAC" ]]; then
  NAME="unoq-$(printf '%s' "$MAC" | tr -d ':' | tail -c 4)"
  if [[ "$(cat /etc/hostname)" == "$NAME" ]]; then
    echo "   already $NAME"
  elif arduino-app-cli system set-name "$NAME"; then
    echo "   set to $NAME"
  else
    problem "could not set the board name to $NAME"
  fi
else
  problem "no Wi-Fi interface found, so the board keeps the name $(cat /etc/hostname)"
fi

# 2. The workshop access point, saved next to the network the board is on now.
step "2. Workshop Wi-Fi"
if [[ -z "$WIFI_SSID" ]]; then
  echo "   skipped (no --wifi)"
elif ! command -v nmcli > /dev/null; then
  problem "nmcli not found: add the network '$WIFI_SSID' in App Lab's settings instead"
else
  sudo nmcli connection delete workshop-ap > /dev/null 2>&1 || true
  if sudo nmcli connection add type wifi con-name workshop-ap ${WLAN:+ifname "$WLAN"} ssid "$WIFI_SSID" \
    wifi-sec.key-mgmt wpa-psk wifi-sec.psk "$WIFI_PASS" \
    connection.autoconnect yes connection.autoconnect-priority 50 > /dev/null; then
    echo "   '$WIFI_SSID' saved: the board joins it when it is in range"
  else
    problem "could not save the network '$WIFI_SSID'"
  fi
fi

# 3. The relay service holds the device identity and the cloud connection, whatever app runs.
step "3. /IOTCONNECT relay service"
sudo mkdir -p "$DEMO_DIR" && sudo chown "$(id -un)" "$DEMO_DIR"
if systemctl cat iotc-relay > /dev/null 2>&1 && [[ -f "$DEMO_DIR/iotc_relay_client.py" ]]; then
  echo "   already installed"
elif sudo bash "$REPO_DIR/scripts/unoq_setup.sh"; then
  sudo chown "$(id -un)" "$DEMO_DIR"
  echo "   installed"
else
  problem "scripts/unoq_setup.sh failed: is the board online?"
fi

# 4. The app, as Part 1 of the lab guide makes it.
step "4. App $APP"
if [[ -f "$APP_DIR/app.yaml" ]]; then
  echo "   already at $APP_DIR"
else
  EXAMPLE="$(grep -rl --include=app.yaml -e "$BRICK" "$EXAMPLES_DIR" 2> /dev/null | head -1)"
  if [[ -z "$EXAMPLE" ]]; then
    problem "no example with the $BRICK brick under $EXAMPLES_DIR: update the board (README section 1)"
  elif arduino-app-cli app new "$APP" --from-app "$(dirname "$EXAMPLE")"; then
    echo "   created from $(dirname "$EXAMPLE")"
  else
    problem "could not create the app $APP"
  fi
fi
if [[ -f "$APP_DIR/app.yaml" ]]; then
  mkdir -p "$APP_DIR/python" "$APP_DIR/assets"
  cp "$LAB_DIR"/python/*.py "$APP_DIR/python/" && cp -r "$LAB_DIR"/assets/* "$APP_DIR/assets/" \
    && echo "   lab files copied" || problem "could not copy the lab files into $APP_DIR"
  if [[ -f "$DEMO_DIR/iotc_relay_client.py" ]]; then
    cp "$DEMO_DIR/iotc_relay_client.py" "$APP_DIR/python/"
  else
    problem "$DEMO_DIR/iotc_relay_client.py is missing, so the app cannot reach the relay service"
  fi
fi

# 5. The ready-made model: a folder with model.yaml and the .eim, taken from a board where App Lab installed it.
step "5. Ready-made model"
MODEL_ID=""
if [[ -z "$MODEL_SRC" ]]; then
  echo "   skipped (no --model): the app keeps the model it has"
elif [[ ! -f "$MODEL_SRC/model.yaml" ]]; then
  problem "$MODEL_SRC has no model.yaml"
else
  MODEL_ID="$(sed -n 's/^id:[[:space:]]*//p' "$MODEL_SRC/model.yaml" | head -1 | tr -d "\"'")"
  DEST="$MODELS_DIR/custom-ei/$(basename "$MODEL_SRC")"
  mkdir -p "$DEST" && cp -r "$MODEL_SRC"/. "$DEST"/ && chmod +x "$DEST"/*.eim 2> /dev/null
  # model.yaml names the model's files by absolute path: point them at this board's copy.
  SRC_PATH="$(sed -n 's/^[[:space:]]*CUSTOM_MODEL_PATH:[[:space:]]*//p' "$DEST/model.yaml" | head -1 | tr -d "\"'")"
  if [[ -n "$SRC_PATH" && "$SRC_PATH" != "$DEST" ]]; then
    sed -i "s|$SRC_PATH|$DEST|g" "$DEST/model.yaml"
  fi
  if [[ -z "$MODEL_ID" ]]; then
    problem "$MODEL_SRC/model.yaml has no id"
  elif [[ -f "$APP_DIR/app.yaml" ]] && arduino-app-cli app brick config "$APP_DIR" "$BRICK" --model "$MODEL_ID"; then
    echo "   $MODEL_ID installed at $DEST and in use"
  else
    problem "model copied to $DEST, but the app could not be set to use $MODEL_ID"
  fi
fi

# 6. The model installer: a service on the board that the app asks to install an Edge Impulse model.
step "6. Model installer"
AGENT_UNIT="/etc/systemd/system/iotc-model-agent.service"
if cp "$SCRIPT_DIR/model_agent.py" "$DEMO_DIR/model_agent.py" && sudo tee "$AGENT_UNIT" > /dev/null << UNIT
[Unit]
Description=/IOTCONNECT workshop model installer
After=network.target docker.service

[Service]
Type=simple
User=$(id -un)
Environment=AGENT_APP=$APP
ExecStart=/usr/bin/python3 -u $DEMO_DIR/model_agent.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
then
  sudo systemctl daemon-reload && sudo systemctl enable iotc-model-agent > /dev/null 2>&1
  if sudo systemctl restart iotc-model-agent; then
    echo "   installed: the app's page offers 'Use a model you trained'"
  else
    problem "the model installer service did not start: see 'journalctl -u iotc-model-agent'"
  fi
else
  problem "could not install the model installer"
fi

# 7. Start with the board: an attendee without App Lab only needs to power it.
step "7. Default app"
if [[ -f "$APP_DIR/app.yaml" ]] && arduino-app-cli properties set default "$APP_DIR"; then
  echo "   $APP starts when the board boots"
else
  problem "could not make $APP the default app"
fi

# 8. The first start downloads the container images and installs the Python packages: do it now, not in the room.
step "8. First start"
if [[ $START -eq 0 ]]; then
  echo "   skipped (--no-start)"
elif [[ -f "$APP_DIR/app.yaml" ]] && arduino-app-cli app start "$APP_DIR"; then
  echo "   started"
else
  problem "the app did not start: see 'arduino-app-cli app logs $APP_DIR'"
fi

step "Readiness of $(cat /etc/hostname)"
IP="$(hostname -I 2> /dev/null | awk '{print $1}')"
printf '   %-22s %s\n' "App Lab CLI" "$(arduino-app-cli version 2> /dev/null | head -1)"
printf '   %-22s %s\n' "Wi-Fi MAC" "${MAC:-unknown}"
printf '   %-22s %s\n' "IP address now" "${IP:-none}"
printf '   %-22s %s\n' "Free on /" "$(df -h --output=avail / | tail -1 | tr -d ' ')"
printf '   %-22s %s\n' "Relay service" "$(systemctl is-active iotc-relay 2> /dev/null || true)"
printf '   %-22s %s\n' "Model installer" "$(systemctl is-active iotc-model-agent 2> /dev/null || true)"
printf '   %-22s %s\n' "Inspection page" "http://$(cat /etc/hostname).local:7000${IP:+  or  http://$IP:7000}"
if [[ -f "$DEMO_DIR/iotcDeviceConfig.json" ]]; then
  printf '   %-22s %s\n' "/IOTCONNECT identity" "$(sed -n 's/.*"uid"[^"]*"\([^"]*\)".*/\1/p' "$DEMO_DIR/iotcDeviceConfig.json")"
else
  printf '   %-22s %s\n' "/IOTCONNECT identity" "none yet: run scripts/workshop/provision_fleet.py on the PC"
fi
if [[ ${#PROBLEMS[@]} -eq 0 ]]; then
  printf '\nNo problems found.\n'
else
  printf '\n%d problem(s):\n' "${#PROBLEMS[@]}"
  printf '   - %s\n' "${PROBLEMS[@]}"
  exit 1
fi
