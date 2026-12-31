#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
"""Pre-onboard workshop UNO Q boards to /IOTCONNECT through the REST API.

Run on the presenter's PC with the boards on USB (adb). For each board the script

  1. names the device after the board's Wi-Fi MAC address (unoq3a4f2c),
  2. has the BOARD generate its key and self-signed certificate (the private key never leaves it),
  3. creates one entity and one device for the board in /IOTCONNECT,
  4. writes iotcDeviceConfig.json next to the certificate and restarts the relay service,
  5. records the board in a manifest (CSV) with a claim code for the attendee who gets it.

Running it again for a board that is in the manifest changes nothing in the cloud and repairs the board.

  python provision_fleet.py list                                   entities and templates of the account
  python provision_fleet.py provision --parent-entity GUID --template-guid GUID [--event MDT]
  python provision_fleet.py cards [--portal-url URL]               printable cards from the manifest

Credentials come from the environment, or from --env-file (KEY=VALUE lines, kept outside the repository):
  IOTC_SOLUTION_KEY, IOTC_ADMIN_USER, IOTC_ADMIN_PASS, and optionally IOTC_ENV (poc), IOTC_PF (aws).

The REST calls are the ones the i.MX 95 onboarding portal uses (iotc-python-lite-sdk-demos,
nxp-frdm-imx-95/genai-flow-demo/portal). See README.md in this folder for the whole preparation.
"""
import argparse
import csv
import datetime
import html
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

DISCOVERY = os.environ.get(
    "IOTC_DISCOVERY_URL", "https://discovery.iotconnect.io/api/uisdk/solutionkey/{key}/env/{env}?pf={pf}")
DEVICE_DISCOVERY = {"aws": "https://awsdiscovery.iotconnect.io", "az": "https://discovery.iotconnect.io"}
CRED_FILES = ("device-pkey.pem", "device-cert.pem", "iotcDeviceConfig.json")
MANIFEST_FIELDS = ("seat", "board", "serial", "mac", "duid", "entity", "entity_guid", "claim_code",
                   "provisioned_utc")
# No 0/O, 1/I/L: a claim code is read off a card and typed.
CLAIM_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


class IoTConnectError(RuntimeError):
    pass


class BoardError(RuntimeError):
    pass


# --- /IOTCONNECT REST client --------------------------------------------------------------------------------
class Client:
    """Discovery -> basic token -> login -> bearer token, then entity and device calls."""

    def __init__(self, solution_key, env="poc", pf="aws"):
        self.solution_key = solution_key
        self.env = env
        self.pf = pf
        self.urls = {}
        self.token = None

    def _req(self, method, url, body=None, headers=None, timeout=30):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/json")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            req.add_header(k, v)
        if self.token and "Authorization" not in (headers or {}):
            req.add_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            err = IoTConnectError("%s %s -> HTTP %s: %s" % (
                method, url, e.code, e.read().decode("utf-8", "replace")[:400]))
            err.status = e.code
            raise err
        except urllib.error.URLError as e:
            raise IoTConnectError("%s %s -> %s" % (method, url, e.reason))
        try:
            return json.loads(payload)
        except ValueError:
            raise IoTConnectError("%s %s -> non-JSON response: %s" % (method, url, payload[:200]))

    def discover(self):
        url = DISCOVERY.format(key=urllib.parse.quote(self.solution_key), env=self.env, pf=self.pf)
        data = self._req("GET", url).get("data") or {}
        if not data.get("authBaseUrl"):
            raise IoTConnectError("discovery returned no authBaseUrl for env=%s pf=%s" % (self.env, self.pf))
        self.urls = data
        return data

    def login(self, username, password):
        if not self.urls:
            self.discover()
        auth = self.urls["authBaseUrl"]
        basic = self._req("GET", auth + "/Auth/basic-token", headers={"Solution-Key": self.solution_key})
        if not basic.get("data"):
            raise IoTConnectError("basic-token failed")
        out = self._req("POST", auth + "/Auth/login",
                        body={"username": username, "password": password, "solutionKey": self.solution_key},
                        headers={"Authorization": "Basic " + basic["data"], "Solution-Key": self.solution_key})
        data = out.get("data") or out
        self.token = data.get("access_token") or data.get("accessToken")
        if not self.token:
            raise IoTConnectError("login failed: no access token in the response")

    def entities(self):
        return _rows(self._req("GET", self.urls["entityBaseUrl"] + "/Entity/lookup"))

    def templates(self):
        return _rows(self._req("GET", self.urls["deviceBaseUrl"] + "/device-template/lookup"))

    def create_entity(self, name, parent_guid):
        out = self._req("POST", self.urls["entityBaseUrl"] + "/Entity",
                        body={"name": name, "parentEntityGuid": parent_guid})
        rows = _rows(out)
        guid = rows[0].get("entityGuid") if rows else None
        if not guid:
            raise IoTConnectError("entity %s created, but the response carries no entityGuid" % name)
        return guid

    def device(self, duid):
        """The device with this unique id, or None when the account has none."""
        try:
            out = self._req("GET", self.urls["deviceBaseUrl"] + "/Device/uniqueId/" + urllib.parse.quote(duid))
        except IoTConnectError as e:
            # /IOTCONNECT answers an unknown device id with HTTP 409 and the error "DeviceNotFound".
            if getattr(e, "status", None) in (400, 404) or "DeviceNotFound" in str(e):
                return None
            raise
        rows = _rows(out)
        return rows[0] if rows and (rows[0].get("uniqueId") or rows[0].get("cpId")) else None

    def create_device(self, duid, name, template_guid, entity_guid, cert_pem):
        return self._req("POST", self.urls["deviceBaseUrl"] + "/Device",
                         body={"uniqueId": duid, "displayName": name, "deviceTemplateGuid": template_guid,
                               "entityGuid": entity_guid, "certificateText": cert_pem})


def _rows(out):
    data = out.get("data", out) if isinstance(out, dict) else out
    if isinstance(data, dict):
        return [data]
    return [r for r in (data or []) if isinstance(r, dict)]


def _guid_of(row):
    return row.get("guid") or row.get("entityGuid") or row.get("deviceTemplateGuid") or ""


# --- the boards, over adb -----------------------------------------------------------------------------------
class Board:
    def __init__(self, serial, adb="adb"):
        self.serial = serial
        self.adb = adb

    def _run(self, args, check=True):
        try:
            p = subprocess.run([self.adb, "-s", self.serial] + args, capture_output=True, text=True, timeout=120)
        except FileNotFoundError:
            raise BoardError("adb not found: install Android platform-tools, or pass --adb <path>")
        except subprocess.TimeoutExpired:
            raise BoardError("%s: adb %s timed out" % (self.serial, " ".join(args[:2])))
        if check and p.returncode != 0:
            raise BoardError("%s: adb %s failed: %s" % (
                self.serial, " ".join(args[:2]), (p.stderr or p.stdout).strip()[:300]))
        return p

    def sh(self, command, check=True):
        return self._run(["shell", command], check=check).stdout.replace("\r\n", "\n")

    def ok(self, command):
        return self._run(["shell", command], check=False).returncode == 0

    def push(self, local, remote):
        self._run(["push", local, remote])


def adb_serials(adb):
    try:
        p = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:
        raise BoardError("adb not found: install Android platform-tools, or pass --adb <path>")
    found, skipped = [], []
    for line in p.stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2:
            (found if parts[1] == "device" else skipped).append(parts[0])
    for s in skipped:
        print("  ! %s is listed by adb but not ready (unauthorized or offline) - skipped" % s)
    return found


def board_mac(board):
    """MAC address of the board's Wi-Fi interface (the first other interface if it has none)."""
    # phy80211/macaddress is the address the radio was made with. "address" is not, while the board is on no
    # network: NetworkManager then scans with a random address and changes it every few minutes.
    out = board.sh("cat /sys/class/net/wl*/phy80211/macaddress 2>/dev/null || "
                   "cat /sys/class/net/wl*/address 2>/dev/null || "
                   "cat /sys/class/net/e*/address 2>/dev/null || true")
    for line in out.splitlines():
        mac = line.strip().lower()
        if re.fullmatch(r"([0-9a-f]{2}:){5}[0-9a-f]{2}", mac) and mac != "00:00:00:00:00:00":
            return mac
    return ""


def certificate_name(board, cert):
    """The common name in the subject of a certificate on the board, or "" when it cannot be read."""
    out = board.sh("openssl x509 -in %s -noout -subject 2>/dev/null || true" % cert)
    m = re.search(r"CN\s*=\s*([^,/\n]+)", out)
    return m.group(1).strip() if m else ""


def ensure_certificate(board, creds_dir, duid, new_device=False):
    """Key and self-signed certificate on the board, made there with the parameters of scripts/credentials.sh.

    Returns the certificate, whether it was made now, and the suffix under which an earlier pair was set aside.
    A board that was onboarded before holds the certificate of that device, and /IOTCONNECT refuses a
    certificate it already has ("The certificate is already provisioned or registered"). So for a device that
    is not in /IOTCONNECT yet, a certificate that does not carry this device id is set aside and a new one made.
    """
    key, cert = creds_dir + "/device-pkey.pem", creds_dir + "/device-cert.pem"
    if not board.ok("test -d %s -a -w %s" % (creds_dir, creds_dir)):
        raise BoardError("%s: %s is missing or not writable - run scripts/workshop/board_prep.sh on the board first"
                         % (board.serial, creds_dir))
    made, aside = False, ""
    have = board.ok("test -s %s -a -s %s" % (key, cert))
    if have and new_device and certificate_name(board, cert) != duid:
        aside = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        board.sh("mv %s %s.%s && mv %s %s.%s" % (key, key, aside, cert, cert, aside))
        have = False
    if not have:
        board.sh("openssl ecparam -name prime256v1 -genkey -noout -out %s && "
                 "openssl req -new -days 36500 -nodes -x509 -subj '/C=US/ST=IL/L=Chicago/O=IoTConnect/CN=%s' "
                 "-key %s -out %s && chmod 600 %s" % (key, duid, key, cert, key))
        made = True
    pem = board.sh("cat " + cert).strip()
    if "BEGIN CERTIFICATE" not in pem:
        raise BoardError("%s: %s does not hold a certificate" % (board.serial, cert))
    return pem + "\n", made, aside


def restart_relay(board, wait=20):
    """The relay runs as the adb user with Restart=always, so ending it makes systemd start it with the new files."""
    if not board.ok("systemctl cat iotc-relay >/dev/null 2>&1"):
        return "not installed (run scripts/workshop/board_prep.sh on the board)"
    # [.] keeps the pattern from matching the command line of the adb shell that runs pkill, which would end it.
    board.sh("pkill -f 'iotc-relay-server[.]py' || true")
    deadline = time.time() + wait
    while time.time() < deadline:
        time.sleep(2)
        if board.ok("systemctl is-active --quiet iotc-relay"):
            return "running"
    return "not running - check 'systemctl status iotc-relay' on the board"


# --- manifest -----------------------------------------------------------------------------------------------
def load_manifest(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [dict(r) for r in csv.DictReader(f)]


def save_manifest(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in sorted(rows, key=lambda r: int(r.get("seat") or 0)):
            w.writerow(r)
    os.replace(tmp, path)


def new_claim_code(rows):
    used = {r.get("claim_code") for r in rows}
    while True:
        code = "".join(secrets.choice(CLAIM_ALPHABET) for _ in range(6))
        if code not in used:
            return code


def alnum(s):
    return re.sub(r"[^A-Za-z0-9]", "", s)


# --- commands -----------------------------------------------------------------------------------------------
def connect(args):
    missing = [k for k in ("IOTC_SOLUTION_KEY", "IOTC_ADMIN_USER", "IOTC_ADMIN_PASS") if not os.environ.get(k)]
    if missing:
        raise SystemExit("Missing %s in the environment (or in --env-file)." % ", ".join(missing))
    c = Client(os.environ["IOTC_SOLUTION_KEY"], os.environ.get("IOTC_ENV", "poc"), os.environ.get("IOTC_PF", "aws"))
    c.discover()
    c.login(os.environ["IOTC_ADMIN_USER"], os.environ["IOTC_ADMIN_PASS"])
    print("Logged in to /IOTCONNECT (env %s, pf %s)" % (c.env, c.pf))
    return c


def cmd_list(args):
    c = connect(args)
    for title, rows in (("Entities", c.entities()), ("Device templates", c.templates())):
        print("\n%s (%d)" % (title, len(rows)))
        for r in sorted(rows, key=lambda r: str(r.get("name", ""))):
            print("  %-38s %-14s %s" % (_guid_of(r), r.get("code", ""), r.get("name", "")))
    return 0


def provision_board(c, board, args, rows, dry):
    known = next((r for r in rows if r.get("serial") == board.serial), None)
    mac = board_mac(board)
    if known:
        row = known
    else:
        tail = alnum(mac)[-6:] if mac else alnum(board.serial).lower()[-6:]
        if not tail:
            raise BoardError("%s: no MAC address and no usable serial to name the device after" % board.serial)
        duid = args.prefix + tail
        clash = next((r for r in rows if r.get("duid") == duid), None)
        if clash:
            raise BoardError("%s: device id %s is already board %s in the manifest" % (
                board.serial, duid, clash.get("serial")))
        row = {"seat": str(max([int(r.get("seat") or 0) for r in rows] + [0]) + 1), "serial": board.serial,
               "duid": duid, "entity": alnum(args.event + duid)[:32], "entity_guid": "",
               "claim_code": new_claim_code(rows), "provisioned_utc": ""}
    row["mac"] = mac or row.get("mac", "")
    row["board"] = board.sh("cat /etc/hostname", check=False).strip() or row.get("board", "")
    duid = row["duid"]
    print("\n%s  seat %s  device %s  board name %s" % (board.serial, row["seat"], duid, row["board"] or "?"))

    if dry:
        cert = args.creds_dir + "/device-cert.pem"
        if not board.ok("test -s " + cert):
            what = "have the board make a certificate"
        elif certificate_name(board, cert) != duid:
            what = ("set aside the certificate the board holds (it was made for another device) and have the board "
                    "make a new one, unless /IOTCONNECT already has this device")
        else:
            what = "keep the board's certificate"
        print("  dry run: would %s, create entity %s and device %s, write the config and restart the relay"
              % (what, row["entity"], duid))
        if known is None:
            rows.append(row)  # in memory only, so the next board gets the next seat
        return None

    # Look in the cloud before the board makes anything: a device that exists there was registered with a
    # certificate this board no longer has, and a new one would leave the board unable to connect.
    dev = c.device(duid)
    if dev and not board.ok("test -s %s/device-pkey.pem -a -s %s/device-cert.pem" % (args.creds_dir, args.creds_dir)):
        raise BoardError(
            "%s: /IOTCONNECT already has a device %s, but the board holds no certificate (it was reflashed or "
            "its credentials were deleted). Delete that device in /IOTCONNECT, then run again."
            % (board.serial, duid))
    cert_pem, made, aside = ensure_certificate(board, args.creds_dir, duid, new_device=not dev)
    print("  certificate: %s" % ("made on the board" if made else "already on the board"))
    if aside:
        print("  the board held the certificate of another device: kept in %s as device-cert.pem.%s and "
              "device-pkey.pem.%s" % (args.creds_dir, aside, aside))
    if not dev:
        if not row.get("entity_guid"):
            hit = next((e for e in c.entities() if e.get("name") == row["entity"]), None)
            row["entity_guid"] = (_guid_of(hit) if hit else "") or c.create_entity(row["entity"], args.parent_entity)
            print("  entity %s: %s" % (row["entity"], "found" if hit else "created"))
            if known is None:
                rows.append(row)
            save_manifest(args.manifest, rows)  # an entity without a device must be found again on a re-run
        c.create_device(duid, "%s UNO Q" % row["entity"], args.template_guid, row["entity_guid"], cert_pem)
        dev = c.device(duid)
        if not dev:
            raise IoTConnectError("device %s was created but cannot be read back" % duid)
        print("  device %s: created" % duid)
    else:
        print("  device %s: already in /IOTCONNECT" % duid)
    if not dev.get("cpId"):
        raise IoTConnectError("device %s: the response carries no cpId" % duid)
    row["entity_guid"] = row.get("entity_guid") or dev.get("entityGuid") or ""

    cfg = {"ver": "2.1", "pf": c.pf, "cpid": dev["cpId"], "env": c.env, "uid": duid,
           "disc": DEVICE_DISCOVERY.get(c.pf, DEVICE_DISCOVERY["aws"])}
    with tempfile.TemporaryDirectory() as tmp:
        local = os.path.join(tmp, "iotcDeviceConfig.json")
        with open(local, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(cfg, indent=2) + "\n")
        board.push(local, args.creds_dir + "/iotcDeviceConfig.json")
    print("  iotcDeviceConfig.json written to %s" % args.creds_dir)

    if not args.no_restart:
        print("  relay service: %s" % restart_relay(board))
    row["provisioned_utc"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if row not in rows:
        rows.append(row)
    save_manifest(args.manifest, rows)
    return row


def cmd_provision(args):
    serials = args.serial or adb_serials(args.adb)
    if not serials:
        raise SystemExit("adb sees no board. Connect one over USB and check 'adb devices'.")
    rows = load_manifest(args.manifest)
    c = None if args.dry_run else connect(args)
    failed = []
    for serial in serials:
        try:
            provision_board(c, Board(serial, args.adb), args, rows, args.dry_run)
        except (BoardError, IoTConnectError) as e:
            failed.append(serial)
            print("  FAILED: %s" % e)
    done = len(serials) - len(failed)
    if args.dry_run:
        print("\n%d of %d board(s) checked. Nothing was changed." % (done, len(serials)))
    else:
        print("\n%d of %d board(s) provisioned. Manifest: %s (%d board(s) in all)" % (
            done, len(serials), args.manifest, len(rows)))
    if failed:
        print("Failed: %s" % ", ".join(failed))
    return 1 if failed else 0


CARD_CSS = """
body{font-family:Arial,Helvetica,sans-serif;margin:0}
.sheet{display:grid;grid-template-columns:1fr 1fr;gap:6mm;padding:8mm}
.card{border:1px solid #333;border-radius:3mm;padding:5mm;break-inside:avoid;min-height:58mm}
.seat{float:right;font-size:11pt;color:#555}
h2{margin:0 0 3mm;font-size:16pt}
dl{margin:0;display:grid;grid-template-columns:auto 1fr;gap:1.5mm 4mm;font-size:10.5pt}
dt{color:#555}dd{margin:0;font-family:Consolas,Menlo,monospace;font-weight:bold}
.code{font-size:15pt;letter-spacing:.12em}
"""


def cmd_cards(args):
    rows = load_manifest(args.manifest)
    if not rows:
        raise SystemExit("%s has no boards. Run 'provision' first." % args.manifest)
    cards = []
    for r in rows:
        e = {k: html.escape(str(v or "")) for k, v in r.items()}
        lines = [("Board", e["board"] or e["duid"]), ("Device", e["duid"])]
        if e["board"]:
            lines.append(("Inspection page", "http://%s.local:%s" % (e["board"], args.page_port)))
        if args.portal_url:
            lines.append(("Sign up", html.escape(args.portal_url)))
        lines.append(("Board code", '<span class="code">%s</span>' % e["claim_code"]))
        cards.append('<div class="card"><span class="seat">Seat %s</span><h2>%s</h2><dl>%s</dl></div>' % (
            e["seat"], html.escape(args.title), "".join("<dt>%s</dt><dd>%s</dd>" % kv for kv in lines)))
    page = ('<!doctype html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style></head>'
            '<body><div class="sheet">%s</div></body></html>\n' % (html.escape(args.title), CARD_CSS, "".join(cards)))
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(page)
    print("%d card(s) written to %s. Open it in a browser and print." % (len(rows), args.out))
    return 0


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--env-file", help="KEY=VALUE lines with the IOTC_* credentials, kept outside the repository")
    common.add_argument("--manifest", default="workshop-fleet.csv", help="the fleet manifest (default: %(default)s)")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)

    sub.add_parser("list", parents=[common], help="print the account's entities and device templates with their GUIDs")

    p = sub.add_parser("provision", parents=[common], help="onboard the boards adb sees")
    p.add_argument("--parent-entity", help="GUID of the entity the board entities are created under")
    p.add_argument("--template-guid", help="GUID of the device template (the arduino master template, or UnoQVI)")
    p.add_argument("--event", default="WS", help="prefix of the entity names, e.g. MDT (default: %(default)s)")
    p.add_argument("--prefix", default="unoq", help="prefix of the device ids (default: %(default)s)")
    p.add_argument("--serial", action="append", help="adb serial of one board; repeat for more (default: all)")
    p.add_argument("--creds-dir", default="/opt/demo", help="credentials folder on the board (default: %(default)s)")
    p.add_argument("--adb", default="adb", help="path of the adb program (default: %(default)s)")
    p.add_argument("--no-restart", action="store_true", help="leave the relay service alone")
    p.add_argument("--dry-run", action="store_true", help="say what would be done; change nothing")

    k = sub.add_parser("cards", parents=[common], help="write printable cards from the manifest")
    k.add_argument("--out", default="workshop-cards.html", help="output file (default: %(default)s)")
    k.add_argument("--title", default="/IOTCONNECT Edge AI lab", help="heading of each card")
    k.add_argument("--portal-url", help="sign-up page to print on the cards")
    k.add_argument("--page-port", default="7000", help="port of the app's page on the board (default: %(default)s)")

    args = ap.parse_args(argv)
    if args.env_file:
        with open(args.env_file, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip())
    if args.command == "provision" and not args.dry_run and not (args.parent_entity and args.template_guid):
        ap.error("provision needs --parent-entity and --template-guid (find them with 'list')")
    try:
        return {"list": cmd_list, "provision": cmd_provision, "cards": cmd_cards}[args.command](args)
    except (IoTConnectError, BoardError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
