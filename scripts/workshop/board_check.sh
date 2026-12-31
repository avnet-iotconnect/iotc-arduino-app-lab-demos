#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
#
# Reports what a UNO Q holds that the workshop preparation depends on. Run it ON the board, before or after
# scripts/workshop/board_prep.sh. It changes nothing and prints no secret: of the device credentials it shows
# only which files exist and the device id.
#
# Usage: board_check.sh [<app name>]        (default: visual-inspection)
set -uo pipefail

APP="${1:-visual-inspection}"
APPS_DIR="${ARDUINO_APP_CLI__APPS_DIR:-$HOME/ArduinoApps}"
DATA_DIR="${ARDUINO_APP_CLI__DATA_DIR:-/var/lib/arduino-app-cli}"
MODELS_DIR="${ARDUINO_APP_BRICKS__CUSTOM_MODEL_DIR:-$HOME/.arduino-bricks/models}"
DEMO_DIR="/opt/demo"
BRICK="arduino:visual_anomaly_detection"

section() { printf '\n== %s\n' "$1"; }
row() { printf '   %-30s %s\n' "$1" "${2:-}"; }
first_line() { head -1 | cut -c1-110; }
state() { systemctl is-active "$1" 2> /dev/null || true; }
http() { curl -s -m 5 "$1" 2> /dev/null | tr -d '\n' | cut -c1-110; }
http_code() { curl -s -m 8 -o /dev/null -w '%{http_code}' "$1" 2> /dev/null || true; }

section "Board"
row "Name" "$(cat /etc/hostname 2> /dev/null)"
row "User" "$(id -un) (uid $(id -u))"
row "System" "$(. /etc/os-release 2> /dev/null && echo "${PRETTY_NAME:-}") $(uname -r)"
row "App Lab CLI" "$(arduino-app-cli version 2> /dev/null | first_line)"
row "sudo without a password" "$(sudo -n true 2> /dev/null && echo yes || echo no)"
row "Free on /" "$(df -h --output=avail / 2> /dev/null | tail -1 | tr -d ' ')"
row "Free on $HOME" "$(df -h --output=avail "$HOME" 2> /dev/null | tail -1 | tr -d ' ')"

section "Network"
for dev in /sys/class/net/wl*; do
  [[ -e "$dev" ]] || continue
  # The board is named after the radio's own address. On no network, the interface scans with a random one.
  OWN="$(cat "$dev/phy80211/macaddress" 2> /dev/null || cat "$dev/address" 2> /dev/null)"
  NOW="$(cat "$dev/address" 2> /dev/null)"
  row "Wi-Fi interface" "$(basename "$dev")  $OWN$([[ "$NOW" != "$OWN" ]] && echo "  (in use now: $NOW)")"
done
row "IP addresses" "$(hostname -I 2> /dev/null)"
# A board starts with the date it was last switched off. Until the network has set its clock, the certificate of
# /IOTCONNECT can look not yet valid to it, and the relay service then cannot connect.
row "Clock" "$(date -u '+%Y-%m-%d %H:%M UTC'), set from the network: $(timedatectl show -p NTPSynchronized --value 2> /dev/null || echo unknown)"
row "Docker bridge" "$(ip -4 -o addr show docker0 2> /dev/null | awk '{print $4}')"
if command -v nmcli > /dev/null; then
  row "nmcli" "found"
  row "Saved Wi-Fi networks" "$(nmcli -t -f NAME,TYPE connection show 2> /dev/null | awk -F: '$2 ~ /wireless/ {printf "%s  ", $1}')"
else
  row "nmcli" "not found"
fi
row "avahi (name.local)" "$(state avahi-daemon)"
row "ssh" "$(state ssh)"
row "Edge Impulse reachable" "HTTP $(http_code https://studio.edgeimpulse.com/v1/api/projects) (401 is the expected answer without a key)"

section "App Lab service"
row "arduino-app-cli.service" "$(state arduino-app-cli)"
row "GET 127.0.0.1:8800/v1/version" "$(http http://127.0.0.1:8800/v1/version)"
row "Listening ports" "$(ss -ltn 2> /dev/null | awk 'NR > 1 {print $4}' | grep -E ':(7000|8800|8898|8899)$' | tr '\n' ' ')"
row "Default app" "$(arduino-app-cli properties get default 2> /dev/null | first_line)"

section "Example and app"
EXAMPLE=""
for dir in "$DATA_DIR/examples/inspirational/platform_unoq/anomaly-detection" "$DATA_DIR/examples/inspirational/common/anomaly-detection"; do
  [[ -f "$dir/app.yaml" ]] && { EXAMPLE="$dir"; break; }
done
NOT_FOUND="not at inspirational/platform_unoq or inspirational/common, as anomaly-detection"
row "Concrete Crack Detector" "${EXAMPLE:-$NOT_FOUND}"
row "Other apps with the brick" "$(grep -rl --include=app.yaml -e "$BRICK" "$DATA_DIR/examples" 2> /dev/null | grep -v -F "${EXAMPLE:-none}/" | sed "s|$DATA_DIR/examples/||" | tr '\n' ' ' | cut -c1-110)"
row "Brick's model runner" "$(grep -rh -e '--model-file' "$DATA_DIR"/assets/*/compose/arduino/visual_anomaly_detection/brick_compose.yaml 2> /dev/null | head -1 | tr -s ' ' | cut -c1-110)"
row "Apps on the board" "$(ls "$APPS_DIR" 2> /dev/null | tr '\n' ' ')"
if [[ -f "$APPS_DIR/$APP/app.yaml" ]]; then
  row "$APP/app.yaml bricks" "$(grep -A12 -E '^bricks:' "$APPS_DIR/$APP/app.yaml" | grep -E '^\s*-|model' | tr -s ' ' | tr '\n' ' ' | cut -c1-110)"
  row "Lab files in the app" "$([[ -f "$APPS_DIR/$APP/assets/inspection.css" && -d "$APPS_DIR/$APP/assets/samples/tray" ]] && echo yes || echo no)"
  row "Relay client in the app" "$([[ -f "$APPS_DIR/$APP/python/iotc_relay_client.py" ]] && echo yes || echo no)"
else
  row "$APP" "not created yet"
fi
row "Running containers" "$(docker ps --format '{{.Names}}' 2> /dev/null | tr '\n' ' ' | cut -c1-110)"

section "Models installed by hand or by App Lab"
FOUND=0
while IFS= read -r descriptor; do
  FOUND=1
  folder="$(dirname "$descriptor")"
  row "$(sed -n 's/^id:[[:space:]]*//p' "$descriptor" | head -1)" "$(sed -n 's/^name:[[:space:]]*//p' "$descriptor" | head -1)  [$folder, $(du -sh "$folder" 2> /dev/null | cut -f1)]"
done < <(find "$MODELS_DIR" -name model.yaml 2> /dev/null)
[[ $FOUND -eq 1 ]] || row "none under" "$MODELS_DIR"

section "/IOTCONNECT"
row "Relay service" "$(state iotc-relay)"
for f in iotcDeviceConfig.json device-cert.pem device-pkey.pem iotc_relay_client.py; do
  row "$DEMO_DIR/$f" "$([[ -s "$DEMO_DIR/$f" ]] && echo present || echo missing)"
done
row "Device id" "$(sed -n 's/.*"uid"[^"]*"\([^"]*\)".*/\1/p' "$DEMO_DIR/iotcDeviceConfig.json" 2> /dev/null)"
row "Environment" "$(sed -n 's/.*"env"[^"]*"\([^"]*\)".*/\1/p' "$DEMO_DIR/iotcDeviceConfig.json" 2> /dev/null)"

section "Model installer"
row "iotc-model-agent.service" "$(state iotc-model-agent)"
row "GET 172.17.0.1:8898/status" "$(http http://172.17.0.1:8898/status)"
echo
