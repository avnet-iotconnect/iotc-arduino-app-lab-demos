# SPDX-License-Identifier: MIT
# Copyright (C) 2026 Avnet
# -----------------------------------------------------------------------------
# Workshop sign-up portal - API Lambda (HTTP API, payload v2). It keeps no state.
#
# The boards are onboarded before the day by scripts/workshop/provision_fleet.py,
# which writes the fleet manifest (workshop-fleet.csv). This Lambda carries a copy
# of the manifest and does two things with it:
#
#   GET  /                    sign-up page
#   POST /api/signup          {name,email,company,password,eventCode,boardCode,tz}
#                             creates the attendee's /IOTCONNECT user in the entity
#                             of the board whose code they typed
#   GET  /fleet               presenter page (the data needs the host key)
#   GET  /api/fleet           every board of the manifest with its latest telemetry
#   POST /api/fleet/command   {command,value,duids?} sends a command to the boards
#
# Adapted from the i.MX 95 onboarding portal (iotc-python-lite-sdk-demos,
# nxp-frdm-imx-95/genai-flow-demo/portal). See README.md in this folder.
# -----------------------------------------------------------------------------
import base64
import concurrent.futures
import csv
import datetime
import hmac
import json
import os
import re
import threading
import time

from iotc_client import Client, IoTConnectError

HERE = os.path.dirname(os.path.abspath(__file__))
PASSWORD_RULE = re.compile(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{8,64}$")
EMAIL_RULE = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+$")
COMMAND_RULE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,40}")
FLEET_FIELDS = ("status", "use_case", "lot_id", "inspected_count", "reject_count", "yield_pct",
                "anomaly_max_score", "model_name", "result", "threshold")
TOKEN_TTL_S = 600  # log in again after this long; a 401 before that also logs in again
DEVICES_TTL_S = 300
FLEET_TTL_S = 3  # several open presenter pages share one round of telemetry calls
WORKERS = 10
MAX_BODY = 8192
# Administrator of the attendee's own entity only: the role GUID the i.MX 95 portal uses on awspoc.
ADMIN_ROLE = "6F3294E9-F31B-4A3B-8A48-42D200917846"


def env(name, default=""):
    return os.environ.get(name) or default


# --- credentials and the cached login -----------------------------------------
_creds = None
_client = None
_client_at = 0.0
_client_lock = threading.Lock()


def creds():
    """From the environment when IOTC_SOLUTION_KEY is set (local runs), otherwise from Secrets Manager."""
    global _creds
    if os.environ.get("IOTC_SOLUTION_KEY"):
        return {"solution_key": os.environ["IOTC_SOLUTION_KEY"], "admin_user": env("IOTC_ADMIN_USER"),
                "admin_pass": env("IOTC_ADMIN_PASS"), "env": env("IOTC_ENV", "poc"), "pf": env("IOTC_PF", "aws")}
    if _creds is None:
        import boto3  # only here: a local run with IOTC_* in the environment never needs it
        sm = boto3.client("secretsmanager", region_name=env("AWS_REGION", "us-east-1"))
        _creds = json.loads(sm.get_secret_value(SecretId=env("SECRET_ID", "imx95-portal/iotconnect"))["SecretString"])
    return _creds


def iotc(fresh=False):
    """The logged-in client, kept across warm invocations."""
    global _client, _client_at
    with _client_lock:
        if fresh or _client is None or time.time() - _client_at > TOKEN_TTL_S:
            cr = creds()
            c = Client(solution_key=cr["solution_key"], env=cr.get("env", "poc"), pf=cr.get("pf", "aws"))
            c.discover()
            c.login(cr["admin_user"], cr["admin_pass"])
            _client, _client_at = c, time.time()
        return _client


def with_client(fn):
    """fn(client). A 401 means the kept token has expired: log in again and try once more."""
    try:
        return fn(iotc())
    except IoTConnectError as e:
        if e.status != 401:
            raise
    return fn(iotc(fresh=True))


# --- the fleet manifest -------------------------------------------------------
_manifest = None
_manifest_key = None


def norm_code(value):
    return re.sub(r"[^A-Za-z0-9]", "", str(value or "")).upper()


def manifest():
    """The boards of workshop-fleet.csv, read again when the file changes."""
    global _manifest, _manifest_key
    path = env("MANIFEST", os.path.join(HERE, "workshop-fleet.csv"))
    try:
        key = (path, os.path.getmtime(path))
    except OSError:
        return []
    if key != _manifest_key:
        with open(path, newline="", encoding="utf-8-sig") as f:
            rows = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
        _manifest = [r for r in rows if r.get("duid")]
        _manifest_key = key
    return _manifest


def find_board(code):
    code = norm_code(code)
    return next((r for r in manifest() if code and norm_code(r.get("claim_code")) == code), None)


def seat_of(row):
    return int(row["seat"]) if row.get("seat", "").isdigit() else 0


# --- timezone resolution (as the i.MX 95 portal) ------------------------------
# User-create requires one of the platform's timezone GUIDs (Windows-style names).
# The page sends the browser's IANA zone: an explicit table for common zones whose
# Windows name shares no city, then a city match, then the January offset, then
# US Mountain time (the workshop is in Colorado).
_IANA_KEYWORD = {
    "America/Chicago": "Central Time", "America/New_York": "Eastern Time",
    "America/Denver": "Mountain Time", "America/Boise": "Mountain Time", "America/Phoenix": "Arizona",
    "America/Los_Angeles": "Pacific Time", "America/Anchorage": "Alaska",
    "Pacific/Honolulu": "Hawaii", "Asia/Shanghai": "Beijing",
    "Asia/Calcutta": "Kolkata", "Asia/Kolkata": "Kolkata",
}
_tz_cache = None


def resolve_timezone_guid(c, iana):
    global _tz_cache
    if _tz_cache is None:
        _tz_cache = c.timezones()
    zones = _tz_cache

    def find(pred):
        return next((z for z in zones if pred(("%s %s" % (z.get("utcName", ""), z.get("name", ""))).lower())), None)

    hit = None
    if iana:
        kw = _IANA_KEYWORD.get(iana)
        if kw:
            hit = find(lambda s: kw.lower() in s)
        if hit is None and "/" in iana:
            city = iana.rsplit("/", 1)[1].replace("_", " ").lower()
            hit = find(lambda s: city in s)
        if hit is None:
            try:
                from zoneinfo import ZoneInfo
                off = datetime.datetime(2026, 1, 15, tzinfo=ZoneInfo(iana)).utcoffset()
                sign = "+" if off >= datetime.timedelta(0) else "-"
                total = abs(int(off.total_seconds()))
                tag = "(utc%s%02d:%02d)" % (sign, total // 3600, (total % 3600) // 60)
                hit = find(lambda s: "(utc)" in s or "(utc+00:00)" in s) if total == 0 else find(lambda s: tag in s)
            except Exception:  # noqa: BLE001 - an unknown zone name falls through to the default
                pass
    if hit is None:
        hit = find(lambda s: "mountain time" in s)
    return (hit or {}).get("guid")


# --- http plumbing ------------------------------------------------------------
def resp(code, body, ctype="application/json"):
    return {"statusCode": code,
            "headers": {"Content-Type": ctype, "Cache-Control": "no-store"},
            "isBase64Encoded": False,
            "body": body if isinstance(body, str) else json.dumps(body)}


def page(name):
    for folder in (os.path.join(HERE, "site"), HERE):  # site/ as in the repository, or flat in the zip
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                return resp(200, f.read(), "text/html; charset=utf-8")
        except OSError:
            continue
    return resp(500, "%s is missing from the deployment" % name, "text/plain; charset=utf-8")


def read_json(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode("utf-8", "replace")
    if len(raw) > MAX_BODY:
        raise ValueError("body too large")
    data = json.loads(raw or "{}")
    if not isinstance(data, dict):
        raise ValueError("not an object")
    return data


def text(value, limit):
    return " ".join(str(value if value is not None else "").split())[:limit]


def same(given, expected, exact=False):
    """Constant-time comparison. Codes typed off a slide ignore upper and lower case; a key does not."""
    given, expected = str(given or "").strip(), expected.strip()
    if not exact:
        given, expected = given.lower(), expected.lower()
    return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())


# --- sign-up ------------------------------------------------------------------
def looks_known(error):
    return any(word in str(error).lower() for word in ("exist", "duplicate", "already", "in use"))


def signup(b):
    event_code = env("EVENT_CODE")
    if not event_code:
        return resp(403, {"error": "Sign-up is closed. Ask the presenter."})
    if not same(b.get("eventCode"), event_code):
        return resp(403, {"error": "That event code is not right. The presenter has it."})

    name, email, company = text(b.get("name"), 80), text(b.get("email"), 254), text(b.get("company"), 80)
    password = b.get("password") if isinstance(b.get("password"), str) else ""
    if not name or not EMAIL_RULE.match(email):
        return resp(400, {"error": "Your name and a valid email address are needed."})
    if not PASSWORD_RULE.match(password):
        return resp(400, {"error": "The password must be 8 to 64 characters, with an upper-case letter, "
                                   "a lower-case letter and a digit."})

    board = find_board(b.get("boardCode"))
    if not board:
        return resp(404, {"error": "No board has that board code. It is the six characters on the card "
                                   "next to your board."})
    if not board.get("entity_guid"):
        return resp(409, {"error": "Board %s is not ready for sign-up yet. Ask the presenter."
                                   % (board.get("board") or board["duid"])})

    first, _, last = name.partition(" ")

    def create(c):
        tz_guid = resolve_timezone_guid(c, text(b.get("tz"), 64))
        return c.create_user(email, first or "Workshop", last or "Attendee", env("ADMIN_ROLE", ADMIN_ROLE),
                             board["entity_guid"], timezone_guid=tz_guid,
                             password=password, send_invitation=False)

    console = env("CONSOLE_URL", "https://awspoc.iotconnect.io")
    try:
        with_client(create)
    except IoTConnectError as e:
        # The cause goes to the log, with the password taken out in case the platform echoes the request.
        # The attendee gets a sentence they can act on.
        print("signup failed: board=%s status=%s %s" % (board["duid"], e.status, str(e).replace(password, "***")[-300:]))
        if looks_known(e):
            return resp(409, {"error": "/IOTCONNECT already has an account with this email address. Log in at "
                                       "%s with that account, or ask the presenter." % console})
        if e.status in (400, 409, 422):
            return resp(400, {"error": "/IOTCONNECT did not accept this sign-up. If you already have an "
                                       "/IOTCONNECT account with this email address, log in at %s with it. "
                                       "Otherwise ask the presenter." % console})
        return resp(502, {"error": "/IOTCONNECT could not be reached to create your account. Try again in a "
                                   "moment, or ask the presenter."})

    if env("LOG_SIGNUPS", "1") != "0":
        # The only record of who took which board. Never the password.
        print("signup: seat=%s board=%s duid=%s name=%r email=%s company=%r" % (
            board.get("seat"), board.get("board"), board["duid"], name, email, company))
    name_of_board = board.get("board") or board["duid"]
    return resp(200, {"ok": True, "console": console, "email": email, "seat": board.get("seat", ""),
                      "board": name_of_board, "duid": board["duid"],
                      "page": "http://%s.local:%s" % (name_of_board, env("PAGE_PORT", "7000"))})


# --- presenter fleet view -----------------------------------------------------
_devices = {}
_devices_at = 0.0
_commands = {}
_fleet_cache = (0.0, None)
_lookup_lock = threading.Lock()


def device_map(c, wanted):
    """{device id: {"guid", "template"}} from Device/lookup, kept for a while and re-read for a new board."""
    global _devices, _devices_at
    with _lookup_lock:
        age = time.time() - _devices_at
        if not _devices or age > DEVICES_TTL_S or (age > 30 and any(d not in _devices for d in wanted)):
            _devices = {d.get("uniqueId"): {"guid": d.get("guid"), "template": d.get("deviceTemplateGuid")}
                        for d in c.devices() if d.get("uniqueId") and d.get("guid")}
            _devices_at = time.time()
        return _devices


def command_guid(c, template_guid, command):
    with _lookup_lock:
        if template_guid not in _commands:
            _commands[template_guid] = c.template_commands(template_guid)
        return _commands[template_guid].get(command)


def over_boards(rows, fn):
    """fn(client, row, device) for every row, a few at a time. Returns the results in the order of the rows.

    A board whose call meets an expired token is tried once more after a new login. The others are not
    repeated, so a command is never sent twice.
    """
    results = [None] * len(rows)
    todo = list(range(len(rows)))
    for attempt in (1, 2):
        c = iotc(fresh=attempt == 2)
        try:
            devices = device_map(c, [r["duid"] for r in rows])
        except IoTConnectError as e:
            if e.status == 401 and attempt == 1:
                continue
            raise

        def one(i):
            device = devices.get(rows[i]["duid"])
            if not device:
                return {"error": "not in /IOTCONNECT"}, False
            try:
                return fn(c, rows[i], device), False
            except IoTConnectError as e:
                return {"error": str(e).split(" -> ", 1)[-1][:160]}, e.status == 401  # without the URL

        with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
            outcomes = list(pool.map(one, todo))
        again = []
        for i, (result, expired) in zip(todo, outcomes):
            results[i] = result
            if expired:
                again.append(i)
        if not again:
            break
        todo = again
    return results


def latest(c, row, device):
    # The API can return more than one row per attribute, in any order: keep the newest of each.
    values, stamp, newest = {}, {}, None
    for r in c.telemetry(device["guid"]):
        k, ts = r.get("attributeName"), r.get("deviceUpdatedDate") or ""
        if k and (k not in stamp or ts >= stamp[k]):
            values[k], stamp[k] = r.get("attributeValue"), ts
        # A device that has never reported has a row per attribute with no value, dated when it was created:
        # that is not a report.
        if ts and r.get("attributeValue") not in (None, "") and (newest is None or ts > newest):
            newest = ts
    age = None
    if newest:
        try:
            t = datetime.datetime.strptime(newest[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
            age = round((datetime.datetime.now(datetime.timezone.utc) - t).total_seconds(), 1)
        except ValueError:
            pass
    return {"values": {k: values[k] for k in FLEET_FIELDS if k in values}, "last_seen": newest, "age_s": age}


def fleet():
    global _fleet_cache
    at, data = _fleet_cache
    if data is None or time.time() - at > FLEET_TTL_S:
        rows = sorted(manifest(), key=seat_of)
        results = over_boards(rows, latest) if rows else []
        boards = [dict({"seat": r.get("seat", ""), "board": r.get("board", ""), "duid": r["duid"]}, **res)
                  for r, res in zip(rows, results)]
        data = {"boards": boards,
                "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        _fleet_cache = (time.time(), data)
    return resp(200, data)


def fleet_command(b):
    command, value = text(b.get("command"), 60), text(b.get("value"), 200)
    if not COMMAND_RULE.fullmatch(command):
        return resp(400, {"error": "Name the command to send, for example set-lot."})
    rows = sorted(manifest(), key=seat_of)
    unknown = []
    if b.get("duids"):
        if not isinstance(b["duids"], list):
            return resp(400, {"error": "duids must be a list of device ids."})
        wanted = [str(d) for d in b["duids"]]
        unknown = [d for d in wanted if d not in {r["duid"] for r in rows}]
        rows = [r for r in rows if r["duid"] in wanted]  # only boards of the manifest are ever commanded

    def send(c, row, device):
        guid = command_guid(c, device["template"], command)
        if not guid:
            return {"error": "the device template has no command %s" % command}
        c.send_command(device["guid"], guid, value)
        return {"ok": True}

    results = over_boards(rows, send) if rows else []
    out = [dict({"seat": r.get("seat", ""), "board": r.get("board", ""), "duid": r["duid"], "ok": False}, **res)
           for r, res in zip(rows, results)]
    out += [{"duid": d, "ok": False, "error": "not a board of this workshop"} for d in unknown]
    sent = sum(1 for r in out if r["ok"])
    # The value of install-model is an Edge Impulse API key: it stays out of the log.
    shown = "(not shown)" if command == "install-model" else value[:60]
    print("fleet command %s %r: sent to %d of %d" % (command, shown, sent, len(out)))
    return resp(200, {"command": command, "value": value, "sent": sent, "failed": len(out) - sent, "results": out})


# --- routing ------------------------------------------------------------------
def lambda_handler(event, context):
    rc = event.get("requestContext") or {}
    http = rc.get("http") or {}
    method, path = http.get("method", ""), http.get("path", "") or "/"
    stage = rc.get("stage")
    if stage not in (None, "", "$default") and (path == "/" + stage or path.startswith("/" + stage + "/")):
        path = path[len(stage) + 1:] or "/"
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    qs = event.get("queryStringParameters") or {}

    if method == "OPTIONS":
        return resp(204, "")
    if method == "GET" and path in ("/", "/index.html"):
        return page("index.html")

    fleet_paths = ("/fleet", "/fleet.html", "/api/fleet", "/api/fleet/command")
    if not ((method == "POST" and path == "/api/signup") or path in fleet_paths):
        return resp(404, {"error": "not found"})
    body = {}
    if method == "POST":
        try:
            body = read_json(event)
        except ValueError:
            return resp(400, {"error": "The request is not valid JSON."})

    try:
        if path == "/api/signup":
            return signup(body)
        host_key = env("HOST_KEY")
        if not host_key:
            return resp(404, {"error": "The fleet view is switched off."})
        if method == "GET" and path in ("/fleet", "/fleet.html"):
            return page("fleet.html")  # the page holds no data: it asks for the key and sends it with each call
        if not same(headers.get("x-host-key") or qs.get("key"), host_key, exact=True):
            return resp(401, {"error": "The host key is missing or wrong."})
        if method == "GET" and path == "/api/fleet":
            return fleet()
        if method == "POST" and path == "/api/fleet/command":
            return fleet_command(body)
    except IoTConnectError as e:
        print("request failed: %s %s: %s" % (method, path, str(e)[-300:]))
        return resp(502, {"error": "/IOTCONNECT could not be reached. Try again in a moment.",
                          "detail": str(e)[-200:]})
    except Exception as e:  # noqa: BLE001 - the page shows a sentence, the log has the cause
        print("request failed: %s %s: %r" % (method, path, e))
        return resp(500, {"error": "The portal hit a problem. Tell the presenter."})
    return resp(404, {"error": "not found"})
